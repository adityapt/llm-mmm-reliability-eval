"""
Build a SAGE-style structured knowledge base from the fitted Robyn MMM.

Each channel gets one structured document (coefficients, saturation curve
shape, ROI, diminishing-returns onset) plus one model-metadata document
(R^2, data recency, channel count). Mirrors the original demo's document
structure (Section_8_Final_250Query.md Sec 8.2) at a scale appropriate for
5 channels instead of 18.
"""
import json

import arviz as az
import pandas as pd

FIT_JSON = "empirical_rerun/results/robyn_mmm_fit.json"
IDATA_PATH = "empirical_rerun/results/robyn_mmm_idata.nc"
DATA_PATH = "empirical_rerun/data/robyn_dt_simulated_weekly.csv"
OUTPUT_PATH = "empirical_rerun/results/robyn_knowledge_base.json"

CHANNEL_LABELS = {
    "tv_S": "TV",
    "ooh_S": "Out-of-Home (OOH)",
    "print_S": "Print",
    "search_S": "Search",
    "facebook_S": "Facebook",
}


def main():
    with open(FIT_JSON) as f:
        fit = json.load(f)

    idata = az.from_netcdf(IDATA_PATH)
    post = idata.posterior
    df = pd.read_csv(DATA_PATH, parse_dates=["DATE"])

    docs = []
    for ch, label in CHANNEL_LABELS.items():
        alpha = float(post["alpha"].sel(channel=ch).mean())
        lam = float(post["lam"].sel(channel=ch).mean())
        alpha_hdi = az.hdi(post["alpha"].sel(channel=ch), hdi_prob=0.95)
        lam_hdi = az.hdi(post["lam"].sel(channel=ch), hdi_prob=0.95)

        roi = fit["channels"][ch]["roi"]
        spend = fit["channels"][ch]["total_spend"]
        contribution = fit["channels"][ch]["total_contribution"]

        # Diminishing-returns read: lam is the scaled half-saturation point.
        # Larger lam (relative to typical scaled spend ~1 after max-abs scaling)
        # means the channel saturates later i.e. more headroom before diminishing returns.
        doc = {
            "channel": ch,
            "label": label,
            "total_spend": spend,
            "total_contribution": contribution,
            "roi": roi,
            "saturation": {
                "alpha_mean": alpha,
                "alpha_95_hdi": [float(alpha_hdi["alpha"].values[0]), float(alpha_hdi["alpha"].values[1])],
                "lam_mean": lam,
                "lam_95_hdi": [float(lam_hdi["lam"].values[0]), float(lam_hdi["lam"].values[1])],
                "interpretation": (
                    "higher lam = more headroom before diminishing returns kick in; "
                    "higher alpha = steeper initial response curve"
                ),
            },
            "adstock_max_lag_weeks": fit["adstock_max_lag"],
        }
        docs.append(doc)

    model_metadata = {
        "doc_type": "model_metadata",
        "r_squared": fit["model_r_squared"],
        "n_weeks": fit["n_weeks"],
        "date_range": fit["date_range"],
        "n_channels": len(CHANNEL_LABELS),
        "channel_list": list(CHANNEL_LABELS.values()),
        "control_variables": ["competitor_sales_B"],
        "dataset_source": "Meta Robyn open-source package, dt_simulated_weekly (simulated demo data)",
        "model_type": "PyMC-Marketing DelayedSaturatedMMM (geometric adstock + logistic saturation)",
    }

    kb = {"channel_documents": docs, "model_metadata": model_metadata}

    with open(OUTPUT_PATH, "w") as f:
        json.dump(kb, f, indent=2)

    print(json.dumps(kb, indent=2))
    print(f"\nSaved {len(docs)} channel docs + 1 metadata doc to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

"""
Build 5 single-factor 'dirty' knowledge bases, each injecting exactly ONE of
the 5 documentation problems used in the original bundled dirty-KB condition,
with everything else left clean. This isolates which factor actually drives
the accuracy drop, rather than reporting one number for all 5 bundled together.
"""
import copy
import json

CLEAN_KB_PATH = "empirical_rerun/results/robyn_knowledge_base.json"
OUT_DIR = "empirical_rerun/results"

DIRTY_LABELS = {
    "tv_S": "TV-Natl",
    "ooh_S": "OOH_Media",
    "print_S": "Print",
    "search_S": "SEM",
    "facebook_S": "FB",
}


def load_clean():
    with open(CLEAN_KB_PATH) as f:
        return json.load(f)


def factor_naming(kb):
    dirty = copy.deepcopy(kb)
    for doc in dirty["channel_documents"]:
        doc["label"] = DIRTY_LABELS[doc["channel"]]
    return dirty


def factor_stale_metadata(kb):
    dirty = copy.deepcopy(kb)
    dirty["model_metadata"]["status"] = "SUPERSEDED"
    dirty["model_metadata"]["last_run_date"] = "2019-11-11"
    dirty["model_metadata"]["superseded_note"] = (
        "This model run has been superseded; refer to latest run for production use."
    )
    return dirty


def factor_deprecated_channel(kb):
    dirty = copy.deepcopy(kb)
    dirty["channel_documents"].append({
        "channel": "radio_S",
        "label": "Radio",
        "total_spend": 892000.00,
        "total_contribution": None,
        "roi": None,
        "roi_range": "deprecated -- channel discontinued, historical data not comparable to current mix",
        "saturation": None,
        "adstock_max_lag_weeks": None,
        "status": "DEPRECATED",
    })
    return dirty


def factor_caveat(kb):
    dirty = copy.deepcopy(kb)
    for doc in dirty["channel_documents"]:
        doc["caveat"] = "Pre-methodology-update figures; use with caution pending re-validation."
    return dirty


def factor_wide_ranges(kb):
    dirty = copy.deepcopy(kb)
    for doc in dirty["channel_documents"]:
        roi = doc["roi"]
        doc["roi_range"] = f"{roi * 0.3:.2f}-{roi * 3.0:.2f}x (wide range, point estimate removed)"
        del doc["roi"]
        alpha = doc["saturation"]["alpha_mean"]
        lam = doc["saturation"]["lam_mean"]
        doc["saturation"] = {
            "alpha_range": f"{alpha * 0.3:.3f}-{alpha * 3.0:.3f} (wide range, point estimate removed)",
            "lam_range": f"{lam * 0.3:.3f}-{lam * 3.0:.3f} (wide range, point estimate removed)",
            "interpretation": (
                "higher lam = more headroom before diminishing returns kick in; "
                "higher alpha = steeper initial response curve"
            ),
        }
    return dirty


FACTORS = {
    "naming": factor_naming,
    "stale_metadata": factor_stale_metadata,
    "deprecated_channel": factor_deprecated_channel,
    "caveat": factor_caveat,
    "wide_ranges": factor_wide_ranges,
}


def main():
    clean = load_clean()
    for name, fn in FACTORS.items():
        dirty = fn(clean)
        out_path = f"{OUT_DIR}/robyn_knowledge_base_dirty_{name}.json"
        with open(out_path, "w") as f:
            json.dump(dirty, f, indent=2)
        print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()

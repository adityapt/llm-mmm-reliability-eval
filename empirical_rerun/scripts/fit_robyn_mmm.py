"""
Fit a PyMC-Marketing MMM on Meta's public Robyn dt_simulated_weekly dataset.

Data source: see empirical_rerun/data/PROVENANCE.md
"""
import json

import numpy as np
import pandas as pd
from pymc_marketing.mmm import DelayedSaturatedMMM

DATA_PATH = "empirical_rerun/data/robyn_dt_simulated_weekly.csv"
OUTPUT_PATH = "empirical_rerun/results/robyn_mmm_fit.json"

CHANNEL_COLUMNS = ["tv_S", "ooh_S", "print_S", "search_S", "facebook_S"]
CONTROL_COLUMNS = ["competitor_sales_B"]
DATE_COLUMN = "DATE"
TARGET_COLUMN = "revenue"


def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH, parse_dates=[DATE_COLUMN])
    df = df.sort_values(DATE_COLUMN).reset_index(drop=True)
    return df


def fit_model(df: pd.DataFrame) -> DelayedSaturatedMMM:
    mmm = DelayedSaturatedMMM(
        date_column=DATE_COLUMN,
        channel_columns=CHANNEL_COLUMNS,
        control_columns=CONTROL_COLUMNS,
        adstock_max_lag=8,
        yearly_seasonality=2,
    )
    X = df[[DATE_COLUMN] + CHANNEL_COLUMNS + CONTROL_COLUMNS]
    y = df[TARGET_COLUMN]
    mmm.fit(X, y, target_accept=0.9, chains=4, draws=1000, tune=1000, random_seed=42)
    return mmm


def extract_channel_summary(mmm: DelayedSaturatedMMM, df: pd.DataFrame) -> dict:
    """Extract channel-level spend, contribution share, and implied ROI from the fitted model."""
    channel_contribution_posterior = mmm.compute_channel_contribution_original_scale()
    print("channel_contribution dims:", channel_contribution_posterior.dims)
    print("channel_contribution coords:", list(channel_contribution_posterior.coords))

    summary = {}
    total_spend = df[CHANNEL_COLUMNS].sum()
    for ch in CHANNEL_COLUMNS:
        # sum over the date dimension (per-week contribution -> total contribution),
        # then take posterior mean over chain/draw
        ch_da = channel_contribution_posterior.sel(channel=ch)
        non_posterior_dims = [d for d in ch_da.dims if d not in ("chain", "draw")]
        ch_contribution_total = float(ch_da.sum(dim=non_posterior_dims).mean(dim=["chain", "draw"]))
        ch_spend_total = float(total_spend[ch])
        roi = ch_contribution_total / ch_spend_total if ch_spend_total > 0 else None
        summary[ch] = {
            "total_spend": ch_spend_total,
            "total_contribution": ch_contribution_total,
            "roi": roi,
        }
    return summary


def compute_r_squared(mmm: DelayedSaturatedMMM, df: pd.DataFrame) -> float:
    X = df[[DATE_COLUMN] + CHANNEL_COLUMNS + CONTROL_COLUMNS]
    y_true = df[TARGET_COLUMN].to_numpy()
    y_pred = mmm.predict(X)
    y_pred = np.asarray(y_pred).reshape(-1)
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - y_true.mean()) ** 2)
    return float(1 - ss_res / ss_tot)


def main():
    df = load_data()
    print(f"Loaded {len(df)} weeks, {df[DATE_COLUMN].min()} -> {df[DATE_COLUMN].max()}")

    mmm = fit_model(df)

    idata = mmm.idata
    r2 = None
    try:
        r2 = compute_r_squared(mmm, df)
    except Exception as e:
        print("r_squared computation failed:", e)

    summary = extract_channel_summary(mmm, df)

    output = {
        "dataset": "robyn_dt_simulated_weekly",
        "n_weeks": len(df),
        "date_range": [str(df[DATE_COLUMN].min()), str(df[DATE_COLUMN].max())],
        "channels": summary,
        "model_r_squared": r2,
        "adstock_max_lag": 8,
    }

    with open(OUTPUT_PATH, "w") as f:
        json.dump(output, f, indent=2, default=str)

    print(json.dumps(output, indent=2, default=str))
    print(f"\nSaved to {OUTPUT_PATH}")

    idata.to_netcdf("empirical_rerun/results/robyn_mmm_idata.nc")


if __name__ == "__main__":
    main()

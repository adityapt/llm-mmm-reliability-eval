# Data provenance

## robyn_dt_simulated_weekly.csv
- **Source**: the Python port of Meta Marketing Science's open-source Robyn package.
- **Original path**: `python/src/robyn/tutorials/resources/dt_simulated_weekly.csv` in https://github.com/facebookexperimental/Robyn
- **Retrieved**: 2026-07-17, by shallow clone of the public repository.
- **Licence**: the Robyn repository is under the MIT License (checked through the GitHub API on 2026-12-20). The copy here keeps that licence for this file; see `LICENSE-DATA-ROBYN.md`.
- **Status**: labelled "simulated" by its publisher.
- **Shape**: 208 weekly observations, 2015-11-23 to 2019-11-11.
- **Columns**: `revenue` (target), `tv_S`, `ooh_S`, `print_S`, `search_S`, `facebook_S` (paid channel spend), `facebook_I`, `search_clicks_P` (impressions and clicks), `newsletter` (owned channel activity, no spend), `competitor_sales_B` (control), `events` (sparse event dummy).
- **Checked**: no missing values, no negative values, no duplicate or misaligned weeks (7-day cadence).

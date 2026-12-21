"""
Build a 'dirty' version of the Robyn knowledge base, injecting the same
5 classes of real-world documentation problems as the original study:
1. Inconsistent channel naming
2. Stale model metadata (marked superseded, wrong run date)
3. A deprecated channel not removed from the KB
4. Pre-methodology-update caveats
5. Wide ranges instead of point estimates
"""
import copy
import json

CLEAN_KB_PATH = "empirical_rerun/results/robyn_knowledge_base.json"
DIRTY_KB_PATH = "empirical_rerun/results/robyn_knowledge_base_dirty.json"

# Issue 1: inconsistent naming -- rename channels inconsistently vs. the clean KB
DIRTY_LABELS = {
    "tv_S": "TV-Natl",  # was "TV"
    "ooh_S": "OOH_Media",  # was "Out-of-Home (OOH)"
    "print_S": "Print",  # unchanged
    "search_S": "SEM",  # was "Search"
    "facebook_S": "FB",  # was "Facebook"
}


def make_dirty_kb():
    with open(CLEAN_KB_PATH) as f:
        kb = json.load(f)

    dirty = copy.deepcopy(kb)

    for doc in dirty["channel_documents"]:
        ch = doc["channel"]
        # Issue 1: inconsistent naming
        doc["label"] = DIRTY_LABELS[ch]

        # Issue 5: wide, OVERLAPPING ranges instead of point estimates -- applied to
        # every numeric field an analyst would use for ranking/comparison, not just ROI.
        # A 0.3x-3.0x multiplicative range makes ranges for mid/high channels overlap
        # heavily (you can still tell OOH is bad, but can't reliably rank TV vs Print
        # vs Search vs Facebook against each other), which is a more realistic simulation
        # of degraded documentation than a merely "fuzzy but still ordered" range.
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

        # Issue 4: pre-methodology-update caveat
        doc["caveat"] = "Pre-methodology-update figures; use with caution pending re-validation."

    # Issue 2: stale metadata, marked superseded, wrong run date
    dirty["model_metadata"]["status"] = "SUPERSEDED"
    dirty["model_metadata"]["last_run_date"] = "2019-11-11"  # stale -- matches old data end, not a recent refit
    dirty["model_metadata"]["superseded_note"] = "This model run has been superseded; refer to latest run for production use."

    # Issue 3: deprecated channel not removed from KB
    dirty["channel_documents"].append({
        "channel": "radio_S",
        "label": "Radio",
        "total_spend": 892000.00,
        "total_contribution": None,
        "roi_range": "deprecated -- channel discontinued, historical data not comparable to current mix",
        "saturation": None,
        "adstock_max_lag_weeks": None,
        "status": "DEPRECATED",
    })

    with open(DIRTY_KB_PATH, "w") as f:
        json.dump(dirty, f, indent=2)

    print(json.dumps(dirty, indent=2))
    print(f"\nSaved dirty KB to {DIRTY_KB_PATH}")


if __name__ == "__main__":
    make_dirty_kb()

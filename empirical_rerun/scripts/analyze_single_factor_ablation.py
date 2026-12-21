"""
Single source of truth for the isolated single-factor documentation-quality
ablation. Reports accuracy per factor and paired McNemar's tests against the
clean baseline and against the original bundled-dirty condition, all on the
identical 48-query set (queries_baseline_n48.json).

Usage: python3 analyze_single_factor_ablation.py
"""
import json
import math

FACTORS = ["naming", "stale_metadata", "deprecated_channel", "caveat", "wide_ranges"]
BASELINE_PATH = "empirical_rerun/results/robyn_baseline_experiment_results_gpt5.json"


def wilson_ci(k, n, z=1.96):
    p = k / n
    denom = 1 + z**2 / n
    center = p + z**2 / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))
    return (center - margin) / denom * 100, (center + margin) / denom * 100


def benjamini_hochberg(named_pvalues):
    """named_pvalues: dict name->p. Returns dict name->(rank, q_value, significant_at_05)."""
    m = len(named_pvalues)
    sorted_items = sorted(named_pvalues.items(), key=lambda x: x[1])
    raw_q = [p * m / i for i, (_, p) in enumerate(sorted_items, start=1)]
    adj_q = raw_q[:]
    for i in range(len(adj_q) - 2, -1, -1):
        adj_q[i] = min(adj_q[i], adj_q[i + 1])
    adj_q = [min(q, 1.0) for q in adj_q]
    return {
        name: {"rank": i + 1, "raw_p": p, "bh_q": round(q, 4), "significant_at_05": q < 0.05}
        for i, ((name, p), q) in enumerate(zip(sorted_items, adj_q))
    }


def mcnemar(pairs_a, pairs_b):
    b = c = 0
    for qid in pairs_a:
        a, d = pairs_a[qid], pairs_b[qid]
        if a and not d:
            b += 1
        elif not a and d:
            c += 1
    chi2 = (abs(b - c) - 1) ** 2 / (b + c) if (b + c) > 0 else 0.0
    p = math.erfc(math.sqrt(chi2 / 2))
    return {"a_only_pass": b, "b_only_pass": c, "chi2": round(chi2, 3), "p_value": round(p, 4)}


def main():
    baseline = json.load(open(BASELINE_PATH))
    clean_by_id = {r["query_meta"]["id"]: r["rag_clean"]["grade"]["pass"] for r in baseline}
    dirty_by_id = {r["query_meta"]["id"]: r["rag_dirty"]["grade"]["pass"] for r in baseline}
    n = len(baseline)

    k_clean = sum(clean_by_id.values())
    lo, hi = wilson_ci(k_clean, n)
    print(f"Clean KB (reference):    {k_clean}/{n} = {100*k_clean/n:.1f}%  CI [{lo:.1f}-{hi:.1f}]")
    k_dirty = sum(dirty_by_id.values())
    lo, hi = wilson_ci(k_dirty, n)
    print(f"Bundled dirty (all 5):   {k_dirty}/{n} = {100*k_dirty/n:.1f}%  CI [{lo:.1f}-{hi:.1f}]")
    print()

    factor_by_id = {}
    results = {}
    for factor in FACTORS:
        data = json.load(open(f"empirical_rerun/results/single_factor_ablation_{factor}.json"))
        factor_by_id[factor] = {r["query_meta"]["id"]: r["grade"]["pass"] for r in data}
        k = sum(factor_by_id[factor].values())
        lo, hi = wilson_ci(k, n)
        vs_clean = mcnemar(clean_by_id, factor_by_id[factor])
        results[factor] = {"pass": k, "n": n, "accuracy_pct": round(100 * k / n, 1),
                            "ci_lo": round(lo, 1), "ci_hi": round(hi, 1), "vs_clean": vs_clean}
        print(f"{factor:22s} {k:2d}/{n} = {100*k/n:5.1f}%  CI [{lo:.1f}-{hi:.1f}]  "
              f"vs clean: chi2={vs_clean['chi2']}, p={vs_clean['p_value']}")

    print()
    wide_vs_bundled = mcnemar(factor_by_id["wide_ranges"], dirty_by_id)
    print(f"wide_ranges vs bundled dirty: {wide_vs_bundled}")

    print()
    print("=== Benjamini-Hochberg FDR correction across the 5 vs-clean tests (Q=0.05) ===")
    bh = benjamini_hochberg({f: results[f]["vs_clean"]["p_value"] for f in FACTORS})
    for name, info in sorted(bh.items(), key=lambda x: x[1]["rank"]):
        print(f"  rank {info['rank']}: {name:22s} raw p={info['raw_p']:.4f}  "
              f"BH q={info['bh_q']:.4f}  significant={info['significant_at_05']}")

    summary = {
        "clean": {"pass": k_clean, "n": n},
        "bundled_dirty": {"pass": k_dirty, "n": n},
        "single_factor": results,
        "wide_ranges_vs_bundled_dirty": wide_vs_bundled,
        "benjamini_hochberg_correction": bh,
    }
    out_path = "empirical_rerun/results/SINGLE_FACTOR_ABLATION_RESULTS.json"
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nWrote {out_path}")


if __name__ == "__main__":
    main()

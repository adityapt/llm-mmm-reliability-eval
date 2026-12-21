"""
Single source of truth for every accuracy number, confidence interval, and
correction-audit statistic reported in the AMA paper's Table 1 and Section 5.

Run this any time the underlying grade files change; do not hand-type numbers
into the paper. Pre-correction GPT-5 numbers are pulled from git history
(the last committed version, before the 21-item correction batch applied
2026-07-20), not reconstructed from memory.

Usage: python3 compute_final_results.py
"""
import json
import math
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
GPT5_PATH = REPO_ROOT / "AMA/empirical_rerun/results/robyn_main_eval_results_gpt5.json"
GPT4O_PATH = REPO_ROOT / "AMA/empirical_rerun/results/robyn_main_eval_results.json"
GPT4O_CF_REGRADE_PATH = REPO_ROOT / "AMA/empirical_rerun/results/gpt4o_counterfactual_regraded.json"
BLIND_REGRADE_PATH = REPO_ROOT / "AMA/empirical_rerun/results/blind_independent_regrade_claude.json"
GPT4O_BLIND_REGRADE_PATH = REPO_ROOT / "AMA/empirical_rerun/results/blind_independent_regrade_claude_gpt4o.json"

CATEGORY_ORDER = [
    "descriptive_lookup",
    "comparative_ranking",
    "allocation_strategy",
    "model_quality",
    "counterfactual_whatif",
]


def wilson_ci(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1 + z**2 / n
    center = p + z**2 / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))
    lo = (center - margin) / denom
    hi = (center + margin) / denom
    return lo * 100, hi * 100


def load_json_at_head(relpath):
    out = subprocess.run(
        ["git", "show", f"HEAD:{relpath}"], cwd=REPO_ROOT, capture_output=True, text=True, check=True
    )
    return json.loads(out.stdout)


def load_json(path):
    with open(path) as f:
        return json.load(f)


def accuracy_by_category(results):
    by_cat = {}
    for r in results:
        cat = r["query_meta"]["category"]
        by_cat.setdefault(cat, []).append(r["grade"]["pass"])
    out = {}
    for cat, vals in by_cat.items():
        k = sum(1 for v in vals if v)
        n = len(vals)
        lo, hi = wilson_ci(k, n)
        out[cat] = {"pass": k, "n": n, "accuracy_pct": round(100 * k / n, 1),
                    "ci_lo": round(lo, 1), "ci_hi": round(hi, 1)}
    return out


def mcnemar_test(gpt5_results, gpt4o_results, categories):
    gpt5_by_id = {r["query_meta"]["id"]: r["grade"]["pass"] for r in gpt5_results}
    gpt4o_by_id = {r["query_meta"]["id"]: r["grade"]["pass"] for r in gpt4o_results}
    b = c = 0  # b: gpt5-only-pass, c: gpt4o-only-pass
    for r in gpt5_results:
        qid = r["query_meta"]["id"]
        if r["query_meta"]["category"] not in categories:
            continue
        a, d = gpt5_by_id[qid], gpt4o_by_id.get(qid)
        if d is None:
            continue
        if a and not d:
            b += 1
        elif not a and d:
            c += 1
    chi2 = (abs(b - c) - 1) ** 2 / (b + c) if (b + c) > 0 else 0.0
    p = math.erfc(math.sqrt(chi2 / 2))
    return {"gpt5_only_pass": b, "gpt4o_only_pass": c, "chi2": round(chi2, 3), "p_value": round(p, 4)}


def cohens_kappa(pairs):
    """pairs: list of (rater_a_bool, rater_b_bool)"""
    n = len(pairs)
    if n == 0:
        return None
    po = sum(1 for a, b in pairs if a == b) / n
    a_true = sum(1 for a, _ in pairs if a) / n
    b_true = sum(1 for _, b in pairs if b) / n
    pe = a_true * b_true + (1 - a_true) * (1 - b_true)
    if pe == 1:
        return 1.0
    return (po - pe) / (1 - pe)


def merge_cf_regrade(results, cf_regrade):
    cf_new_grade_by_id = {r["query_meta"]["id"]: r["new_grade"] for r in cf_regrade}
    for r in results:
        qid = r["query_meta"]["id"]
        if qid in cf_new_grade_by_id:
            r["grade"] = cf_new_grade_by_id[qid]
    return results


def main():
    gpt5_post = load_json(GPT5_PATH)
    gpt5_pre = load_json_at_head("AMA/empirical_rerun/results/robyn_main_eval_results_gpt5.json")
    gpt4o_post = load_json(GPT4O_PATH)
    gpt4o_pre = load_json_at_head("AMA/empirical_rerun/results/robyn_main_eval_results.json")
    blind = load_json(BLIND_REGRADE_PATH)
    blind_gpt4o = load_json(GPT4O_BLIND_REGRADE_PATH)

    # The counterfactual category in robyn_main_eval_results.json still carries
    # the OLD keyword-based-detector grades for GPT-4o. The LLM-judge re-grade
    # (regrade_gpt4o_counterfactual.py) lives in a separate file and must be
    # merged in explicitly, or GPT-4o's counterfactual number silently reverts
    # to the stale 77% figure instead of the re-graded number Table 1 reports.
    # "pre" uses the git-HEAD version of the re-grade file (before this
    # session's cf_091/cf_095 consistency fix); "post" uses the current one.
    gpt4o_cf_regrade_post = load_json(GPT4O_CF_REGRADE_PATH)
    gpt4o_cf_regrade_pre = load_json_at_head("AMA/empirical_rerun/results/gpt4o_counterfactual_regraded.json")
    gpt4o_post = merge_cf_regrade(gpt4o_post, gpt4o_cf_regrade_post)
    gpt4o_pre = merge_cf_regrade(gpt4o_pre, gpt4o_cf_regrade_pre)

    print("=" * 70)
    print("GPT-5 accuracy: PRE-correction (as originally graded, before the")
    print("2026-07-20 verification batch)")
    print("=" * 70)
    pre_acc = accuracy_by_category(gpt5_pre)
    for cat in CATEGORY_ORDER:
        a = pre_acc[cat]
        print(f"  {cat:28s} {a['pass']:3d}/{a['n']:3d} = {a['accuracy_pct']:5.1f}%  "
              f"CI [{a['ci_lo']:.1f}-{a['ci_hi']:.1f}]")

    print()
    print("=" * 70)
    print("GPT-5 accuracy: POST-correction (current, reported in Table 1)")
    print("=" * 70)
    post_acc = accuracy_by_category(gpt5_post)
    for cat in CATEGORY_ORDER:
        a = post_acc[cat]
        print(f"  {cat:28s} {a['pass']:3d}/{a['n']:3d} = {a['accuracy_pct']:5.1f}%  "
              f"CI [{a['ci_lo']:.1f}-{a['ci_hi']:.1f}]")

    print()
    print("=" * 70)
    print("Per-category correction count (post minus pre, in pass count)")
    print("=" * 70)
    total_corrections = 0
    for cat in CATEGORY_ORDER:
        delta = post_acc[cat]["pass"] - pre_acc[cat]["pass"]
        total_corrections += abs(delta)
        print(f"  {cat:28s} {delta:+d} pass-count change "
              f"({pre_acc[cat]['accuracy_pct']}% -> {post_acc[cat]['accuracy_pct']}%)")
    print(f"  TOTAL absolute corrections: {total_corrections}")

    print()
    print("=" * 70)
    print("Overall (excl. counterfactual), 400 in-scope queries")
    print("=" * 70)
    for label, acc in [("PRE ", pre_acc), ("POST", post_acc)]:
        k = sum(acc[c]["pass"] for c in CATEGORY_ORDER if c != "counterfactual_whatif")
        n = sum(acc[c]["n"] for c in CATEGORY_ORDER if c != "counterfactual_whatif")
        lo, hi = wilson_ci(k, n)
        print(f"  {label}: {k}/{n} = {100*k/n:.1f}%  CI [{lo:.1f}-{hi:.1f}]")

    print()
    print("=" * 70)
    print("GPT-4o accuracy: PRE-correction")
    print("=" * 70)
    gpt4o_pre_acc = accuracy_by_category(gpt4o_pre)
    for cat in CATEGORY_ORDER:
        a = gpt4o_pre_acc[cat]
        print(f"  {cat:28s} {a['pass']:3d}/{a['n']:3d} = {a['accuracy_pct']:5.1f}%  "
              f"CI [{a['ci_lo']:.1f}-{a['ci_hi']:.1f}]")

    print()
    print("=" * 70)
    print("GPT-4o accuracy: POST-correction (current, reported in Table 1)")
    print("=" * 70)
    gpt4o_post_acc = accuracy_by_category(gpt4o_post)
    for cat in CATEGORY_ORDER:
        a = gpt4o_post_acc[cat]
        print(f"  {cat:28s} {a['pass']:3d}/{a['n']:3d} = {a['accuracy_pct']:5.1f}%  "
              f"CI [{a['ci_lo']:.1f}-{a['ci_hi']:.1f}]")

    print()
    print("=" * 70)
    print("GPT-4o per-category correction count (post minus pre, in pass count)")
    print("=" * 70)
    gpt4o_total_corrections = 0
    for cat in CATEGORY_ORDER:
        delta = gpt4o_post_acc[cat]["pass"] - gpt4o_pre_acc[cat]["pass"]
        gpt4o_total_corrections += abs(delta)
        print(f"  {cat:28s} {delta:+d} pass-count change "
              f"({gpt4o_pre_acc[cat]['accuracy_pct']}% -> {gpt4o_post_acc[cat]['accuracy_pct']}%)")
    print(f"  TOTAL absolute corrections: {gpt4o_total_corrections}")

    def print_kappa_block(label, blind_data):
        print()
        print("=" * 70)
        print(f"Inter-rater agreement ({label}): original grade vs. blind independent")
        print("cross-architecture judge (Claude, blind to ground truth), n=500")
        print("=" * 70)
        by_cat_pairs = {}
        for r in blind_data:
            cat = r["category"]
            a = r["original_grade"]["pass"]
            b = r["blind_verdict"]["pass"]
            if b is None:
                continue
            by_cat_pairs.setdefault(cat, []).append((bool(a), bool(b)))

        all_pairs = []
        for cat in CATEGORY_ORDER:
            pairs = by_cat_pairs.get(cat, [])
            if not pairs:
                continue
            all_pairs.extend(pairs)
            agree = sum(1 for a, b in pairs if a == b)
            kappa = cohens_kappa(pairs)
            print(f"  {cat:28s} raw agreement {agree}/{len(pairs)} = {100*agree/len(pairs):.1f}%  "
                  f"kappa = {kappa:.3f}" if kappa is not None else "  n/a")

        overall_kappa = cohens_kappa(all_pairs)
        overall_agree = sum(1 for a, b in all_pairs if a == b)
        print(f"  {'OVERALL':28s} raw agreement {overall_agree}/{len(all_pairs)} = "
              f"{100*overall_agree/len(all_pairs):.1f}%  kappa = {overall_kappa:.3f}")
        return by_cat_pairs, all_pairs, overall_kappa, overall_agree

    by_cat_pairs, all_pairs, overall_kappa, overall_agree = print_kappa_block("GPT-5", blind)
    by_cat_pairs_gpt4o, all_pairs_gpt4o, overall_kappa_gpt4o, overall_agree_gpt4o = print_kappa_block(
        "GPT-4o", blind_gpt4o
    )

    print()
    print("=" * 70)
    print("McNemar's paired test: GPT-5 vs GPT-4o on identical items")
    print("=" * 70)
    mcnemar_overall = mcnemar_test(
        gpt5_post, gpt4o_post, [c for c in CATEGORY_ORDER if c != "counterfactual_whatif"]
    )
    print(f"  Overall (excl. counterfactual, n=400): {mcnemar_overall}")
    mcnemar_cf = mcnemar_test(gpt5_post, gpt4o_post, ["counterfactual_whatif"])
    print(f"  Counterfactual only (n=100): {mcnemar_cf}")

    # Write machine-readable summary for downstream use (paper text should
    # quote these numbers, not hand-typed copies).
    def agreement_block(by_cat_pairs, all_pairs, overall_kappa, overall_agree):
        return {
            "by_category": {
                cat: {
                    "raw_agreement_pct": round(100 * sum(1 for a, b in by_cat_pairs.get(cat, []) if a == b) /
                                                len(by_cat_pairs[cat]), 1) if by_cat_pairs.get(cat) else None,
                    "kappa": round(cohens_kappa(by_cat_pairs.get(cat, [])), 3) if by_cat_pairs.get(cat) else None,
                    "n": len(by_cat_pairs.get(cat, [])),
                }
                for cat in CATEGORY_ORDER
            },
            "overall": {
                "raw_agreement_pct": round(100 * overall_agree / len(all_pairs), 1),
                "kappa": round(overall_kappa, 3),
                "n": len(all_pairs),
            },
        }

    summary = {
        "gpt5_pre_correction": pre_acc,
        "gpt5_post_correction": post_acc,
        "gpt4o_pre_correction": gpt4o_pre_acc,
        "gpt4o_post_correction": gpt4o_post_acc,
        "per_category_correction_delta": {
            "gpt5": {cat: post_acc[cat]["pass"] - pre_acc[cat]["pass"] for cat in CATEGORY_ORDER},
            "gpt4o": {cat: gpt4o_post_acc[cat]["pass"] - gpt4o_pre_acc[cat]["pass"] for cat in CATEGORY_ORDER},
        },
        "overall_excl_counterfactual": {
            "gpt5_pre": {"pass": sum(pre_acc[c]["pass"] for c in CATEGORY_ORDER if c != "counterfactual_whatif"),
                         "n": sum(pre_acc[c]["n"] for c in CATEGORY_ORDER if c != "counterfactual_whatif")},
            "gpt5_post": {"pass": sum(post_acc[c]["pass"] for c in CATEGORY_ORDER if c != "counterfactual_whatif"),
                          "n": sum(post_acc[c]["n"] for c in CATEGORY_ORDER if c != "counterfactual_whatif")},
            "gpt4o_pre": {"pass": sum(gpt4o_pre_acc[c]["pass"] for c in CATEGORY_ORDER if c != "counterfactual_whatif"),
                          "n": sum(gpt4o_pre_acc[c]["n"] for c in CATEGORY_ORDER if c != "counterfactual_whatif")},
            "gpt4o_post": {"pass": sum(gpt4o_post_acc[c]["pass"] for c in CATEGORY_ORDER if c != "counterfactual_whatif"),
                           "n": sum(gpt4o_post_acc[c]["n"] for c in CATEGORY_ORDER if c != "counterfactual_whatif")},
        },
        "agreement_vs_blind_judge": {
            "gpt5": agreement_block(by_cat_pairs, all_pairs, overall_kappa, overall_agree),
            "gpt4o": agreement_block(by_cat_pairs_gpt4o, all_pairs_gpt4o, overall_kappa_gpt4o, overall_agree_gpt4o),
        },
        "mcnemar_gpt5_vs_gpt4o": {
            "excl_counterfactual": mcnemar_overall,
            "counterfactual_only": mcnemar_cf,
        },
    }
    out_path = REPO_ROOT / "AMA/empirical_rerun/results/FINAL_VERIFIED_NUMBERS.json"
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print()
    print(f"Wrote machine-readable summary to {out_path}")


if __name__ == "__main__":
    main()

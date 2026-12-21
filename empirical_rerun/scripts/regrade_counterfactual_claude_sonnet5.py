"""
Re-grade the already-generated Claude Sonnet 5 counterfactual responses.
The first pass's judge model (gpt-5-chat-latest, matching the paper's original
pinned judge) returned HTTP 404 "deprecated" on every call, so every grade
came back None -- the previous "0%" figure was a broken-grader artifact, not
a real result. This re-grades the SAVED responses only (no new generation
calls) using gpt-5.3-chat-latest, the current "-chat-latest" tier analog.

Usage (from the AMA/ repo root): python3 empirical_rerun/scripts/regrade_counterfactual_claude_sonnet5.py
"""
import json
import math
import os

from dotenv import load_dotenv
from openai import OpenAI

import run_evaluation as main_eval

load_dotenv("empirical_rerun/.env")

RESULTS_PATH = "empirical_rerun/results/counterfactual_claude_sonnet5_results.json"
GPT5_MAIN_RESULTS_PATH = "empirical_rerun/results/robyn_main_eval_results_gpt5.json"
SUMMARY_PATH = "empirical_rerun/results/COUNTERFACTUAL_CROSS_VENDOR_RESULTS.json"

JUDGE_MODEL = "gpt-5.3-chat-latest"

client_judge = OpenAI(api_key=os.environ["OPENAI_API_KEY_JUDGE"], base_url=os.environ["OPENAI_BASE_URL"])


def grade_counterfactual(response_text):
    try:
        resp = client_judge.chat.completions.create(
            model=JUDGE_MODEL,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": main_eval.CF_JUDGE_SYSTEM_PROMPT},
                {"role": "user", "content": f"RESPONSE TO GRADE:\n{response_text}"},
            ],
        )
        parsed = json.loads(resp.choices[0].message.content)
        return {"pass": bool(parsed["pass"]), "reason": parsed.get("reasoning", "")}
    except Exception as e:
        return {"pass": None, "reason": f"judge call failed: {e}"}


def wilson_ci(k, n, z=1.96):
    p = k / n
    denom = 1 + z**2 / n
    center = p + z**2 / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))
    return (center - margin) / denom * 100, (center + margin) / denom * 100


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
    return {"gpt5_only_pass": b, "claude_only_pass": c, "chi2": round(chi2, 3), "p_value": round(p, 4)}


def main():
    with open(RESULTS_PATH) as f:
        results = json.load(f)

    n_failed_before = sum(1 for r in results if r["grade"]["pass"] is None)
    print(f"Re-grading {len(results)} items ({n_failed_before} had null grades from the dead judge model)")

    for i, r in enumerate(results):
        if r["response"].startswith("ERROR"):
            continue
        r["grade"] = grade_counterfactual(r["response"])
        if (i + 1) % 20 == 0:
            print(f"  {i+1}/{len(results)} re-graded")

    with open(RESULTS_PATH, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Saved re-graded results to {RESULTS_PATH}")

    still_null = [r["query_meta"]["id"] for r in results if r["grade"]["pass"] is None]
    if still_null:
        print(f"WARNING: {len(still_null)} items still have null grades: {still_null}")

    claude_cf_by_id = {r["query_meta"]["id"]: r["grade"]["pass"] for r in results}
    n = len(claude_cf_by_id)
    k_claude = sum(1 for v in claude_cf_by_id.values() if v)
    lo, hi = wilson_ci(k_claude, n)
    print(f"\nClaude Sonnet 5 counterfactual accuracy: {k_claude}/{n} = {100*k_claude/n:.1f}% CI [{lo:.1f}-{hi:.1f}]")

    with open(GPT5_MAIN_RESULTS_PATH) as f:
        gpt5_all = json.load(f)
    gpt5_cf_by_id = {
        r["query_meta"]["id"]: r["grade"]["pass"]
        for r in gpt5_all
        if r["query_meta"]["category"] == "counterfactual_whatif"
    }
    k_gpt5 = sum(1 for v in gpt5_cf_by_id.values() if v)
    n_gpt5 = len(gpt5_cf_by_id)
    lo5, hi5 = wilson_ci(k_gpt5, n_gpt5)
    print(f"GPT-5 counterfactual accuracy (reference): {k_gpt5}/{n_gpt5} = {100*k_gpt5/n_gpt5:.1f}% CI [{lo5:.1f}-{hi5:.1f}]")

    common_ids = set(gpt5_cf_by_id) & set(claude_cf_by_id)
    test = mcnemar(
        {i: gpt5_cf_by_id[i] for i in common_ids},
        {i: claude_cf_by_id[i] for i in common_ids},
    )
    print(f"\nMcNemar's test, GPT-5 vs. Claude Sonnet 5 (counterfactual, n={len(common_ids)} paired items):")
    print(f"  {test}")

    summary = {
        "judge_model_note": "original gpt-5-chat-latest judge was deprecated (HTTP 404); re-graded with gpt-5.3-chat-latest",
        "claude_sonnet5": {"pass": k_claude, "n": n, "accuracy_pct": round(100 * k_claude / n, 1),
                           "ci_lo": round(lo, 1), "ci_hi": round(hi, 1)},
        "gpt5_reference": {"pass": k_gpt5, "n": n_gpt5, "accuracy_pct": round(100 * k_gpt5 / n_gpt5, 1),
                            "ci_lo": round(lo5, 1), "ci_hi": round(hi5, 1)},
        "mcnemar_gpt5_vs_claude": test,
    }
    with open(SUMMARY_PATH, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nWrote {SUMMARY_PATH}")


if __name__ == "__main__":
    main()

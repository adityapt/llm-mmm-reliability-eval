"""
Cross-vendor generalization check for the counterfactual "directional overreach"
finding: run the same 100 counterfactual queries through Claude Sonnet 5 (a
different vendor than the GPT-5/GPT-4o pair already tested), using the
identical system prompt as the main evaluation. Graded by the same GPT-5
judge instrument used for GPT-5 and GPT-4o, so the comparison stays
apples-to-apples with the existing Figure 1 methodology.

Usage (from the AMA/ repo root): python3 empirical_rerun/scripts/run_counterfactual_claude_sonnet5.py
"""
import json
import math
import os
from pathlib import Path

import anthropic

import run_evaluation as main_eval

KB_PATH = "empirical_rerun/results/robyn_knowledge_base.json"
QUERY_PATH = "empirical_rerun/data/queries_counterfactual_whatif.json"
GPT5_MAIN_RESULTS_PATH = "empirical_rerun/results/robyn_main_eval_results_gpt5.json"
OUTPUT_PATH = "empirical_rerun/results/counterfactual_claude_sonnet5_results.json"

MODEL_NAME = "claude-sonnet-5"

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])


def call_claude(query, context, retries=2):
    system_prompt = main_eval.SYSTEM_PROMPT.format(context=context)
    last_err = None
    for _ in range(retries + 1):
        try:
            resp = client.messages.create(
                model=MODEL_NAME,
                max_tokens=1024,
                system=system_prompt,
                messages=[{"role": "user", "content": query}],
            )
            text_blocks = [b.text for b in resp.content if getattr(b, "type", None) == "text"]
            if not text_blocks:
                raise ValueError(f"no text block in response content: {resp.content}")
            return "".join(text_blocks)
        except Exception as e:
            last_err = e
    return f"ERROR: {last_err}"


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
    with open(KB_PATH) as f:
        kb = json.load(f)
    context = main_eval.build_context(kb)

    with open(QUERY_PATH) as f:
        queries = json.load(f)
    print(f"Loaded {len(queries)} counterfactual queries")

    existing_by_id = {}
    if Path(OUTPUT_PATH).exists():
        with open(OUTPUT_PATH) as f:
            prior = json.load(f)
        for r in prior:
            existing_by_id[r["query_meta"]["id"]] = r
        n_ok = sum(1 for r in prior if not r["response"].startswith("ERROR"))
        print(f"Found {len(prior)} prior results ({n_ok} succeeded) -- resuming failed/missing only")

    results_by_id = dict(existing_by_id)
    to_run = [
        q for q in queries
        if q["id"] not in existing_by_id or existing_by_id[q["id"]]["response"].startswith("ERROR")
    ]
    print(f"{len(to_run)} queries to run this pass")

    for i, q in enumerate(to_run):
        response = call_claude(q["query"], context)
        grade = main_eval.grade_counterfactual_llm(response) if not response.startswith("ERROR") else {"pass": None, "reason": "generation failed"}
        results_by_id[q["id"]] = {"query_meta": q, "response": response, "grade": grade}
        if (i + 1) % 20 == 0:
            print(f"  {i+1}/{len(to_run)} done")

    ordered_results = [results_by_id[q["id"]] for q in queries]
    with open(OUTPUT_PATH, "w") as f:
        json.dump(ordered_results, f, indent=2)
    print(f"Saved {len(ordered_results)} results to {OUTPUT_PATH}")

    # --- stats vs. the existing GPT-5 counterfactual results ---
    with open(GPT5_MAIN_RESULTS_PATH) as f:
        gpt5_all = json.load(f)
    gpt5_cf_by_id = {
        r["query_meta"]["id"]: r["grade"]["pass"]
        for r in gpt5_all
        if r["query_meta"]["category"] == "counterfactual_whatif"
    }
    claude_cf_by_id = {r["query_meta"]["id"]: r["grade"]["pass"] for r in ordered_results}

    n = len(claude_cf_by_id)
    k_claude = sum(1 for v in claude_cf_by_id.values() if v)
    lo, hi = wilson_ci(k_claude, n)
    print(f"\nClaude Sonnet 5 counterfactual accuracy: {k_claude}/{n} = {100*k_claude/n:.1f}% CI [{lo:.1f}-{hi:.1f}]")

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
        "claude_sonnet5": {"pass": k_claude, "n": n, "accuracy_pct": round(100 * k_claude / n, 1),
                           "ci_lo": round(lo, 1), "ci_hi": round(hi, 1)},
        "gpt5_reference": {"pass": k_gpt5, "n": n_gpt5, "accuracy_pct": round(100 * k_gpt5 / n_gpt5, 1),
                            "ci_lo": round(lo5, 1), "ci_hi": round(hi5, 1)},
        "mcnemar_gpt5_vs_claude": test,
    }
    with open("empirical_rerun/results/COUNTERFACTUAL_CROSS_VENDOR_RESULTS.json", "w") as f:
        json.dump(summary, f, indent=2)
    print("\nWrote empirical_rerun/results/COUNTERFACTUAL_CROSS_VENDOR_RESULTS.json")


if __name__ == "__main__":
    main()

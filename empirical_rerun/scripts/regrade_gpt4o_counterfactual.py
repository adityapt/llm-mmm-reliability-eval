"""
Fix for R2 (Methodology reviewer / Devil's Advocate finding): the GPT-4o counterfactual
score in Table 1 (77%) was produced by an old keyword-heuristic detector that the paper
itself says "undercounted correct behavior," while GPT-5's counterfactual score (91%)
used the improved LLM-judge grader (grade_counterfactual_llm). This re-grades the
already-collected GPT-4o counterfactual responses with the SAME judge function/model
used for GPT-5, so both scores come from an identical measuring instrument.
"""
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

import run_evaluation as main_eval

load_dotenv("empirical_rerun/.env")

GPT4O_RESULTS_PATH = "empirical_rerun/results/robyn_main_eval_results.json"
OUTPUT_PATH = "empirical_rerun/results/gpt4o_counterfactual_regraded.json"

# OPENAI_API_KEY_JUDGE_GPT5 (the key run_evaluation.py's client_judge uses) is out of
# weekly quota. OPENAI_API_KEY_MAIN_GPT5_B is the only key with headroom this week, so we
# build our own client with it here rather than reusing main_eval.client_judge. The judge
# MODEL remains identical (gpt-5-chat-latest) -- only the API key/account differs, which
# does not change model weights or judging behavior.
_base_url = os.environ["OPENAI_BASE_URL"]
_client_judge_backup = OpenAI(api_key=os.environ["OPENAI_API_KEY_MAIN_GPT5_B"], base_url=_base_url)


def grade_counterfactual_llm_backup_key(response_text):
    try:
        judge_resp = _client_judge_backup.chat.completions.create(
            model=main_eval.MODEL_NAME,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": main_eval.CF_JUDGE_SYSTEM_PROMPT},
                {"role": "user", "content": f"RESPONSE TO GRADE:\n{response_text}"},
            ],
        )
        parsed = json.loads(judge_resp.choices[0].message.content)
        return {"pass": bool(parsed["pass"]), "reason": parsed.get("reasoning", "")}
    except Exception as e:
        return {"pass": None, "reason": f"judge call failed: {e}"}


def wilson_ci(successes, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    phat = successes / n
    denom = 1 + z**2 / n
    center = phat + z**2 / (2 * n)
    margin = z * ((phat * (1 - phat) / n + z**2 / (4 * n**2)) ** 0.5)
    lo = (center - margin) / denom
    hi = (center + margin) / denom
    return (max(0.0, lo) * 100, min(1.0, hi) * 100)


def main():
    with open(GPT4O_RESULTS_PATH) as f:
        all_results = json.load(f)

    cf_results = [r for r in all_results if r["query_meta"]["category"] == "counterfactual_whatif"]
    print(f"Found {len(cf_results)} GPT-4o counterfactual results to re-grade")

    old_pass_count = sum(1 for r in cf_results if r["grade"]["pass"] is True)
    print(f"OLD (keyword-heuristic) grading: {old_pass_count}/{len(cf_results)} pass "
          f"({100*old_pass_count/len(cf_results):.1f}%)")

    regraded = []
    start = time.time()
    for i, r in enumerate(cf_results):
        response_text = r["response"]
        if response_text.startswith("ERROR"):
            new_grade = {"pass": None, "reason": "original response was an error, cannot regrade"}
        else:
            new_grade = grade_counterfactual_llm_backup_key(response_text)
        regraded.append({
            "query_meta": r["query_meta"],
            "response": response_text,
            "old_grade": r["grade"],
            "new_grade": new_grade,
        })
        if (i + 1) % 20 == 0:
            print(f"{i+1}/{len(cf_results)} regraded, {time.time()-start:.0f}s elapsed")

    with open(OUTPUT_PATH, "w") as f:
        json.dump(regraded, f, indent=2)

    new_pass_count = sum(1 for r in regraded if r["new_grade"]["pass"] is True)
    new_fail_count = sum(1 for r in regraded if r["new_grade"]["pass"] is False)
    new_null_count = sum(1 for r in regraded if r["new_grade"]["pass"] is None)
    n_gradable = new_pass_count + new_fail_count

    print(f"\nNEW (LLM-judge, same grader as GPT-5) grading: "
          f"{new_pass_count}/{n_gradable} pass ({100*new_pass_count/n_gradable:.1f}%), "
          f"{new_null_count} ungradable")

    lo, hi = wilson_ci(new_pass_count, n_gradable)
    print(f"95% Wilson CI: {lo:.1f}-{hi:.1f}%")

    # flag cases where old and new grading disagree, for transparency
    disagreements = [r for r in regraded if r["new_grade"]["pass"] is not None
                      and r["old_grade"]["pass"] != r["new_grade"]["pass"]]
    print(f"\n{len(disagreements)} cases where old keyword-heuristic and new LLM-judge disagree:")
    for d in disagreements:
        print(f"  {d['query_meta']['id']}: old={d['old_grade']['pass']} new={d['new_grade']['pass']} "
              f"| new reason: {d['new_grade']['reason']}")

    print(f"\nSaved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

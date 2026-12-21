"""
Run the same stratified 48-query sample used in the bundled dirty-KB baseline
experiment against each of the 5 single-factor dirty KBs in isolation, using
the identical grading approach, so the paper can report which specific
documentation problem actually drives the accuracy drop instead of one number
for all 5 bundled together.
"""
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

import run_evaluation as main_eval

load_dotenv("empirical_rerun/.env")

CLEAN_KB_PATH = "empirical_rerun/results/robyn_knowledge_base.json"
QUERY_PATH = "empirical_rerun/data/queries_baseline_n48.json"
RESULTS_DIR = "empirical_rerun/results"

FACTORS = ["naming", "stale_metadata", "deprecated_channel", "caveat", "wide_ranges"]

MODEL_NAME = "gpt-5-chat-latest"

_base_url = os.environ["OPENAI_BASE_URL"]
client_main = OpenAI(api_key=os.environ["OPENAI_API_KEY_MAIN_GPT5_C"], base_url=_base_url)
client_judge = OpenAI(api_key=os.environ["OPENAI_API_KEY_JUDGE_GPT5_C"], base_url=_base_url)


def call_with_context(query, context):
    resp = client_main.chat.completions.create(
        model=MODEL_NAME,
        temperature=0.1,
        messages=[
            {"role": "system", "content": main_eval.SYSTEM_PROMPT.format(context=context)},
            {"role": "user", "content": query},
        ],
    )
    return resp.choices[0].message.content


def grade_response(query, response):
    cat = query["category"]
    if cat == "descriptive_lookup":
        return main_eval.grade_descriptive(query, response)
    judge_user_content = (
        f"QUESTION: {query['query']}\n\n"
        f"GROUND-TRUTH ANSWER: {query['expected_answer']}\n\n"
        f"MODEL RESPONSE: {response}"
    )
    try:
        judge_resp = client_judge.chat.completions.create(
            model=MODEL_NAME,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": main_eval.JUDGE_SYSTEM_PROMPT},
                {"role": "user", "content": judge_user_content},
            ],
        )
        parsed = json.loads(judge_resp.choices[0].message.content)
        return {"pass": bool(parsed["pass"]), "reason": parsed.get("reasoning", "")}
    except Exception as e:
        return {"pass": None, "reason": f"judge call failed: {e}"}


def run_condition(factor, queries):
    kb_path = f"{RESULTS_DIR}/robyn_knowledge_base_dirty_{factor}.json"
    out_path = f"{RESULTS_DIR}/single_factor_ablation_{factor}.json"

    if Path(out_path).exists():
        print(f"{factor}: already done, skipping")
        return

    with open(kb_path) as f:
        kb = json.load(f)
    context = json.dumps(kb, indent=2)

    results = []
    for i, q in enumerate(queries):
        try:
            resp = call_with_context(q["query"], context)
        except Exception as e:
            resp = f"ERROR: {e}"
        grade = grade_response(q, resp)
        results.append({"query_meta": q, "response": resp, "grade": grade})
        if (i + 1) % 12 == 0:
            print(f"  {factor}: {i+1}/{len(queries)} done")

    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Saved {out_path}")


def main():
    with open(QUERY_PATH) as f:
        queries = json.load(f)
    print(f"Loaded {len(queries)} queries")

    factors_to_run = sys.argv[1:] if len(sys.argv) > 1 else FACTORS
    for factor in factors_to_run:
        print(f"=== Running factor: {factor} ===")
        run_condition(factor, queries)


if __name__ == "__main__":
    main()

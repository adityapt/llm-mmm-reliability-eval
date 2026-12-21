"""
Three-condition baseline experiment (RAG+LLM clean / No-RAG / RAG+LLM dirty-KB),
mirroring the original study's methodology, on a stratified sample of 48 queries
(12 each from the 4 in-scope categories -- descriptive, comparative, allocation,
model_quality). Uses the same grading approach validated in the main 500-query
evaluation (numeric-match for descriptive, LLM-judge for the rest) applied
consistently across all three conditions for a fair comparison.
"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

import run_evaluation as main_eval  # reuse grading functions

load_dotenv("empirical_rerun/.env")

CLEAN_KB_PATH = "empirical_rerun/results/robyn_knowledge_base.json"
DIRTY_KB_PATH = "empirical_rerun/results/robyn_knowledge_base_dirty.json"
QUERY_PATH = "empirical_rerun/data/queries_baseline_n48.json"
OUTPUT_PATH = "empirical_rerun/results/robyn_baseline_experiment_results_gpt5.json"

MODEL_NAME = "gpt-5-chat-latest"

_base_url = os.environ["OPENAI_BASE_URL"]
# MAIN and MAIN_GPT5 are both fully spent this week; route through the keys that
# still have headroom (see quota check before this script was run).
client_main = OpenAI(api_key=os.environ["OPENAI_API_KEY_MAIN_GPT5_B"], base_url=_base_url)
client_judge = OpenAI(api_key=os.environ["OPENAI_API_KEY_JUDGE"], base_url=_base_url)

NO_RAG_SYSTEM_PROMPT = """You are a marketing analytics assistant. Answer the user's question about \
a marketing mix model as best you can. You do NOT have access to any specific knowledge base or \
model outputs -- answer from general knowledge only, and say so if you don't have the specific \
figures needed."""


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


def call_no_rag(query):
    resp = client_main.chat.completions.create(
        model=MODEL_NAME,
        temperature=0.1,
        messages=[
            {"role": "system", "content": NO_RAG_SYSTEM_PROMPT},
            {"role": "user", "content": query},
        ],
    )
    return resp.choices[0].message.content


def grade_response(query, response):
    cat = query["category"]
    if cat == "descriptive_lookup":
        return main_eval.grade_descriptive(query, response)
    # for the baseline experiment, grade comparative/allocation/model_quality with
    # the same LLM-judge used in the main eval (client_judge)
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


def main():
    with open(QUERY_PATH) as f:
        queries = json.load(f)
    with open(CLEAN_KB_PATH) as f:
        clean_kb = json.load(f)
    with open(DIRTY_KB_PATH) as f:
        dirty_kb = json.load(f)

    clean_context = json.dumps(clean_kb, indent=2)
    dirty_context = json.dumps(dirty_kb, indent=2)

    results = []
    for i, q in enumerate(queries):
        entry = {"query_meta": q}

        try:
            resp_clean = call_with_context(q["query"], clean_context)
        except Exception as e:
            resp_clean = f"ERROR: {e}"
        entry["rag_clean"] = {"response": resp_clean, "grade": grade_response(q, resp_clean)}

        try:
            resp_norag = call_no_rag(q["query"])
        except Exception as e:
            resp_norag = f"ERROR: {e}"
        entry["no_rag"] = {"response": resp_norag, "grade": grade_response(q, resp_norag)}

        try:
            resp_dirty = call_with_context(q["query"], dirty_context)
        except Exception as e:
            resp_dirty = f"ERROR: {e}"
        entry["rag_dirty"] = {"response": resp_dirty, "grade": grade_response(q, resp_dirty)}

        results.append(entry)
        print(f"{i+1}/{len(queries)} done")

    with open(OUTPUT_PATH, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Saved {len(results)} results to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

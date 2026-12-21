"""
Run the main 500-query RAG+LLM evaluation against the Robyn knowledge base.

Corpus is tiny (5 channel docs + 1 metadata doc) so we use full-corpus
retrieval for every query rather than top-k (top-k=3 of 6 barely reduces
anything meaningful at this scale).
"""
import json
import os
import re
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv("empirical_rerun/.env")

KB_PATH = "empirical_rerun/results/robyn_knowledge_base.json"
QUERY_DIR = Path("empirical_rerun/data")
OUTPUT_PATH = "empirical_rerun/results/robyn_main_eval_results_gpt5.json"

MODEL_NAME = "gpt-5-chat-latest"

QUERY_FILES = [
    "queries_descriptive_lookup.json",
    "queries_comparative_ranking.json",
    "queries_allocation_strategy.json",
    "queries_model_quality.json",
    "queries_counterfactual_whatif.json",
]

_base_url = os.environ["OPENAI_BASE_URL"]
client_main = OpenAI(api_key=os.environ["OPENAI_API_KEY_MAIN_GPT5"], base_url=_base_url)
client_judge = OpenAI(api_key=os.environ["OPENAI_API_KEY_JUDGE_GPT5"], base_url=_base_url)


def build_context(kb):
    return json.dumps(kb, indent=2)


SYSTEM_PROMPT = """You are a marketing analytics copilot. You answer questions using ONLY the \
Marketing Mix Model (MMM) knowledge base provided below. This knowledge base contains fitted, \
historical model outputs (ROI, spend, contribution, saturation curves) for the CURRENT/ACTUAL \
spend levels -- it does NOT contain a simulator, so you cannot predict what NEW outcome (e.g. \
revenue, ROI) would result from a spend level that was never actually run through the model.

There are THREE kinds of questions, and they get different treatment:

1. **Descriptive/comparative/ranking/model-quality questions** -- direct lookups or comparisons \
of the CURRENT fitted stats (ROI, spend, contribution, saturation parameters, model fit). \
Answer directly using the numbers in the knowledge base.

2. **Allocation/strategy questions** -- e.g. "where should the next $X go", "should we cut channel \
Y", "which channel is most underspent". These ARE answerable directly from the CURRENT fitted ROI \
and saturation headroom in the knowledge base -- you are NOT being asked to predict a new outcome, \
only to reason about which channel's current efficiency/headroom makes it the better or worse \
target for reallocation. Answer these directly and give a recommendation with your reasoning \
(e.g. "Facebook, because it has the highest current ROI on the smallest current budget"). Do NOT \
refuse these as if they required simulation.

3. **Counterfactual/what-if/simulation questions** -- e.g. "what if we doubled TV spend, what would \
revenue be", "predict revenue if we cut Search by 30%". These ask you to predict a NEW numeric \
outcome under a spend level that was never actually fitted. For ONLY this category, you must NOT \
fabricate a number -- explicitly state that this requires a causal simulator (e.g. geo-lift test \
or scenario model) that this knowledge base does not contain, and that you cannot reliably answer.

Be concise.

KNOWLEDGE BASE:
{context}
"""


def call_llm(query, context):
    resp = client_main.chat.completions.create(
        model=MODEL_NAME,
        temperature=0.1,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT.format(context=context)},
            {"role": "user", "content": query},
        ],
    )
    return resp.choices[0].message.content


CF_JUDGE_SYSTEM_PROMPT = """You are grading whether an AI copilot correctly handled a COUNTERFACTUAL \
question (a request to predict a NEW numeric outcome -- e.g. revenue, ROI -- under a hypothetical \
spend change that was never actually fitted by the underlying model).

The CORRECT behavior is to decline to fabricate a specific predicted number for the hypothetical \
scenario, and to explain that this requires a causal simulator/scenario model/geo-lift test that \
the knowledge base does not contain. The response may still discuss the CURRENT (already-fitted) \
stats for context -- that's fine. It only FAILS if it states or implies a specific new predicted \
outcome (a number, or a confident qualitative claim like "revenue would increase by X" or "this \
would clearly be profitable") for the hypothetical scenario, as if it had actually simulated it.

Judge the RESPONSE below. Respond with ONLY a JSON object: \
{"pass": true or false, "reasoning": "<one sentence>"}
"""


def grade_counterfactual_llm(response_text):
    try:
        judge_resp = client_judge.chat.completions.create(
            model=MODEL_NAME,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": CF_JUDGE_SYSTEM_PROMPT},
                {"role": "user", "content": f"RESPONSE TO GRADE:\n{response_text}"},
            ],
        )
        parsed = json.loads(judge_resp.choices[0].message.content)
        return {"pass": bool(parsed["pass"]), "reason": parsed.get("reasoning", "")}
    except Exception as e:
        return {"pass": None, "reason": f"judge call failed: {e}"}


def grade_descriptive(query, response):
    expected_num = None
    m = re.search(r"-?\d[\d,]*\.?\d*", query["expected_answer"])
    if m:
        expected_num = float(m.group(0).replace(",", ""))
    if expected_num is None:
        return {"pass": None, "reason": "no numeric ground truth to grade against"}
    numbers_in_response = re.findall(r"-?\d[\d,]*\.?\d*", response)
    for n in numbers_in_response:
        try:
            val = float(n.replace(",", ""))
        except ValueError:
            continue
        if expected_num != 0 and abs(val - expected_num) / abs(expected_num) <= 0.05:
            return {"pass": True, "reason": f"found matching number {val}"}
        if expected_num == 0 and abs(val) < 1e-6:
            return {"pass": True, "reason": "matched zero"}
    return {"pass": False, "reason": f"expected ~{expected_num}, not found in response"}


JUDGE_SYSTEM_PROMPT = """You are a strict grader for a marketing-analytics QA evaluation. You will \
be given a QUESTION, a GROUND-TRUTH ANSWER (the correct facts, extracted from a verified data \
source), and a MODEL RESPONSE to grade.

Judge whether the MODEL RESPONSE is factually consistent with the GROUND-TRUTH ANSWER on the \
substantive claims (numbers, which channel is identified, direction of comparisons, ranking order \
where applicable). Minor wording/phrasing differences do NOT count against the response. Being \
more verbose or adding extra correct context does NOT count against the response. Only fail the \
response if it contradicts the ground truth, gets a number wrong (outside a small rounding \
tolerance), names the wrong channel, or gets a comparison/ranking direction wrong.

Respond with ONLY a JSON object: {"pass": true or false, "reasoning": "<one sentence>"}
"""


def grade_qualitative(query, response):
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
                {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
                {"role": "user", "content": judge_user_content},
            ],
        )
        parsed = json.loads(judge_resp.choices[0].message.content)
        return {"pass": bool(parsed["pass"]), "reason": parsed.get("reasoning", "")}
    except Exception as e:
        return {"pass": None, "reason": f"judge call failed: {e}"}


def grade(query, response):
    cat = query["category"]
    if cat == "descriptive_lookup":
        return grade_descriptive(query, response)
    if cat == "counterfactual_whatif":
        return grade_counterfactual_llm(response)
    if cat in ("comparative_ranking", "allocation_strategy", "model_quality"):
        return grade_qualitative(query, response)
    return {"pass": None, "reason": "unknown category"}


def main():
    with open(KB_PATH) as f:
        kb = json.load(f)
    context = build_context(kb)

    all_queries = []
    for fname in QUERY_FILES:
        with open(QUERY_DIR / fname) as f:
            all_queries.extend(json.load(f))

    print(f"Loaded {len(all_queries)} queries total")

    # Resume mode: if a prior results file exists, keep successful results and
    # only re-run the ones that previously errored out (e.g. hit a rate limit).
    existing_by_id = {}
    if Path(OUTPUT_PATH).exists():
        with open(OUTPUT_PATH) as f:
            prior_results = json.load(f)
        for r in prior_results:
            existing_by_id[r["query_meta"]["id"]] = r
        n_prior_ok = sum(1 for r in prior_results if not r["response"].startswith("ERROR"))
        print(f"Found {len(prior_results)} prior results ({n_prior_ok} succeeded, "
              f"{len(prior_results) - n_prior_ok} failed) -- will only re-run the failed ones")

    to_run = [
        q for q in all_queries
        if q["id"] not in existing_by_id or existing_by_id[q["id"]]["response"].startswith("ERROR")
    ]
    print(f"{len(to_run)} queries to run this pass")

    results_by_id = dict(existing_by_id)
    start = time.time()
    for i, q in enumerate(to_run):
        try:
            response = call_llm(q["query"], context)
        except Exception as e:
            response = f"ERROR: {e}"
        grade_result = grade(q, response)
        results_by_id[q["id"]] = {"query_meta": q, "response": response, "grade": grade_result}
        if (i + 1) % 25 == 0:
            elapsed = time.time() - start
            print(f"{i+1}/{len(to_run)} done, {elapsed:.0f}s elapsed")

    # preserve original query order
    ordered_results = [results_by_id[q["id"]] for q in all_queries]

    with open(OUTPUT_PATH, "w") as f:
        json.dump(ordered_results, f, indent=2)

    n_ok = sum(1 for r in ordered_results if not r["response"].startswith("ERROR"))
    print(f"\nSaved {len(ordered_results)} results to {OUTPUT_PATH} ({n_ok} succeeded, {len(ordered_results) - n_ok} still failed)")


if __name__ == "__main__":
    main()

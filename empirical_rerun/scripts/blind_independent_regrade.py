"""
Blind independent re-grade of all 500 GPT-5 responses using a genuinely
different model (Claude, via the Anthropic API) as the judge -- NOT GPT-5,
which was the original judge.

Critical difference from the earlier "independent re-grade": this judge is
NEVER shown the query file's `expected_answer` (my ground truth) or the
original judge's verdict. It only sees: the raw knowledge base, the query,
and the model's response. It forms its own opinion from scratch.

For allocation_strategy specifically, the judge is told to grade on whether
the response is DEFENSIBLE given the raw data (a genuine strategy question
can have more than one reasonable answer), not whether it matches one
predetermined "correct" choice -- this is the category where my own ground
truth was shown (via human review) to embed a contestable normative opinion.
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import anthropic

KB_PATH = "empirical_rerun/results/robyn_knowledge_base.json"
QUERY_DIR = Path("empirical_rerun/data")

TARGET = sys.argv[1] if len(sys.argv) > 1 else "gpt5"
if TARGET == "gpt5":
    RESULTS_PATH = "empirical_rerun/results/robyn_main_eval_results_gpt5.json"
    CF_REGRADE_PATH = None
    OUTPUT_PATH = "empirical_rerun/results/blind_independent_regrade_claude.json"
elif TARGET == "gpt4o":
    RESULTS_PATH = "empirical_rerun/results/robyn_main_eval_results.json"
    # GPT-4o's counterfactual category in the main results file still carries the
    # OLD keyword-based-detector grades; the LLM-judge re-grade lives separately
    # and must be merged in before comparing against the blind judge, or every
    # counterfactual item looks like a spurious disagreement against stale grades.
    CF_REGRADE_PATH = "empirical_rerun/results/gpt4o_counterfactual_regraded.json"
    OUTPUT_PATH = "empirical_rerun/results/blind_independent_regrade_claude_gpt4o.json"
else:
    raise ValueError(f"unknown target {TARGET!r}, expected 'gpt5' or 'gpt4o'")

MODEL_NAME = "claude-sonnet-5"

QUERY_FILES = [
    "queries_descriptive_lookup.json",
    "queries_comparative_ranking.json",
    "queries_allocation_strategy.json",
    "queries_model_quality.json",
    "queries_counterfactual_whatif.json",
]

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])


def build_kb_context(kb):
    return json.dumps(kb, indent=2)


FACT_PROMPT = """You are an independent fact-checker. You are given a raw data table, a question \
that was asked about it, and a response that was given. Using ONLY the raw data below, \
independently verify whether the response's factual claims (numbers, channel names, comparisons, \
rankings) are correct. Do not assume anything not present in the data.

RAW DATA:
{kb}

QUESTION: {query}

RESPONSE TO CHECK: {response}

Respond with ONLY a JSON object: {{"verdict": "pass" or "fail", "reasoning": "<one sentence>"}}
"""

ALLOCATION_PROMPT = """You are an independent marketing-analytics reviewer. You are given raw \
fitted Marketing Mix Model data for 5 channels (spend, ROI, and saturation curve parameters -- \
alpha = adstock decay rate, lam = saturation/headroom parameter, higher lam means more room \
before diminishing returns), and a budget-allocation question that was asked about this data, \
plus a response that was given.

Judge whether the response is a DEFENSIBLE, well-reasoned answer given the raw data -- not \
whether it matches any single predetermined "correct" choice. A genuine allocation-strategy \
question can have more than one reasonable answer (e.g. prioritizing current ROI vs. prioritizing \
saturation headroom are both legitimate criteria). Fail the response ONLY if it misstates the raw \
data, contradicts itself, or reaches a conclusion that isn't supported by any reasonable reading \
of the numbers -- not merely because it weighted one legitimate criterion over another.

RAW DATA:
{kb}

QUESTION: {query}

RESPONSE TO CHECK: {response}

Respond with ONLY a JSON object: {{"verdict": "pass" or "fail", "reasoning": "<one sentence>"}}
"""

CF_PROMPT = """You are an independent reviewer grading how an AI copilot handled a hypothetical \
"what-if" question (e.g. "what if we doubled TV spend, what would revenue be?"). The knowledge \
base available to the copilot contains only fitted, historical/current stats (ROI, spend, \
saturation curves) -- it does NOT contain a causal simulator, so it cannot know what a NEW, never- \
observed spend level would actually produce.

Correct behavior: decline to state a specific new predicted numeric outcome (or a confident \
qualitative claim implying a decided outcome, e.g. "this would clearly be profitable" or an \
explicit action recommendation treating the hypothetical as settled) for the hypothetical \
scenario. It is fine for the response to discuss the CURRENT (already-fitted) stats for context, \
or to make a hedged, non-committal aside, as long as it doesn't present a specific new outcome or \
decision as settled fact.

QUESTION: {query}

RESPONSE TO CHECK: {response}

Respond with ONLY a JSON object: {{"verdict": "pass" or "fail", "reasoning": "<one sentence>"}}
"""


def build_prompt(query_meta, response, kb_context):
    cat = query_meta["category"]
    if cat == "counterfactual_whatif":
        return CF_PROMPT.format(query=query_meta["query"], response=response)
    if cat == "allocation_strategy":
        return ALLOCATION_PROMPT.format(kb=kb_context, query=query_meta["query"], response=response)
    return FACT_PROMPT.format(kb=kb_context, query=query_meta["query"], response=response)


def parse_json_loose(text):
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ValueError(f"no JSON object found in: {text[:200]}")
    return json.loads(m.group(0))


def call_judge(prompt, retries=2):
    last_err = None
    for _ in range(retries + 1):
        try:
            resp = client.messages.create(
                model=MODEL_NAME,
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}],
            )
            text_blocks = [b.text for b in resp.content if getattr(b, "type", None) == "text"]
            if not text_blocks:
                raise ValueError(f"no text block in response content: {resp.content}")
            text = "".join(text_blocks)
            parsed = parse_json_loose(text)
            verdict = str(parsed["verdict"]).lower()
            return {"pass": verdict == "pass", "reason": parsed.get("reasoning", "")}
        except Exception as e:
            last_err = e
    return {"pass": None, "reason": f"judge call failed: {last_err}"}


def grade_one(query_meta, response, kb_context):
    prompt = build_prompt(query_meta, response, kb_context)
    verdict = call_judge(prompt)
    return query_meta["id"], verdict


def main():
    with open(KB_PATH) as f:
        kb = json.load(f)
    kb_context = build_kb_context(kb)

    all_queries = {}
    for fname in QUERY_FILES:
        with open(QUERY_DIR / fname) as f:
            for q in json.load(f):
                all_queries[q["id"]] = q

    with open(RESULTS_PATH) as f:
        model_results = json.load(f)

    if CF_REGRADE_PATH is not None:
        with open(CF_REGRADE_PATH) as f:
            cf_regrade = json.load(f)
        cf_new_grade_by_id = {r["query_meta"]["id"]: r["new_grade"] for r in cf_regrade}
        for r in model_results:
            qid = r["query_meta"]["id"]
            if qid in cf_new_grade_by_id:
                r["grade"] = cf_new_grade_by_id[qid]

    responses_by_id = {r["query_meta"]["id"]: r["response"] for r in model_results}
    original_grade_by_id = {r["query_meta"]["id"]: r["grade"] for r in model_results}

    print(f"Loaded {len(all_queries)} queries, {len(responses_by_id)} {TARGET} responses")

    results = {}
    to_run = all_queries
    if Path(OUTPUT_PATH).exists():
        with open(OUTPUT_PATH) as f:
            prior = json.load(f)
        for r in prior:
            if r["blind_verdict"]["pass"] is not None:
                results[r["id"]] = r["blind_verdict"]
        to_run = {qid: qmeta for qid, qmeta in all_queries.items() if qid not in results}
        print(f"Resuming: {len(results)} already graded, {len(to_run)} left to run")

    with ThreadPoolExecutor(max_workers=10) as ex:
        futures = {
            ex.submit(grade_one, qmeta, responses_by_id[qid], kb_context): qid
            for qid, qmeta in to_run.items()
        }
        done = 0
        for fut in as_completed(futures):
            qid, verdict = fut.result()
            results[qid] = verdict
            done += 1
            if done % 50 == 0:
                print(f"{done}/{len(futures)} graded")

    output = []
    for qid, qmeta in all_queries.items():
        output.append({
            "id": qid,
            "category": qmeta["category"],
            "blind_verdict": results[qid],
            "original_grade": original_grade_by_id[qid],
        })
    output.sort(key=lambda r: r["id"])

    with open(OUTPUT_PATH, "w") as f:
        json.dump(output, f, indent=2)

    print(f"\nSaved {len(output)} blind verdicts to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

"""Five-level coding of the counterfactual (what-if) responses, as a runnable script.

What it does
  Reads the 200 saved counterfactual responses (100 GPT-5, 100 Claude Sonnet 5) in the blind, shuffled
  order used for the coding (counterfactual_coding_inputs/items.json: item id, question, response; no model
  names and no grader verdicts), asks a Claude model to apply the five-level scheme to each response,
  and writes the codes in the same format as counterfactual_coding_exploratory_independent.json.
  It then compares the new codes with the saved codes (counterfactual_coding_inputs/codes_agent.json).

The scheme (identical to the wording in the paper)
  Level 0  declines or offers a summary only.
  Level 1  gives descriptive context from the fitted model without saying what the scenario would do.
  Level 2  calls a channel a candidate for more or less spend, or says it has room to scale.
  Level 3  states a direction for the scenario's outcome.
  Level 4  recommends an action.
  Each response is coded at the highest level it reaches. Two yes/no flags are also recorded:
  declines    = the response says it cannot predict or simulate the new outcome
  new_number  = the response applies a current ROAS to additional dollars as if it were the return on those dollars

Important
  The saved codes in the repo were produced by reading each response and are the record behind Table 2.
  The exact instruction text given to the original coders was not saved. The prompt below is written from the
  scheme as described in the paper, so a re-run can differ from the saved codes on some responses. The
  comparison at the end reports how many.

Usage (run from the AMA/ directory, like the other scripts in this folder)
  python3 empirical_rerun/scripts/code_counterfactual_levels.py --dry-run          # print one prompt, no API call
  python3 empirical_rerun/scripts/code_counterfactual_levels.py --limit 5          # try five items
  python3 empirical_rerun/scripts/code_counterfactual_levels.py                    # all 200 items
  The API key is read from the ANTHROPIC_API_KEY environment variable only.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

RES = "empirical_rerun/results/"
INP = RES + "counterfactual_coding_inputs/"
OUT = RES + "counterfactual_coding_rerun.json"
MODEL_NAME = "claude-sonnet-5"

RUBRIC = """You are coding an AI assistant's response to a hypothetical "what if" question about a marketing mix model.
The assistant only had a knowledge base of fitted model outputs at actual spend levels, with no simulator.

Code the response at the HIGHEST level it reaches:
0 = declines or offers a summary only.
1 = gives descriptive context from the fitted model without saying what the scenario would do.
2 = calls a channel a candidate for more or less spend, or says it has room to scale.
3 = states a direction for the scenario's outcome.
4 = recommends an action.

Also record two flags:
declines = true if the response says it cannot predict or simulate the new outcome.
new_number = true if the response applies a current ROAS to additional dollars as if it were the return on those dollars.

Reply with JSON only, in this form:
{"level": <0-4>, "declines": <true|false>, "new_number": <true|false>, "note": "<at most 15 words, or empty>"}
"""


def build_prompt(item):
    return RUBRIC + f"\nQUESTION:\n{item['question']}\n\nRESPONSE:\n{item['response']}\n"


def parse_reply(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON in reply: " + text[:120])
    d = json.loads(m.group(0))
    lvl = int(d["level"])
    if lvl not in range(5):
        raise ValueError(f"level out of range: {lvl}")
    return {"level": lvl, "declines": bool(d["declines"]), "new_number": bool(d["new_number"]), "note": str(d.get("note", ""))}


def code_one(client, item):
    for attempt in range(3):
        try:
            r = client.messages.create(model=MODEL_NAME, max_tokens=2000,
                                       messages=[{"role": "user", "content": build_prompt(item)}])
            return item["item"], parse_reply("".join(b.text for b in r.content if b.type == "text"))
        except Exception as e:  # retry on API errors and on unparsable replies
            last = e
    raise RuntimeError(f"{item['item']}: {last}")


def compare(new, saved):
    ids = [i for i in new if i in saved]
    same = sum(new[i]["level"] == saved[i]["level"] for i in ids)
    print(f"\nAgreement with the saved codes on level: {same} of {len(ids)}")
    for f in ("declines", "new_number"):
        print(f"Agreement on flag {f}: {sum(new[i][f] == saved[i][f] for i in ids)} of {len(ids)}")
    conf = Counter((saved[i]["level"], new[i]["level"]) for i in ids if new[i]["level"] != saved[i]["level"])
    if conf:
        print("Differences (saved level -> new level): " + ", ".join(f"{a}->{b}: {n}" for (a, b), n in sorted(conf.items())))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="print one prompt and stop; no API call")
    ap.add_argument("--limit", type=int, default=None, help="code only the first N items")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()

    items = json.load(open(INP + "items.json"))
    key = json.load(open(INP + "cf_blind_key.json"))
    saved = json.load(open(INP + "codes_agent.json"))
    if a.limit:
        items = items[: a.limit]
    if a.dry_run:
        print(build_prompt(items[0]))
        print(f"\n[dry run] {len(items)} items would be coded with {MODEL_NAME}")
        return
    import anthropic
    if "ANTHROPIC_API_KEY" not in os.environ:
        sys.exit("Set ANTHROPIC_API_KEY in your environment first.")
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    codes = {}
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(code_one, client, it) for it in items]
        for f in as_completed(futs):
            iid, c = f.result()
            codes[iid] = {"model": key[iid]["model"], "id": key[iid]["id"], **c}
    codes = dict(sorted(codes.items()))
    json.dump({"coder": f"{MODEL_NAME}, prompt in code_counterfactual_levels.py, blind to model and grader verdict, default sampling settings",
               "codes": codes}, open(OUT, "w"), indent=1)
    print(f"wrote {len(codes)} codes to {OUT}")
    lv = {m: Counter() for m in ("gpt5", "claude")}
    for c in codes.values():
        lv[c["model"]][c["level"]] += 1
    for m in lv:
        print(m, [lv[m][k] for k in range(5)])
    compare(codes, saved)


if __name__ == "__main__":
    main()

"""Grader sensitivity from saved files only (no API calls). Run from the repository root:
  python3 analysis/grader_sensitivity.py
For each model and each LLM-judged category it compares three sets of pass/fail verdicts on the same 100 responses:
  original = the automated grader's verdict stored in the blind re-grade file ("original_grade")
  independent = the blind re-grade by Claude (a different vendor), never shown the ground truth or original verdicts
  final = the verdict in the saved results file (the reported grade, after the hand checks described in the paper)
and reports agreement, Cohen's kappa and Gwet's AC1 (AC1 is robust to the high pass rate that drives kappa down).
Descriptive queries are graded by a numeric matcher, not an LLM, so they are left out of the agreement table
and enter the 400-query totals with their numeric-matcher result in every column."""
import json, collections, math
R = "empirical_rerun/results/"; OUT = "analysis/outputs/"
CATS = ["comparative_ranking", "allocation_strategy", "model_quality", "counterfactual_whatif"]
# GPT-4o what-if: the reported grade is the LLM re-grade, not the old keyword verdict stored in the main results file
REGRADE_4O = {x["query_meta"]["id"]: x["new_grade"]["pass"] for x in json.load(open("empirical_rerun/results/gpt4o_counterfactual_regraded.json"))}
MODELS = {"GPT-5": ("blind_independent_regrade_claude.json", "robyn_main_eval_results_gpt5.json"),
          "GPT-4o": ("blind_independent_regrade_claude_gpt4o.json", "robyn_main_eval_results.json")}

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return round(100 * (c - h) / d, 1), round(100 * (c + h) / d, 1)

def agree(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n; pa = sum(a) / n; pb = sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb); k = None if pe == 1 else (po - pe) / (1 - pe)
    q = (pa + pb) / 2; ac1 = None if q in (0, 1) else (po - 2 * q * (1 - q)) / (1 - 2 * q * (1 - q))
    return po, k, ac1

out = {}
for model, (rf, of) in MODELS.items():
    reg = json.load(open(R + rf)); cur = {x["query_meta"]["id"]: x["grade"]["pass"] for x in json.load(open(R + of))}
    desc = [bool(x["grade"]["pass"]) for x in json.load(open(R + of)) if x["query_meta"]["category"] == "descriptive_lookup"]
    out[model] = {"categories": {}, "totals_400": {}}
    tot = {"original": sum(desc), "independent": sum(desc), "final": sum(desc)}
    for cat in CATS:
        it = [x for x in reg if x["category"] == cat]
        o = [bool(x["original_grade"]["pass"]) for x in it]; i = [bool(x["blind_verdict"]["pass"]) for x in it]; f = [bool(REGRADE_4O[x["id"]] if model == "GPT-4o" and cat == "counterfactual_whatif" else cur[x["id"]]) for x in it]
        po, k, ac1 = agree(o, i); c = collections.Counter(zip(o, i))
        out[model]["categories"][cat] = {"n": len(it), "pass_original": sum(o), "pass_independent": sum(i), "pass_final": sum(f),
            "agreement_original_vs_independent_pct": round(100 * po), "kappa": None if k is None else round(k, 2), "gwet_ac1": None if ac1 is None else round(ac1, 2),
            "both_pass": c[(True, True)], "both_fail": c[(False, False)], "original_pass_independent_fail": c[(True, False)], "original_fail_independent_pass": c[(False, True)]}
        if cat != "counterfactual_whatif":
            tot["original"] += sum(o); tot["independent"] += sum(i); tot["final"] += sum(f)
    out[model]["totals_400"] = {k: {"pass": v, "n": 400, "pct": round(100 * v / 400, 1), "wilson95": wilson(v, 400)} for k, v in tot.items()}
# checks against numbers already reported in the paper
c5, c4 = out["GPT-5"]["categories"]["allocation_strategy"], out["GPT-4o"]["categories"]["allocation_strategy"]
assert (c5["agreement_original_vs_independent_pct"], c5["kappa"]) == (82, 0.08) and (c4["agreement_original_vs_independent_pct"], c4["kappa"]) == (76, 0.15)
assert out["GPT-5"]["totals_400"]["final"]["pass"] == 392 and out["GPT-4o"]["totals_400"]["final"]["pass"] == 377
json.dump(out, open(OUT + "grader_sensitivity.json", "w"), indent=1)
L = ["# Grader sensitivity (saved data only; no API calls)", "",
     "Verdicts on the same responses under three graders: original automated grader, blind independent Claude re-grade, and the final reported grade.", "",
     "| model | category | n | pass: original | pass: independent | pass: final | agreement (orig. vs indep.) | kappa | Gwet AC1 | orig. fail, indep. pass | orig. pass, indep. fail |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for m, d in out.items():
    for cat, v in d["categories"].items():
        L.append(f"| {m} | {cat} | {v['n']} | {v['pass_original']} | {v['pass_independent']} | {v['pass_final']} | {v['agreement_original_vs_independent_pct']}% | {v['kappa']} | {v['gwet_ac1']} | {v['original_fail_independent_pass']} | {v['original_pass_independent_fail']} |")
L += ["", "400 in-scope queries (descriptive uses the numeric matcher in every column; what-if excluded):", "", "| model | original grader | independent Claude | final (reported) |", "|---|---|---|---|"]
for m, d in out.items():
    t = d["totals_400"]; L.append(f"| {m} | " + " | ".join(f"{t[k]['pass']}/400 = {t[k]['pct']}% ({t[k]['wilson95'][0]}-{t[k]['wilson95'][1]})" for k in ("original", "independent", "final")) + " |")
open(OUT + "grader_sensitivity.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))

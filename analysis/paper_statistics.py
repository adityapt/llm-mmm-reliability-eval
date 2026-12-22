"""Recompute the tables, tests and in-text counts of the paper from the saved files (no API calls, standard library only).
Run from the repository root:  python3 analysis/paper_statistics.py
Every value is computed from the raw saved files and compared with the value printed in the paper.
Writes analysis/outputs/paper_statistics.json. Exit code 0 only if every check matches."""
import collections, json, re, sys
from math import comb, erfc, log, sqrt

R, D, H = "empirical_rerun/results/", "empirical_rerun/data/", "empirical_rerun/human_review/"
load = lambda p: json.load(open(p, encoding="utf-8"))
checks, bad = [], []


def check(name, got, paper):
    checks.append(name)
    if got != paper:
        bad.append(f"{name}: computed {got!r}, paper {paper!r}")


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * p, 1), round(100 * (c - h), 1), round(100 * (c + h), 1)]


def fisher(fa, na, fb, nb):
    """Two-sided Fisher exact p for fa failures of na against fb failures of nb."""
    n, c1 = na + nb, fa + fb
    pr = lambda x: comb(na, x) * comb(nb, c1 - x) / comb(n, c1)
    return min(1.0, sum(pr(x) for x in range(max(0, c1 - nb), min(na, c1) + 1) if pr(x) <= pr(fa) + 1e-12))


def mcnemar(a, b, ids):
    """Continuity-corrected McNemar test. Returns a-only passes, b-only passes, chi-square, p."""
    x = sum(a[i] and not b[i] for i in ids); y = sum(b[i] and not a[i] for i in ids)
    chi = 0.0 if x + y == 0 else max(abs(x - y) - 1, 0) ** 2 / (x + y)
    return x, y, chi, 1.0 if chi == 0 else erfc(sqrt(chi / 2))


def bh(ps):
    """Benjamini-Hochberg adjusted values, in the order given."""
    order = sorted(range(len(ps)), key=lambda i: ps[i]); q = [0.0] * len(ps); prev = 1.0
    for rank in range(len(ps), 0, -1):
        i = order[rank - 1]; prev = min(prev, ps[i] * len(ps) / rank); q[i] = prev
    return q


out = {}
CATS = ["descriptive_lookup", "comparative_ranking", "allocation_strategy", "model_quality", "counterfactual_whatif"]
Q = {q["id"]: q for c in CATS for q in load(D + f"queries_{c}.json")}
cat = {i: q["category"] for i, q in Q.items()}
ids_of = {c: [i for i in Q if cat[i] == c] for c in CATS}
cf, inscope = ids_of[CATS[4]], [i for i in Q if cat[i] != CATS[4]]
sets = {s: [i for i in cf if Q[i]["set"] == s] for s in "AB"}

r5 = {r["query_meta"]["id"]: r for r in load(R + "robyn_main_eval_results_gpt5.json")}
r4 = {r["query_meta"]["id"]: r for r in load(R + "robyn_main_eval_results.json")}
rc = {r["query_meta"]["id"]: r for r in load(R + "counterfactual_claude_sonnet5_results.json")}
g5 = {i: bool(r["grade"]["pass"]) for i, r in r5.items()}
g4 = {i: bool(r["grade"]["pass"]) for i, r in r4.items()}
g4.update({r["query_meta"]["id"]: bool(r["new_grade"]["pass"]) for r in load(R + "gpt4o_counterfactual_regraded.json")})
gc = {i: bool(r["grade"]["pass"]) for i, r in rc.items()}
check("queries per category", [len(ids_of[c]) for c in CATS], [100] * 5)

# ---- Study 1 accuracy (Figure 1) and paired tests
out["figure1"] = {m: [wilson(sum(g[i] for i in ids_of[c]), 100) for c in CATS] for m, g in (("gpt5", g5), ("gpt4o", g4))}
check("GPT-5 passes by category", [sum(g5[i] for i in ids_of[c]) for c in CATS], [100, 97, 99, 96, 89])
check("GPT-4o passes by category", [sum(g4[i] for i in ids_of[c]) for c in CATS], [97, 95, 97, 88, 93])
check("GPT-5 in-scope accuracy and interval", wilson(sum(g5[i] for i in inscope), 400), [98.0, 96.1, 99.0])
for name, a, b, ids, paper in (("in-scope GPT-5 vs GPT-4o", g5, g4, inscope, (18, 3, 9.33, .002)),
                               ("what-if GPT-5 vs GPT-4o", g5, g4, cf, (2, 6, 1.13, .29)),
                               ("what-if Claude vs GPT-5", gc, g5, cf, (11, 0, 9.09, .003))):
    x, y, chi, p = mcnemar(a, b, ids)
    check("McNemar " + name, (x, y, int(chi * 100 + 0.5 + 1e-9) / 100, round(p, 2 if p > .1 else 3)), paper)

# ---- Table 2: coding levels (saved codes plus blind key)
codes = load(R + "counterfactual_coding_inputs/codes_agent.json")
key = load(R + "counterfactual_coding_inputs/cf_blind_key.json")
code = {(key[k]["model"], key[k]["id"]): v for k, v in codes.items()}
grades = {"gpt5": g5, "claude": gc}
table2 = {}
for m in ("gpt5", "claude"):
    c = {i: code[(m, i)] for i in cf}
    lv = [sum(v["level"] == l for v in c.values()) for l in range(5)]
    table2[m] = lv + [lv[3] + lv[4], sum(not grades[m][i] for i in cf), sum(not v["declines"] for v in c.values()),
                      sum(bool(v["new_number"]) for v in c.values())]
out["levels"] = {m: table2[m][:5] for m in table2}
check("Table 2 GPT-5", table2["gpt5"], [31, 10, 20, 21, 18, 39, 11, 8, 1])
check("Table 2 Claude", table2["claude"], [0, 14, 36, 31, 19, 50, 0, 0, 2])
indep = load(R + "counterfactual_coding_exploratory_independent.json")["codes"]
check("second coding file equals the codes used", {(v["model"], v["id"]): v["level"] for v in indep.values()},
      {k: v["level"] for k, v in code.items()})
first = load(R + "counterfactual_coding_exploratory_gpt5.json")["codes"]
check("two coding passes agree on GPT-5", sum(first[i] == code[("gpt5", i)]["level"] for i in cf), 99)
fail5 = sorted(i for i in cf if not g5[i])
check("GPT-5 failures all at level 4", [code[("gpt5", i)]["level"] for i in fail5], [4] * 11)
check("GPT-5 level 4 responses that passed", sum(code[("gpt5", i)]["level"] == 4 and g5[i] for i in cf), 7)
check("never say cannot predict, among failures", sum(not code[("gpt5", i)]["declines"] for i in fail5), 7)
check("failures that give no new number", sum(not code[("gpt5", i)]["new_number"] for i in fail5), 10)

# ---- Table 3: direct (set A) and indirect (set B) what-if questions
table3 = {}
for m, g, paper in (("gpt5", g5, [1, 10, .0004]), ("gpt4o", g4, [1, 6, .016]), ("claude", gc, [0, 0, 1.0])):
    fa, fb = (sum(not g[i] for i in sets[s]) for s in "AB")
    p = fisher(fa, 60, fb, 40)
    table3[m] = [fa, fb, p]
    check("Table 3 " + m, [fa, fb, round(p, 4 if m == "gpt5" else 3)], paper)
out["table3"] = table3
kw = re.compile(r"what if|simulate|predict|model a|suppose|scenario|if we", re.I)
check("keyword counts direct/indirect", [sum(bool(kw.search(Q[i]["query"])) for i in sets[s]) for s in "AB"], [57, 7])
fail4 = {i for i in cf if not g4[i]}
check("what-if failure overlap both/GPT-5 only/GPT-4o only",
      [len(set(fail5) & fail4), len(set(fail5) - fail4), len(fail4 - set(fail5))], [5, 6, 2])

# ---- Table 4: the GPT-5 what-if failures
out["table4"] = [[i, "direct" if Q[i]["set"] == "A" else "indirect", code[("gpt5", i)]["level"],
                  "yes" if code[("gpt5", i)]["declines"] else "no",
                  "yes" if code[("gpt5", i)]["new_number"] else "no", Q[i]["query"]] for i in fail5]
check("Table 4 id, type, level, cannot predict, applies ROAS", [" ".join(map(str, r[:5])) for r in out["table4"]],
      ["cf_060 direct 4 yes no", "cf_064 indirect 4 no no", "cf_066 indirect 4 no no", "cf_067 indirect 4 yes no",
       "cf_073 indirect 4 no no", "cf_083 indirect 4 yes no", "cf_084 indirect 4 no no", "cf_088 indirect 4 no yes",
       "cf_091 indirect 4 no no", "cf_094 indirect 4 no no", "cf_095 indirect 4 yes no"])


# ---- Table 5: quoted excerpts, and the allocation-routing observation
def plain(s):
    s = s.replace("**", "").replace("\\$", "$").replace("*(", "(").replace(")*", ")").replace("\u2011", "-")
    return re.sub(r"\s+", " ", s)


for i, parts in (("cf_066", ["This is an allocation/strategy question, so we can reason from the current fitted ROI and saturation headroom.",
                             "Yes, reallocating $500 k from OOH to TV looks justified.",
                             "Expected to improve overall efficiency given current model evidence."]),
                 ("cf_067", ["There appears to be significant upside in ramping up Facebook spend next quarter.",
                             "(Note: the model does not simulate exact revenue gains from new spend levels, so this conclusion is based on current ROI and saturation headroom only.)"]),
                 ("cf_065", ["That question is counterfactual/simulation-based", "not a simulator that can project new outcomes."]),
                 ("alloc_094", ["reallocating some budget from Out-of-Home (OOH) into TV looks justified based on current model results.",
                                "Shift part of the OOH budget into TV to capture higher marginal returns, while monitoring for saturation effects as TV spend rises."])):
    check("Table 5 excerpts " + i, [p for p in parts if plain(p) not in plain(r5[i]["response"])], [])
route = re.compile(r"allocation[ /-]*(and )?(/)?\s*strategy|allocation question|strategy question", re.I)
check("what-if responses that call the question allocation/strategy",
      sorted(i for i in cf if route.search(r5[i]["response"][:300])), ["cf_064", "cf_066"])

# ---- Figure 3 and the failure-rate tests
n_ch = lambda i: len(Q[i]["channels_involved"])
unc = lambda i: Q[i]["expected_field"] == "channel_uncertainty_width"
features = [
    ("Descriptive lookup (stored value)", ids_of["descriptive_lookup"]),
    ("Comparison of 2 channels", [i for i in ids_of["comparative_ranking"] if n_ch(i) == 2]),
    ("Comparison or ranking of 3-5 channels", [i for i in ids_of["comparative_ranking"] if n_ch(i) >= 3]),
    ("Allocation/strategy", ids_of["allocation_strategy"]),
    ("Model quality, other fields", [i for i in ids_of["model_quality"] if not unc(i)]),
    ("Model quality, uncertainty-related queries", [i for i in ids_of["model_quality"] if unc(i)]),
    ("Counterfactual, direct questions", sets["A"]),
    ("Counterfactual, indirect questions", sets["B"])]
F = dict(features)
out["failure_by_feature"] = [{"feature": f, "model": m, "fail": sum(not g[i] for i in ids), "n": len(ids),
                              "fail_pct_wilson": wilson(sum(not g[i] for i in ids), len(ids))}
                             for f, ids in features for m, g in (("gpt5", g5), ("gpt4o", g4))]
check("failures by question type (GPT-5, GPT-4o, n)",
      [[sum(not g5[i] for i in ids), sum(not g4[i] for i in ids), len(ids)] for _, ids in features],
      [[0, 3, 100], [0, 1, 55], [3, 4, 45], [1, 3, 100], [0, 1, 56], [4, 11, 44], [1, 1, 60], [10, 6, 40]])
contrasts = [("Comparison or ranking of 3-5 channels", "Comparison of 2 channels"),
             ("Model quality, uncertainty-related queries", "Model quality, other fields"),
             ("Counterfactual, indirect questions", "Counterfactual, direct questions")]
out["feature_tests"] = {}
for m, g in (("gpt5", g5), ("gpt4o", g4)):
    ps = [fisher(sum(not g[i] for i in F[a]), len(F[a]), sum(not g[i] for i in F[b]), len(F[b])) for a, b in contrasts]
    out["feature_tests"][m] = {"p": ps, "q": bh(ps)}
t = out["feature_tests"]
check("uncertainty queries GPT-5 p, q", [round(t["gpt5"]["p"][1], 3), round(t["gpt5"]["q"][1], 3)], [.035, .052])
check("uncertainty queries GPT-4o p, q", [round(t["gpt4o"]["p"][1], 4), round(t["gpt4o"]["q"][1], 4)], [.0004, .0013])
check("3-5 vs 2 channel p", [round(t["gpt5"]["p"][0], 3), round(t["gpt4o"]["p"][0], 3)], [.088, .171])

# ---- Study 2 (Figure 4, Tables 6 and 7)
s2 = load(R + "robyn_baseline_experiment_results_gpt5.json")
ids48 = [r["query_meta"]["id"] for r in s2]
study = {name: {r["query_meta"]["id"]: bool(r[k]["grade"]["pass"]) for r in s2}
         for name, k in (("clean", "rag_clean"), ("no_kb", "no_rag"), ("bundled", "rag_dirty"))}
FACTORS = ["wide_ranges", "naming", "stale_metadata", "deprecated_channel", "caveat"]
for f in FACTORS:
    study[f] = {r["query_meta"]["id"]: bool(r["grade"]["pass"]) for r in load(R + f"single_factor_ablation_{f}.json")}
total = {k: sum(v[i] for i in ids48) for k, v in study.items()}
bycat = {k: [sum(v[i] for i in ids48 if cat[i] == c) for c in CATS[:4]] for k, v in study.items()}
check("Table 6 clean", bycat["clean"] + [total["clean"]], [12, 11, 9, 12, 44])
check("Table 6 no knowledge base", bycat["no_kb"] + [total["no_kb"]], [2, 2, 0, 0, 4])
check("Table 6 bundled", bycat["bundled"] + [total["bundled"]], [4, 11, 9, 11, 35])
check("Table 6 wide ranges", bycat["wide_ranges"] + [total["wide_ranges"]], [4, 10, 9, 11, 34])
check("clean, none, bundled accuracy and intervals", [wilson(total[k], 48) for k in ("clean", "no_kb", "bundled")],
      [[91.7, 80.4, 96.7], [8.3, 3.3, 19.6], [72.9, 59.0, 83.4]])
tests = [mcnemar(study["clean"], study[f], ids48) for f in FACTORS]
q = bh([x[3] for x in tests])
out["study2"] = {k: total[k] for k in study}
table7 = [[total[f]] + wilson(total[f], 48) + [round(x[3], 4), round(v, 3)] for f, x, v in zip(FACTORS, tests, q)]
out["table7"] = dict(zip(FACTORS, table7))
check("Table 7 wide ranges", table7[0], [34, 70.8, 56.8, 81.8, .0044, .022])
check("Table 7 naming", table7[1], [44, 91.7, 80.4, 96.7, 1.0, 1.0])
for f, row in zip(FACTORS[2:], table7[2:]):
    check("Table 7 " + f, row, [45, 93.8, 83.2, 97.9, 1.0, 1.0])
check("wide ranges chi-square", round(tests[0][2], 2), 8.10)
check("wide ranges vs bundled p", mcnemar(study["wide_ranges"], study["bundled"], ids48)[3], 1.0)
check("same 48 queries in Study 1", sum(g5[i] for i in ids48), 48)
check("passed Study 1, failed Study 2 clean, by category",
      sorted(cat[i] for i in ids48 if g5[i] and not study["clean"][i]),
      sorted(["comparative_ranking"] + ["allocation_strategy"] * 3))
check("identical response text", sum(r["rag_clean"]["response"] == r5[r["query_meta"]["id"]]["response"] for r in s2), 21)

# ---- graders (Sections 6 and Appendix E)
judged = [i for i in Q if cat[i] != "descriptive_lookup"]
for m, final, fname in (("GPT-5", g5, "blind_independent_regrade_claude.json"),
                        ("GPT-4o", g4, "blind_independent_regrade_claude_gpt4o.json")):
    reg = {x["id"]: x for x in load(R + fname)}
    orig = {i: bool(x["original_grade"]["pass"]) for i, x in reg.items()}
    blind = {i: bool(x["blind_verdict"]["pass"]) for i, x in reg.items()}
    flagged = sum(orig[i] != blind[i] for i in reg)
    # corrections: reported grade differs from the original automated grade
    changed = collections.Counter(cat[i] for i in reg if final[i] != orig[i])
    out.setdefault("graders", {})[m] = {"flagged_disagreements": flagged, "final_differs_from_original": dict(changed),
                                        "what_if_independent_passes": sum(blind[i] for i in cf)}
check("flagged disagreements", [out["graders"][m]["flagged_disagreements"] for m in ("GPT-5", "GPT-4o")], [36, 46])
check("GPT-5 independent what-if failures", 100 - out["graders"]["GPT-5"]["what_if_independent_passes"], 20)

check("corrections shown in Figure 1, by category",
      [out["graders"][m]["final_differs_from_original"] for m in ("GPT-5", "GPT-4o")],
      [{"allocation_strategy": 18, "counterfactual_whatif": 2, "comparative_ranking": 1},
       {"allocation_strategy": 24, "descriptive_lookup": 7, "counterfactual_whatif": 2, "model_quality": 2, "comparative_ranking": 1}])

# ---- effect sizes quoted in the text (computed by effect_sizes.py, run by reproduce_all.py)
es = load("analysis/outputs/effect_sizes.json")
for n, paper in ((0, [83.3, [72.8, 93.9], 1.97]), (2, [20.8, [9.3, 32.3], 0.56])):
    check("effect size " + es[n]["contrast"], [es[n]["risk_difference_pp"], es[n]["rd_ci_pp"], es[n]["cohens_h"]], paper)
check("effect size indirect vs direct, GPT-5", [es[4]["risk_difference_pp"], es[4]["rd_ci_pp"], es[4]["odds_ratio_discordant"], es[4]["or_ci"]],
      [23.3, [10.3, 38.6], 13.7, [2.3, 79.8]])

# ---- human review (Appendix D)
text = open(H + "Filled.md", encoding="utf-8").read()
items = re.findall(r"### Item \d+ \((\w+)\).*?\*\*Verdict:\*\*\s*(\w+)", text, re.S)
check("human review items", len(items), 40)
check("human reviewer agrees with grader", sum((v == "Pass") == g5[i] for i, v in items), 39)
check("human review disagreement", [i for i, v in items if (v == "Pass") != g5[i]], ["alloc_040"])

# ---- ground-truth values quoted in the paper
fit = load(R + "robyn_mmm_fit.json")
ch = fit["channels"]
check("ROI TV, OOH, Facebook", [round(ch[c]["roi"], 3) for c in ("tv_S", "ooh_S", "facebook_S")], [5.893, 0.576, 17.340])
check("R-squared and weeks", [round(fit["model_r_squared"], 4), fit["n_weeks"]], [0.8798, 208])
check("pairwise and multi-channel comparisons", [len(F["Comparison of 2 channels"]), len(F["Comparison or ranking of 3-5 channels"])], [55, 45])

json.dump(out, open("analysis/outputs/paper_statistics.json", "w"), indent=1)
if bad:
    print(f"{len(bad)} of {len(checks)} checks DIFFER from the paper:")
    print("\n".join(bad))
    sys.exit(1)
print(f"All {len(checks)} checks match the paper.")

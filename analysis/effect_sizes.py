"""Effect sizes for the main contrasts, from saved files only (no API calls). Run from the repo root:
  python3 analysis/effect_sizes.py
Paired contrasts (same queries): risk difference with a Wald interval for paired proportions, odds ratio of the discordant pairs
with 0.5 added to each discordant count (Haldane-Anscombe), and Cohen's h on the two marginal proportions.
Independent groups: risk difference with a Newcombe-Wilson interval, odds ratio with 0.5 added to each cell and a Woolf interval, Cohen's h."""
import json, math
R = "empirical_rerun/results/"; OUT = "analysis/outputs/"
load = lambda p: json.load(open(p, encoding="utf-8"))
z = 1.96
def wil(k, n):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return c - h, c + h
def cohen_h(p1, p2): return 2 * math.asin(math.sqrt(p1)) - 2 * math.asin(math.sqrt(p2))
def paired(k1, k2, a, b, n, label):
    """k1, k2 = passes in conditions 1 and 2; a = pass only in 1; b = pass only in 2."""
    assert k1 - k2 == a - b
    rd = (a - b) / n; se = math.sqrt(max((a + b) - (a - b) ** 2 / n, 0)) / n
    orr = (a + .5) / (b + .5); se_l = math.sqrt(1 / (a + .5) + 1 / (b + .5))
    return {"contrast": label, "design": "paired", "n": n, "rate_1_pct": round(100 * k1 / n, 1), "rate_2_pct": round(100 * k2 / n, 1),
            "risk_difference_pp": round(100 * rd, 1), "rd_ci_pp": [round(100 * (rd - z * se), 1), round(100 * (rd + z * se), 1)],
            "odds_ratio_discordant": round(orr, 1), "or_ci": [round(math.exp(math.log(orr) - z * se_l), 1), round(math.exp(math.log(orr) + z * se_l), 1)],
            "cohens_h": round(cohen_h(k1 / n, k2 / n), 2), "discordant": [a, b]}
def indep(k1, n1, k2, n2, label):
    p1, p2 = k1 / n1, k2 / n2; l1, u1 = wil(k1, n1); l2, u2 = wil(k2, n2); d = p1 - p2
    lo = d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2); hi = d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    a, b, c, dd = k1 + .5, n1 - k1 + .5, k2 + .5, n2 - k2 + .5; orr = a * dd / (b * c); se = math.sqrt(1 / a + 1 / b + 1 / c + 1 / dd)
    return {"contrast": label, "design": "independent groups", "n": [n1, n2], "rate_1_pct": round(100 * p1, 1), "rate_2_pct": round(100 * p2, 1),
            "risk_difference_pp": round(100 * d, 1), "rd_ci_pp": [round(100 * lo, 1), round(100 * hi, 1)],
            "odds_ratio_discordant": round(orr, 1), "or_ci": [round(math.exp(math.log(orr) - z * se), 1), round(math.exp(math.log(orr) + z * se), 1)],
            "cohens_h": round(cohen_h(p1, p2), 2)}
# ---- Study 2 (n = 48 queries, GPT-5)
s2 = {r["query_meta"]["id"]: r for r in load(R + "robyn_baseline_experiment_results_gpt5.json")}
wide = {r["query_meta"]["id"]: r["grade"]["pass"] for r in load(R + "single_factor_ablation_wide_ranges.json")}
assert len(s2) == 48 and set(wide) == set(s2)
clean = {i: bool(r["rag_clean"]["grade"]["pass"]) for i, r in s2.items()}; nokb = {i: bool(r["no_rag"]["grade"]["pass"]) for i, r in s2.items()}
dirty = {i: bool(r["rag_dirty"]["grade"]["pass"]) for i, r in s2.items()}; wide = {i: bool(v) for i, v in wide.items()}
def pc(x, y):
    k1, k2 = sum(x.values()), sum(y.values()); a = sum(1 for i in x if x[i] and not y[i]); b = sum(1 for i in x if y[i] and not x[i]); return k1, k2, a, b
assert (sum(clean.values()), sum(nokb.values()), sum(dirty.values()), sum(wide.values())) == (44, 4, 35, 34)
rows = [paired(*pc(clean, nokb)[:2], *pc(clean, nokb)[2:], 48, "Study 2: clean knowledge base vs no knowledge base (GPT-5, accuracy)"),
        paired(*pc(clean, dirty)[:2], *pc(clean, dirty)[2:], 48, "Study 2: clean vs all five problems bundled (GPT-5, accuracy)"),
        paired(*pc(clean, wide)[:2], *pc(clean, wide)[2:], 48, "Study 2: clean vs imprecise numeric ranges alone (GPT-5, accuracy)")]
assert rows[2]["discordant"] == [10, 0]
# ---- model comparison (400 in-scope queries, paired) from saved McNemar counts
m = load(R + "FINAL_VERIFIED_NUMBERS.json")["mcnemar_gpt5_vs_gpt4o"]["excl_counterfactual"]
assert (m["gpt5_only_pass"], m["gpt4o_only_pass"]) == (18, 3)
rows.append(paired(392, 377, 18, 3, 400, "GPT-5 vs GPT-4o, 400 in-scope queries (accuracy)"))
# ---- what-if direct (60) vs indirect (40): failure rates (indirect minus direct)
D = "empirical_rerun/data/"
sets = {}
for q in load(D + "queries_counterfactual_whatif.json"): sets.setdefault(q["set"], []).append(q["id"])   # A = direct (60), B = indirect (40)
fails = {"gpt5": {r["query_meta"]["id"] for r in load(R + "robyn_main_eval_results_gpt5.json") if r["query_meta"]["category"] == "counterfactual_whatif" and not r["grade"]["pass"]},
         "gpt4o": {r["query_meta"]["id"] for r in load(R + "gpt4o_counterfactual_regraded.json") if not r["new_grade"]["pass"]}}
cf = {m: {"fail_A": len(f & set(sets["A"])), "n_A": len(sets["A"]), "fail_B": len(f & set(sets["B"])), "n_B": len(sets["B"])} for m, f in fails.items()}
assert (cf["gpt5"]["fail_A"], cf["gpt5"]["fail_B"], cf["gpt4o"]["fail_A"], cf["gpt4o"]["fail_B"]) == (1, 10, 1, 6) and (cf["gpt5"]["n_A"], cf["gpt5"]["n_B"]) == (60, 40)
for mdl, name in (("gpt5", "GPT-5"), ("gpt4o", "GPT-4o")):
    c = cf[mdl]; rows.append(indep(c["fail_B"], c["n_B"], c["fail_A"], c["n_A"], f"What-if failure rate, indirect vs direct questions ({name})"))
json.dump(rows, open(OUT + "effect_sizes.json", "w"), indent=1)
L = ["# Effect sizes (saved data only)", "", "| contrast | rate 1 | rate 2 | difference (pp) [95% CI] | odds ratio [95% CI] | Cohen's h |", "|---|---|---|---|---|---|"]
for r in rows: L.append(f"| {r['contrast']} | {r['rate_1_pct']}% | {r['rate_2_pct']}% | {r['risk_difference_pp']} [{r['rd_ci_pp'][0]}, {r['rd_ci_pp'][1]}] | {r['odds_ratio_discordant']} [{r['or_ci'][0]}, {r['or_ci'][1]}] | {r['cohens_h']} |")
open(OUT + "effect_sizes.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))

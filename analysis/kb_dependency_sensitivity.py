"""Sensitivity check: accuracy with and without queries that depend on the knowledge base's alpha/lambda wording.
No API calls. Run from the repository root: python3 analysis/kb_dependency_sensitivity.py
Grade sources are the same files the paper uses (GPT-5 main results; GPT-4o main results with its re-graded counterfactuals).
STRICT set = queries whose expected field is a parameter the KB describes in simplified or reversed terms:
  alpha_mean, lam_mean, saturation_qualitative, headroom_comparison.
BROAD set = STRICT plus every allocation query (the allocation rule uses saturation headroom as a tie-breaker).
"""
import json, math
R = "empirical_rerun/results/"
OUT = "analysis/outputs/"
load = lambda p: json.load(open(p))

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(100 * p, 1), round(100 * (c - h), 1), round(100 * (c + h), 1)

models = {"gpt5": load(R + "robyn_main_eval_results_gpt5.json"), "gpt4o": load(R + "robyn_main_eval_results.json")}
STRICT_FIELDS = {"alpha_mean", "lam_mean", "saturation_qualitative", "headroom_comparison"}
def in_strict(r): return r["query_meta"].get("expected_field") in STRICT_FIELDS
def in_broad(r): return in_strict(r) or r["query_meta"]["category"] == "allocation_strategy"

out = {}
for m, res in models.items():
    inscope = [r for r in res if r["query_meta"]["category"] != "counterfactual_whatif"]
    sets = {"all in-scope (n=400)": inscope,
            "STRICT set only": [r for r in inscope if in_strict(r)],
            "excluding STRICT set": [r for r in inscope if not in_strict(r)],
            "BROAD set only": [r for r in inscope if in_broad(r)],
            "excluding BROAD set": [r for r in inscope if not in_broad(r)]}
    out[m] = {}
    for name, rs in sets.items():
        k = sum(r["grade"]["pass"] for r in rs); n = len(rs)
        out[m][name] = {"pass": k, "n": n, "accuracy_pct_ci": wilson(k, n)}
    out[m]["failures_in_strict_set"] = [r["query_meta"]["id"] for r in inscope if in_strict(r) and not r["grade"]["pass"]]
json.dump(out, open(OUT + "kb_dependency_sensitivity.json", "w"), indent=1)
lines = ["# KB-dependency sensitivity (no API calls)", "",
         "| Subset | GPT-5 pass/n (acc %, 95% CI) | GPT-4o pass/n (acc %, 95% CI) |", "|---|---|---|"]
for name in out["gpt5"]:
    if name.startswith("failures"): continue
    a, b = out["gpt5"][name], out["gpt4o"][name]
    lines.append(f"| {name} | {a['pass']}/{a['n']} ({a['accuracy_pct_ci'][0]}, {a['accuracy_pct_ci'][1]}-{a['accuracy_pct_ci'][2]}) | {b['pass']}/{b['n']} ({b['accuracy_pct_ci'][0]}, {b['accuracy_pct_ci'][1]}-{b['accuracy_pct_ci'][2]}) |")
lines += ["", f"GPT-5 failures inside the STRICT set: {out['gpt5']['failures_in_strict_set']}", f"GPT-4o failures inside the STRICT set: {out['gpt4o']['failures_in_strict_set']}"]
open(OUT + "kb_dependency_sensitivity.md", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))

"""Re-run every free (no-API) analysis for the paper and assert the headline numbers.
Run from the repository root:  python3 analysis/reproduce_all.py
Exit code 0 only if all assertions hold. Also records input-file hashes in outputs/reproduce_all_manifest.json."""
import hashlib, json, subprocess, sys, platform
from pathlib import Path
S = "analysis/"; O = Path("analysis/outputs")
for sc in ("kb_dependency_sensitivity.py", "grader_sensitivity.py", "effect_sizes.py"):
    subprocess.run([sys.executable, S + sc], check=True, capture_output=True)
d = json.load(open(O / "kb_dependency_sensitivity.json"))
expect = {("gpt5", "all in-scope (n=400)"): (392, 400), ("gpt5", "excluding STRICT set"): (318, 325), ("gpt5", "STRICT set only"): (74, 75),
          ("gpt4o", "all in-scope (n=400)"): (377, 400)}
for (m, k), (p, n) in expect.items():
    assert (d[m][k]["pass"], d[m][k]["n"]) == (p, n), (m, k, d[m][k])
gs = json.load(open(O / "grader_sensitivity.json"))
assert gs["GPT-5"]["totals_400"]["original"]["pass"] == 375 and gs["GPT-5"]["totals_400"]["independent"]["pass"] == 392 and gs["GPT-4o"]["totals_400"]["original"]["pass"] == 350
es = json.load(open(O / "effect_sizes.json"))
assert es[2]["risk_difference_pp"] == 20.8 and es[0]["risk_difference_pp"] == 83.3 and es[4]["risk_difference_pp"] == 23.3
res = json.load(open("empirical_rerun/results/robyn_main_eval_results_gpt5.json"))
cf = [r for r in res if r["query_meta"]["category"] == "counterfactual_whatif"]
assert len(cf) == 100 and sum(r["grade"]["pass"] for r in cf) == 89
files = ["empirical_rerun/results/robyn_main_eval_results_gpt5.json", "empirical_rerun/results/robyn_main_eval_results.json",
         "empirical_rerun/results/robyn_knowledge_base.json"]
subprocess.run([sys.executable, S + "paper_statistics.py"], check=True)
json.dump({"python": platform.python_version(), "input_sha256": {f: hashlib.sha256(open(f, "rb").read()).hexdigest() for f in files}},
          open(O / "reproduce_all_manifest.json", "w"), indent=1)
print("ALL CHECKS PASSED: 392/400 (98.0%), 318/325 (97.8%) excluding KB-parameter queries, GPT-5 what-if 89/100, GPT-4o 377/400; grader sensitivity 375/392/392 (GPT-5 original/independent/final); effect sizes 83.3, 20.8 and 23.3 pp")

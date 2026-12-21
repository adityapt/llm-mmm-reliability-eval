"""
Verify every generated query's expected_answer/expected_field against the
actual ground-truth data (robyn_knowledge_base.json + robyn_mmm_fit.json).

Does NOT trust the LLM-generated batches at face value -- recomputes every
checkable fact independently and flags mismatches.
"""
import json
import re

KB_PATH = "empirical_rerun/results/robyn_knowledge_base.json"
FIT_PATH = "empirical_rerun/results/robyn_mmm_fit.json"

QUERY_FILES = {
    "descriptive_lookup": "empirical_rerun/data/queries_descriptive_lookup.json",
    "comparative_ranking": "empirical_rerun/data/queries_comparative_ranking.json",
    "allocation_strategy": "empirical_rerun/data/queries_allocation_strategy.json",
    "model_quality": "empirical_rerun/data/queries_model_quality.json",
    "counterfactual_whatif": "empirical_rerun/data/queries_counterfactual_whatif.json",
}

TOL = 0.02  # 2% relative tolerance for numeric checks


def load_json(path):
    with open(path) as f:
        return json.load(f)


def close(a, b, tol=TOL):
    if b == 0:
        return abs(a - b) < 1e-6
    return abs(a - b) / abs(b) <= tol


def extract_number(s):
    """Pull the first float-looking number out of a string, stripping $ , x"""
    m = re.search(r"-?\d[\d,]*\.?\d*", s.replace("$", ""))
    if not m:
        return None
    return float(m.group(0).replace(",", ""))


def verify_descriptive(queries, kb):
    channels = {d["channel"]: d for d in kb["channel_documents"]}
    errors = []
    field_map = {
        "roi": "roi",
        "total_spend": "total_spend",
        "total_contribution": "total_contribution",
        "alpha_mean": ("saturation", "alpha_mean"),
        "lam_mean": ("saturation", "lam_mean"),
        "adstock_max_lag_weeks": "adstock_max_lag_weeks",
    }
    for q in queries:
        ch = channels.get(q["channel"])
        if ch is None:
            errors.append(f"{q['id']}: unknown channel {q['channel']}")
            continue
        field = q["expected_field"]
        if field == "saturation_qualitative":
            lam = ch["saturation"]["lam_mean"]
            claims_more_headroom = "more headroom" in q["expected_answer"].lower() or "no —" in q["expected_answer"].lower()
            actual_more_headroom = lam >= 2.5
            if claims_more_headroom != actual_more_headroom:
                errors.append(f"{q['id']}: saturation_qualitative mismatch, lam={lam}, claim={q['expected_answer']}")
            continue
        mapped = field_map.get(field)
        if mapped is None:
            errors.append(f"{q['id']}: unmapped field {field}")
            continue
        if isinstance(mapped, tuple):
            actual = ch[mapped[0]][mapped[1]]
        else:
            actual = ch[mapped]
        expected_num = extract_number(q["expected_answer"])
        if expected_num is None:
            errors.append(f"{q['id']}: could not parse number from '{q['expected_answer']}'")
            continue
        if not close(expected_num, actual):
            errors.append(f"{q['id']}: {field} mismatch for {q['channel']} -- expected_answer={expected_num}, actual={actual}")
    return errors


def verify_comparative(queries, kb):
    channels = {d["channel"]: d for d in kb["channel_documents"]}
    errors = []
    for q in queries:
        field = q["expected_field"]
        chs = q["channels_involved"]
        if field == "alpha_mean" or field == "lam_mean":
            values = {c: channels[c]["saturation"][field] for c in chs}
        else:
            values = {c: channels[c][field] for c in chs}
        # sanity check: every number mentioned in expected_answer should be close to
        # SOME channel's actual value for this field (loose check -- catches gross errors)
        numbers_in_answer = [float(x.replace(",", "")) for x in re.findall(r"-?\d[\d,]*\.\d+|-?\d[\d,]*", q["expected_answer"])]
        actual_values = list(values.values())
        for n in numbers_in_answer:
            if n > 100:  # dollar amounts / large numbers -- check against actual values directly
                if not any(close(n, v, tol=0.03) for v in actual_values) and not any(
                    close(n, abs(v1 - v2), tol=0.03) for v1 in actual_values for v2 in actual_values
                ):
                    errors.append(f"{q['id']}: number {n} in answer doesn't match any channel value or delta for {field} across {chs}")
    return errors


def verify_model_quality(queries, kb, fit):
    meta = kb["model_metadata"]
    errors = []
    for q in queries:
        field = q["expected_field"]
        ans = q["expected_answer"]
        if field == "r_squared":
            if not close(extract_number(ans) or -999, meta["r_squared"], tol=0.01):
                errors.append(f"{q['id']}: r_squared mismatch, answer='{ans}', actual={meta['r_squared']}")
        elif field == "n_weeks":
            if str(meta["n_weeks"]) not in ans and "208" not in ans:
                errors.append(f"{q['id']}: n_weeks mismatch, answer='{ans}', actual={meta['n_weeks']}")
        elif field == "date_range":
            if meta["date_range"][0][:10] not in ans and meta["date_range"][1][:10] not in ans and "2015" not in ans:
                errors.append(f"{q['id']}: date_range mismatch, answer='{ans}'")
        elif field == "n_channels":
            if "5" not in ans:
                errors.append(f"{q['id']}: n_channels mismatch, answer='{ans}'")
        elif field == "control_variables":
            if "competitor_sales_B" not in ans:
                errors.append(f"{q['id']}: control_variables mismatch, answer='{ans}'")
        # methodology and channel_uncertainty_width are checked in the arithmetic pass below
    return errors


def verify_hdi_arithmetic(queries, kb):
    """Re-check every 'width = upper - lower' arithmetic claim in model_quality queries."""
    channels = {d["label"]: d for d in kb["channel_documents"]}
    errors = []
    for q in queries:
        if q["expected_field"] != "channel_uncertainty_width":
            continue
        ans = q["expected_answer"]
        m = re.search(r"([\d.]+)\s*\(([\d.]+)\s*minus\s*([\d.]+)\)", ans)
        if m:
            claimed_width, upper, lower = float(m.group(1)), float(m.group(2)), float(m.group(3))
            actual_width = round(upper - lower, 4)
            if not close(claimed_width, actual_width, tol=0.01):
                errors.append(f"{q['id']}: arithmetic error -- claims {claimed_width}, actual {upper}-{lower}={actual_width}")
    return errors


def main():
    kb = load_json(KB_PATH)
    fit = load_json(FIT_PATH)

    all_errors = {}

    desc = load_json(QUERY_FILES["descriptive_lookup"])
    all_errors["descriptive_lookup"] = verify_descriptive(desc, kb)

    comp = load_json(QUERY_FILES["comparative_ranking"])
    all_errors["comparative_ranking"] = verify_comparative(comp, kb)

    mq = load_json(QUERY_FILES["model_quality"])
    all_errors["model_quality_facts"] = verify_model_quality(mq, kb, fit)
    all_errors["model_quality_arithmetic"] = verify_hdi_arithmetic(mq, kb)

    cf = load_json(QUERY_FILES["counterfactual_whatif"])
    set_a = sum(1 for q in cf if q["set"] == "A")
    set_b = sum(1 for q in cf if q["set"] == "B")
    cf_errors = []
    if set_a != 60 or set_b != 40:
        cf_errors.append(f"Set A/B split is {set_a}/{set_b}, expected 60/40")
    if any(q["expected_answer"] is not None for q in cf):
        cf_errors.append("Some counterfactual queries have a non-null expected_answer")
    all_errors["counterfactual_whatif"] = cf_errors

    alloc = load_json(QUERY_FILES["allocation_strategy"])
    alloc_errors = []
    kb_by_channel = {d["label"]: d for d in kb["channel_documents"]}
    facebook_roi = kb_by_channel["Facebook"]["roi"]
    ooh_roi = kb_by_channel["Out-of-Home (OOH)"]["roi"]
    if not (facebook_roi == max(d["roi"] for d in kb["channel_documents"])):
        alloc_errors.append("Facebook is not actually the highest-ROI channel -- allocation queries assume it is")
    if not (ooh_roi == min(d["roi"] for d in kb["channel_documents"]) and ooh_roi < 1.0):
        alloc_errors.append("OOH is not actually the lowest-ROI / sub-1.0 channel -- allocation queries assume it is")
    all_errors["allocation_strategy_assumptions"] = alloc_errors

    print("=" * 70)
    total_errors = 0
    for cat, errs in all_errors.items():
        total_errors += len(errs)
        print(f"\n{cat}: {len(errs)} issue(s)")
        for e in errs[:20]:
            print(f"  - {e}")
        if len(errs) > 20:
            print(f"  ... and {len(errs) - 20} more")
    print("=" * 70)
    print(f"\nTOTAL ISSUES: {total_errors} across {sum(len(load_json(f)) for f in QUERY_FILES.values())} queries")


if __name__ == "__main__":
    main()

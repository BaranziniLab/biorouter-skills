#!/usr/bin/env python3
"""Record the answers to a causal design gate as pass, caveat or fail. Standard library only.

    python3 gate_record.py designs
    python3 gate_record.py items DESIGN [DESIGN ...]
    python3 gate_record.py init gate.json --design iv [--design observational]
    python3 gate_record.py record gate.json ITEM_ID pass|caveat|fail --note "evidence in one line"
    python3 gate_record.py summary gate.json [--json]

The item list is a pinned allowlist inside this file. A record may name only the designs and items
listed here, so the file the person keeps cannot make the script do anything except store and read
three words and a short note. The script opens no network connection, starts no program, reads and
writes only the one file named on the command line, and never changes itself or any other file.

Reading the result (the same words appear in SKILL.md):
  fail            at least one item failed. Phase 3 items are then not evaluated.
  incomplete      nothing failed but an item is still unanswered. No causal language yet.
  caveated pass   every item answered, at least one caveat. State each caveat beside the claim.
  pass            every item answered pass.
A pass means the item was checked and not refuted. It never proves an untestable assumption.
"""

import argparse
import json
import os
import sys
import tempfile

SCHEMA = 1
STATUSES = ("pass", "caveat", "fail")
MAX_NOTE = 300
MAX_FILE_BYTES = 200_000

# (id, phase, text). Phase 1: the claim is well posed. Phase 2: the core assumption of the design.
# Phase 3: diagnostics and robustness, run only when phases 1 and 2 have no fail.
UNIVERSAL = [
    ("estimand", 1, "The causal quantity is written in one sentence (ATE, ATT, LATE, hazard ratio, risk difference, direct or mediated effect), for a stated population and period."),
    ("variation", 1, "The source of variation in treatment or exposure is named, and it is not the outcome."),
    ("timing", 1, "Exposure comes before the outcome and covariates are measured before exposure, or the estimand is a controlled direct effect."),
    ("comparison", 1, "The comparison group is named, with overlap (positivity) between groups examined."),
    ("inference_unit", 1, "The unit of independent variation and the level of clustering are stated."),
    ("assumptions_named", 1, "Every identifying assumption is written down, marked testable or untestable, and the person has confirmed the untestable ones."),
]

DESIGN_ITEMS = {
    "rct": [
        ("rct_randomisation", 2, "Randomisation was done and concealed as described, and the allocation record matches the analysed arms."),
        ("rct_itt", 2, "The primary analysis follows assignment (intention to treat); any per-protocol or complier analysis is labelled as such."),
        ("rct_attrition", 3, "Missing outcomes are counted by arm, and their reasons and effect on the estimate are examined."),
        ("rct_prespecified", 3, "Outcome, covariates and analysis were fixed before outcomes were seen, and departures are listed."),
    ],
    "observational": [
        ("obs_confounders", 2, "A causal graph or written rationale names the confounders and why each is adjusted for, drawn before looking at estimates."),
        ("obs_no_bad_controls", 2, "No adjusted variable is a mediator, a collider or a descendant of exposure, unless a direct effect is the estimand."),
        ("obs_overlap", 3, "Overlap in the propensity or covariate distribution is shown, and the estimand matches the population with support."),
        ("obs_unmeasured", 3, "Sensitivity to unmeasured confounding is quantified (see robustness-and-sensitivity-analysis) and stated beside the estimate."),
    ],
    "iv": [
        ("iv_exclusion", 2, "The exclusion restriction is argued from how the instrument works, with at least two violating stories considered."),
        ("iv_independence", 2, "The instrument is as good as randomly assigned given the controls, and balance on pre-instrument covariates was examined."),
        ("iv_relevance", 3, "First-stage strength is reported as an effective F for the error structure used, and inference stays valid when the instrument is weak (Anderson-Rubin set, or the tF adjustment). F above 10 is never used as the rule."),
        ("iv_monotonicity", 3, "For a LATE reading, monotonicity is argued and the complier population is described."),
    ],
    "did": [
        ("did_parallel", 2, "Parallel trends in the untreated outcome is argued from the setting and the scale of the outcome. A non-significant pre-trend test is not offered as the argument."),
        ("did_anticipation", 2, "No anticipation: nothing moved before the treatment date, or the pre-period is cut where anticipation starts."),
        ("did_composition", 3, "Units in each group are stable over time, or repeated cross-sections are stated and handled."),
        ("did_pretrend_power", 3, "Event-study leads are shown with intervals and their power to detect a violation of relevant size is stated, or a bounded-violation sensitivity analysis is reported."),
    ],
    "staggered_did": [
        ("sdid_estimator", 2, "The primary estimator does not use already-treated units as controls (group-time, interaction-weighted, imputation or stacked estimators), or two-way fixed effects is shown to be safe here."),
        ("sdid_control_group", 2, "Never-treated versus not-yet-treated controls is chosen and defended."),
        ("sdid_aggregation", 3, "The aggregation weights (by group, calendar time or event time) are stated, and the weights of plain two-way fixed effects are shown for comparison."),
        ("sdid_dynamics", 3, "Event-study estimates by relative time use a heterogeneity-robust method, with leads and intervals."),
    ],
    "rdd": [
        ("rdd_no_sorting", 2, "Units cannot precisely control the running variable around the cutoff, and a density test plus the story agree."),
        ("rdd_local", 2, "The estimate is local linear or low order near the cutoff, not a high-order global polynomial."),
        ("rdd_balance", 3, "Pre-determined covariates are smooth through the cutoff."),
        ("rdd_bandwidth", 3, "Results are shown across bandwidths, with placebo cutoffs and a donut check."),
    ],
    "scm": [
        ("scm_donor_pool", 2, "The donor pool is justified and excludes units hit by the same shock or by spillover."),
        ("scm_prefit", 2, "Pre-treatment fit is close relative to the size of the effect, over a pre-period long enough to matter."),
        ("scm_placebo", 3, "Inference uses placebo-in-space, with placebo-in-time and leave-one-donor-out checks."),
        ("scm_weights", 3, "Donor weights were inspected, with no single unusual donor carrying the result."),
    ],
    "its": [
        ("its_pre_period", 2, "There are enough pre-intervention points to estimate the trend and seasonality, and the intervention date was not chosen after seeing the series."),
        ("its_concurrent", 2, "Other events at the intervention date are listed and addressed, with a control series where one exists."),
        ("its_autocorrelation", 3, "Autocorrelation is modelled or inference is robust to it."),
    ],
    "matching": [
        ("match_balance", 2, "Covariate balance after matching or weighting is reported for every covariate, and the balance rule was stated beforehand."),
        ("match_overlap", 2, "Trimmed or unmatched units are counted, and the estimand is restated for the retained population."),
        ("match_inference", 3, "Standard errors account for the matching or weighting step (not an ordinary bootstrap for nearest-neighbour matching with replacement)."),
        ("match_unmeasured", 3, "Matching on observables is acknowledged as removing only measured confounding, with sensitivity analysis."),
    ],
    "shift_share": [
        ("ss_source", 2, "Identification is argued from either exogenous shares or exogenous shocks, stating which."),
        ("ss_inference", 3, "Standard errors are robust to the shared shock exposure across units, not only clustered by region."),
        ("ss_balance", 3, "Shares or shocks are checked against pre-determined characteristics and pre-trends."),
    ],
    "dml": [
        ("dml_contrast", 2, "A causal contrast and an identification argument are written before any learner is chosen."),
        ("dml_crossfit", 3, "Cross-fitting separates nuisance estimation from the target estimate, with held-out diagnostics."),
        ("dml_overlap", 3, "Estimated propensities are away from 0 and 1, and the share trimmed is reported."),
    ],
    "survival": [
        ("surv_time_zero", 2, "Time zero is the same for every unit and is the moment eligibility and assignment align (no immortal time)."),
        ("surv_censoring", 2, "Censoring is argued as non-informative given covariates, or handled with weights."),
        ("surv_effect_scale", 3, "Hazard ratios are not read as causal effects on their own; a risk or survival difference at a stated horizon is reported with it."),
        ("surv_time_varying", 3, "Time-varying exposure and confounders are handled with a method that suits them."),
    ],
}

DESIGNS = tuple(sorted(DESIGN_ITEMS))
ITEM_TABLE = {}
for _id, _phase, _text in UNIVERSAL:
    ITEM_TABLE[_id] = (_phase, _text, "universal")
for _design, _rows in DESIGN_ITEMS.items():
    for _id, _phase, _text in _rows:
        if _id in ITEM_TABLE:
            raise SystemExit("duplicate item id in the pinned table: " + _id)
        ITEM_TABLE[_id] = (_phase, _text, _design)


def items_for(designs):
    """Item ids that apply to these designs, in phase order, universal first."""
    ids = [i for i, _, _ in UNIVERSAL]
    for d in designs:
        ids.extend(i for i, _, _ in DESIGN_ITEMS[d])
    seen, out = set(), []
    for i in ids:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return sorted(out, key=lambda i: (ITEM_TABLE[i][0], ids.index(i)))


def validate_record(doc):
    """Return a list of problems. An empty list means the record is acceptable."""
    bad = []
    if not isinstance(doc, dict):
        return ["the record must be a JSON object"]
    if set(doc) - {"schemaVersion", "designs", "answers"}:
        bad.append("unknown top-level key: " + ", ".join(sorted(set(doc) - {"schemaVersion", "designs", "answers"})))
    if doc.get("schemaVersion") != SCHEMA:
        bad.append("schemaVersion must be %d" % SCHEMA)
    designs = doc.get("designs")
    if not isinstance(designs, list) or not designs:
        bad.append("designs must be a non-empty list")
        designs = []
    for d in designs:
        if d not in DESIGN_ITEMS:
            bad.append("design not in the allowlist: %r" % (d,))
    if len(set(designs)) != len(designs):
        bad.append("designs repeat")
    answers = doc.get("answers")
    if not isinstance(answers, dict):
        return bad + ["answers must be an object"]
    allowed = set(items_for([d for d in designs if d in DESIGN_ITEMS]))
    for item, ans in answers.items():
        if item not in allowed:
            bad.append("item not allowed for these designs: %r" % (item,))
            continue
        if not isinstance(ans, dict) or set(ans) != {"status", "note"}:
            bad.append("answer for %s must have exactly status and note" % item)
            continue
        if ans["status"] not in STATUSES:
            bad.append("status for %s must be one of %s" % (item, ", ".join(STATUSES)))
        if not isinstance(ans["note"], str) or not ans["note"].strip() or len(ans["note"]) > MAX_NOTE:
            bad.append("note for %s must be 1 to %d characters" % (item, MAX_NOTE))
    return bad


def summarize(doc):
    """Verdict, per-item lines and the allowed language for a valid record."""
    designs = doc["designs"]
    answers = doc["answers"]
    ids = items_for(designs)
    stop = any(
        answers.get(i, {}).get("status") == "fail" and ITEM_TABLE[i][0] <= 2 for i in ids
    )
    rows, fails, caveats, open_ = [], [], [], []
    for i in ids:
        phase = ITEM_TABLE[i][0]
        ans = answers.get(i)
        if stop and phase == 3:
            rows.append({"item": i, "phase": phase, "status": "not evaluated", "note": "an earlier-phase item failed"})
            continue
        if ans is None:
            rows.append({"item": i, "phase": phase, "status": "open", "note": ""})
            open_.append(i)
            continue
        rows.append({"item": i, "phase": phase, "status": ans["status"], "note": ans["note"]})
        if ans["status"] == "fail":
            fails.append(i)
        elif ans["status"] == "caveat":
            caveats.append(i)
    if fails:
        verdict, language = "fail", "associational or descriptive only; list the failed items as the required remediation"
    elif open_:
        verdict, language = "incomplete", "none yet; answer the open items before any causal wording"
    elif caveats:
        verdict, language = "caveated pass", "causal wording with each caveat stated beside the claim"
    else:
        verdict, language = "pass", "causal wording, naming the assumptions that remain untestable"
    return {"verdict": verdict, "allowedLanguage": language, "designs": designs, "items": rows,
            "fail": fails, "caveat": caveats, "open": open_}


def load(path):
    if not path.endswith(".json"):
        raise SystemExit("the record file must end in .json")
    try:
        size = os.path.getsize(path)
    except OSError as e:
        raise SystemExit("cannot read %s: %s" % (path, e.strerror))
    if size > MAX_FILE_BYTES:
        raise SystemExit("record file is larger than %d bytes" % MAX_FILE_BYTES)
    try:
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError) as e:
        raise SystemExit("cannot read %s as JSON: %s" % (path, e))
    problems = validate_record(doc)
    if problems:
        raise SystemExit("invalid record:\n  " + "\n  ".join(problems))
    return doc


def save(path, doc):
    problems = validate_record(doc)
    if problems:
        raise SystemExit("refusing to write an invalid record:\n  " + "\n  ".join(problems))
    folder = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("designs")
    s = sub.add_parser("items")
    s.add_argument("design", nargs="+", choices=DESIGNS)
    s = sub.add_parser("init")
    s.add_argument("file")
    s.add_argument("--design", action="append", required=True, choices=DESIGNS)
    s = sub.add_parser("record")
    s.add_argument("file")
    s.add_argument("item")
    s.add_argument("status", choices=STATUSES)
    s.add_argument("--note", required=True)
    s = sub.add_parser("summary")
    s.add_argument("file")
    s.add_argument("--json", action="store_true")
    a = p.parse_args(argv)

    if a.cmd == "designs":
        print("\n".join(DESIGNS))
        return 0
    if a.cmd == "items":
        for i in items_for(a.design):
            print("%s  phase %d  %s" % (i, ITEM_TABLE[i][0], ITEM_TABLE[i][1]))
        return 0
    if a.cmd == "init":
        if os.path.exists(a.file):
            raise SystemExit("%s already exists; init never overwrites" % a.file)
        save(a.file, {"schemaVersion": SCHEMA, "designs": list(dict.fromkeys(a.design)), "answers": {}})
        print("created %s" % a.file)
        return 0
    doc = load(a.file)
    if a.cmd == "record":
        if a.item not in items_for(doc["designs"]):
            raise SystemExit("item %r is not in the allowlist for designs %s" % (a.item, ", ".join(doc["designs"])))
        doc["answers"][a.item] = {"status": a.status, "note": a.note.strip()}
        save(a.file, doc)
        print("recorded %s: %s" % (a.item, a.status))
        return 0
    res = summarize(doc)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print("verdict: %s" % res["verdict"])
        print("allowed language: %s" % res["allowedLanguage"])
        for r in res["items"]:
            print("  [%s] phase %d %s%s" % (r["status"], r["phase"], r["item"], (": " + r["note"]) if r["note"] else ""))
    return 0 if res["verdict"] in ("pass", "caveated pass") else 1


if __name__ == "__main__":
    sys.exit(main())

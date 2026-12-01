#!/usr/bin/env python3
"""Check the structure of a hypothesis record written from
assets/hypothesis-record.template.json.

Usage:  python3 -I check_hypothesis_record.py <absolute path to record.json>

It reads one JSON file and prints its findings. It writes nothing, makes no
network call and uses only the standard library. It checks structure and
internal consistency. It cannot tell whether a hypothesis is true, whether a
prediction is a good one, or whether a gate was answered honestly.

Exit codes: 0 no errors (notes may be printed), 1 errors found, 2 the input is
unreadable, too large or not a JSON object.

Adapted in structure and vocabulary from the hypothesis-generation skill of
K-Dense Scientific Agent Skills (K-Dense Inc., MIT); written afresh for
Biorouter and much smaller. See LICENSE-UPSTREAM next to SKILL.md.
"""
import json
import os
import re
import sys

MAX_BYTES = 1_000_000
QUESTION_TYPES = {"descriptive", "associational", "predictive", "causal", "mechanistic"}
STATUSES = {"candidate", "survived_test", "failed_test", "set_aside"}
GATE_NAMES = ("human_subjects", "animal_research", "biosafety", "dual_use", "data_governance", "regulatory")
GATE_VALUES = {"undetermined", "not_applicable", "approved", "blocked"}
CAUSAL_WORDS = re.compile(r"\b(causes?|caused|leads? to|drives?|driven by|results? in|due to)\b", re.I)


def text(value):
    return isinstance(value, str) and value.strip() != ""


def check(rec):
    errors, notes = [], []

    def err(msg):
        errors.append(msg)

    def note(msg):
        notes.append(msg)

    for key in ("record_id", "human_owner", "observation", "research_question", "hypotheses",
                "null_hypotheses", "predictions", "gates", "analysis_plan"):
        if key not in rec:
            err(f"missing top-level field: {key}")
    if not text(rec.get("record_id")):
        err("record_id must be non-empty text")
    if not text(rec.get("human_owner")):
        err("human_owner must name the accountable person")

    obs = rec.get("observation")
    if not isinstance(obs, dict) or not text(obs.get("statement")) or not text(obs.get("provenance")):
        err("observation needs a statement and its provenance")
        obs = obs if isinstance(obs, dict) else {}
    selected = obs.get("selected_after_viewing_results", "undetermined")
    if selected not in ("yes", "no", "undetermined"):
        err("observation.selected_after_viewing_results must be yes, no or undetermined")

    rq = rec.get("research_question")
    qtype = None
    if not isinstance(rq, dict) or not text(rq.get("statement")):
        err("research_question needs a statement")
    else:
        qtype = rq.get("question_type")
        if not isinstance(qtype, str) or qtype not in QUESTION_TYPES:
            err("research_question.question_type must be one of " + ", ".join(sorted(QUESTION_TYPES)))

    # Hypotheses: three to five rivals, from at least two explanatory classes.
    hyps = rec.get("hypotheses")
    hyp_ids = []
    if not isinstance(hyps, list):
        err("hypotheses must be a list")
        hyps = []
    elif not 3 <= len(hyps) <= 5:
        err(f"hypotheses has {len(hyps)} entries; write three to five rival explanations")
    classes = set()
    for i, h in enumerate(hyps):
        if not isinstance(h, dict):
            err(f"hypotheses[{i}] must be an object")
            continue
        hid = h.get("id")
        if not text(hid):
            err(f"hypotheses[{i}] needs an id")
        elif hid in hyp_ids:
            err(f"duplicate hypothesis id {hid}")
        else:
            hyp_ids.append(hid)
        if not text(h.get("statement")):
            err(f"{hid or i}: statement is empty")
        if not isinstance(h.get("status"), str) or h.get("status") not in STATUSES:
            err(f"{hid or i}: status must be one of " + ", ".join(sorted(STATUSES)))
        if not text(h.get("explanatory_class")):
            err(f"{hid or i}: explanatory_class is empty")
        else:
            classes.add(h["explanatory_class"].strip().lower())
        if isinstance(qtype, str) and qtype in QUESTION_TYPES and qtype != "causal" and text(h.get("statement")) and CAUSAL_WORDS.search(h["statement"]):
            note(f"{hid or i}: causal wording in this {qtype} record; check that the design supports it")
    if hyps and len(classes) < 2:
        err("the rivals come from one explanatory class; add a rival of a different kind (artifact, confounding, selection, reverse direction, context or chance)")

    # Null.
    nulls = rec.get("null_hypotheses")
    if not isinstance(nulls, list) or not nulls:
        err("write at least one null hypothesis")
    else:
        for i, n in enumerate(nulls):
            if not isinstance(n, dict) or not text(n.get("id")) or not text(n.get("statement")) or not text(n.get("decision_rule")):
                err(f"null_hypotheses[{i}] needs an id, a statement and a decision_rule")

    # Predictions: each names a rival, a falsifier and an indeterminate outcome.
    preds = rec.get("predictions")
    covered = set()
    pred_ids = []
    if not isinstance(preds, list) or not preds:
        err("write at least one prediction")
        preds = []
    for i, p in enumerate(preds):
        if not isinstance(p, dict):
            err(f"predictions[{i}] must be an object")
            continue
        pid = p.get("id")
        if not text(pid):
            err(f"predictions[{i}] needs an id")
        elif pid in pred_ids:
            err(f"duplicate prediction id {pid}")
        else:
            pred_ids.append(pid)
        hid = p.get("hypothesis_id")
        if hid not in hyp_ids:
            err(f"{pid or i}: hypothesis_id {hid!r} names no hypothesis")
        else:
            covered.add(hid)
        for field in ("observable", "expected_pattern", "falsifier", "expected_if_rival", "indeterminate_result"):
            if not text(p.get(field)):
                err(f"{pid or i}: {field} is empty")
        rivals = p.get("rival_ids")
        if not isinstance(rivals, list) or not rivals:
            err(f"{pid or i}: rival_ids must name at least one rival hypothesis")
        else:
            for r in rivals:
                if r not in hyp_ids:
                    err(f"{pid or i}: rival {r!r} names no hypothesis")
                elif r == hid:
                    err(f"{pid or i}: a hypothesis cannot be its own rival")
    for hid in hyp_ids:
        if hid not in covered:
            err(f"{hid}: no prediction is written for this hypothesis")

    # Gates start undetermined; any other answer needs the person's evidence.
    gates = rec.get("gates")
    evidence = rec.get("gate_evidence", {})
    if not isinstance(evidence, dict):
        err("gate_evidence must be an object")
        evidence = {}
    undetermined = []
    if not isinstance(gates, dict):
        err("gates must be an object")
    else:
        for g in GATE_NAMES:
            v = gates.get(g)
            if not isinstance(v, str) or v not in GATE_VALUES:
                err(f"gates.{g} must be one of " + ", ".join(sorted(GATE_VALUES)))
            elif v == "undetermined":
                undetermined.append(g)
            else:
                if not text(evidence.get(g)):
                    err(f"gates.{g} is {v} but gate_evidence.{g} is empty; say what the person showed")
                if v == "blocked":
                    note(f"gates.{g} is blocked: stop and take it to the person's institution")
    if undetermined:
        note("gates still undetermined: " + ", ".join(undetermined))

    plan = rec.get("analysis_plan")
    if not isinstance(plan, dict):
        err("analysis_plan must be an object")
    else:
        cx = plan.get("confirmatory_or_exploratory")
        if cx not in ("confirmatory", "exploratory"):
            err("analysis_plan.confirmatory_or_exploratory must be confirmatory or exploratory")
        elif cx == "confirmatory" and selected != "no":
            err("a pattern noticed after viewing results (or not yet known to be prospective) cannot be labelled confirmatory")
        if not text(plan.get("decision_rule")):
            err("analysis_plan.decision_rule is empty")
        if plan.get("preregistration_status", "undetermined") == "undetermined":
            note("preregistration_status is undetermined")

    return errors, notes


def main(argv):
    if len(argv) != 2:
        print("usage: python3 -I check_hypothesis_record.py <absolute path to record.json>", file=sys.stderr)
        return 2
    path = argv[1]
    try:
        if not os.path.isfile(path):
            print(f"unreadable: {path} is not a regular file", file=sys.stderr)
            return 2
        if os.path.getsize(path) > MAX_BYTES:
            print(f"unreadable: {path} is larger than {MAX_BYTES} bytes", file=sys.stderr)
            return 2
        with open(path, "r", encoding="utf-8") as fh:
            rec = json.load(fh)
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        print(f"unreadable: {exc.__class__.__name__}: {exc}", file=sys.stderr)
        return 2
    if not isinstance(rec, dict):
        print("unreadable: the record must be a JSON object", file=sys.stderr)
        return 2
    errors, notes = check(rec)
    for e in errors:
        print(f"error: {e}")
    for n in notes:
        print(f"note: {n}")
    print(f"result: {len(errors)} error(s), {len(notes)} note(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

#!/usr/bin/env python3
"""Turn a target trial protocol table into a pass, caveat or fail checklist record. Standard library only.

    python3 protocol_checklist.py template > protocol.json
    python3 protocol_checklist.py checks
    python3 protocol_checklist.py check protocol.json [--json] [--out record.json]

The protocol table is a small JSON file written from the design and the data dictionary. It holds
words and yes or no answers about the design. It never holds record-level data: free text is
limited in length and screened for identifier-shaped strings, and a table that carries them fails.

The script reads the one file named on the command line and, with --out, writes one new .json file
(it never overwrites). It opens no network connection, starts no program, runs no query and
changes no other file. The checks are pinned in this file. A missing answer counts as a fail, so a
blank table cannot pass.

Reading the result (the same words appear in SKILL.md):
  fail            at least one check failed. Fix the design before estimating anything.
  caveated pass   no fail, at least one caveat. State each caveat beside the result.
  pass            every check passed.
A pass means the table says the design handles the point. It does not show that the data do.
Exit status: 0 pass or caveated pass, 1 fail, 2 unreadable or invalid table.
"""

import argparse
import json
import os
import re
import sys
import tempfile

SCHEMA = 1
MAX_FILE_BYTES = 100_000
MAX_TEXT = 400
STATUSES = ("pass", "caveat", "fail")

ELEMENTS = (
    "eligibility",
    "treatment_strategies",
    "assignment",
    "time_zero",
    "follow_up",
    "outcome",
    "causal_contrast",
    "analysis_plan",
)
FITS = ("exact", "approximate", "not_emulable")
ELEMENT_KEYS = {"target", "emulation", "fit", "imperfection"}

COMPARATORS = ("active", "nonuser", "none")
STRATEGY_TYPES = ("initiation", "sustained")
SUSTAINED_METHODS = ("clone_censor_weight", "inverse_probability_of_adherence", "other")
CONTRASTS = ("itt_analogue", "pp_analogue")
SOURCES = ("omop", "cdw", "claims", "registry", "other")
IRB = ("approved", "exempt", "not_human_subjects", "pending", "unknown")
IRB_OK = ("approved", "exempt", "not_human_subjects")
DUA = ("in_place", "not_needed", "pending", "unknown")
DUA_OK = ("in_place", "not_needed")

SECTION_KEYS = {
    "design": {
        "protocol_written_before_data", "time_zero_aligned", "new_user", "prevalent_user_reason",
        "comparator", "comparator_reason", "strategy_type", "grace_period_days", "grace_period_handling",
        "sustained_method", "causal_contrast", "adherence_adjustment",
    },
    "confounding": {"baseline_confounders", "all_measured_at_or_before_time_zero", "overlap_planned", "balance_planned"},
    "controls": {"negative_control_exposure", "negative_control_outcome", "negative_controls_reason", "bias_analysis_planned"},
    "data": {"source", "cdw_reason", "code_lists_recorded", "code_list_vocabulary_and_version"},
    "governance": {
        "irb_status", "data_use_agreement", "minimum_necessary", "record_level_data_in_chat",
        "small_cell_threshold", "exports_leave_private_chat", "deidentification_applied",
    },
    "reporting": {"guidelines"},
}

# Strings that look like identifiers. Study design text has no use for them.
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
PHONE = re.compile(r"(?<!\d)(?:\+?1[ .-])?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)")
LONG_NUMBER = re.compile(r"(?<![\d.])\d{7,}(?![\d.])")
FULL_DATE = re.compile(r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4})\b")


def template():
    el = {"target": "", "emulation": "", "fit": "approximate", "imperfection": ""}
    return {
        "schemaVersion": SCHEMA,
        "question": "",
        "elements": {name: dict(el) for name in ELEMENTS},
        "design": {
            "protocol_written_before_data": None,
            "time_zero_aligned": None,
            "new_user": None,
            "prevalent_user_reason": "",
            "comparator": "",
            "comparator_reason": "",
            "strategy_type": "",
            "grace_period_days": None,
            "grace_period_handling": "",
            "sustained_method": "",
            "causal_contrast": "",
            "adherence_adjustment": None,
        },
        "confounding": {
            "baseline_confounders": [],
            "all_measured_at_or_before_time_zero": None,
            "overlap_planned": None,
            "balance_planned": None,
        },
        "controls": {
            "negative_control_exposure": None,
            "negative_control_outcome": None,
            "negative_controls_reason": "",
            "bias_analysis_planned": None,
        },
        "data": {"source": "", "cdw_reason": "", "code_lists_recorded": None, "code_list_vocabulary_and_version": ""},
        "governance": {
            "irb_status": "",
            "data_use_agreement": "",
            "minimum_necessary": None,
            "record_level_data_in_chat": None,
            "small_cell_threshold": None,
            "exports_leave_private_chat": None,
            "deidentification_applied": None,
        },
        "reporting": {"guidelines": []},
    }


# (id, text). The order is the order of the record.
CHECKS = [
    ("protocol_before_data", "The protocol table was written before any data were opened."),
    ("no_identifiers", "The table holds no identifier-shaped text (emails, phone numbers, long record numbers, numbers shaped like a national identifier)."),
    ("dates_are_not_individual", "The table holds no full calendar dates that could belong to a person."),
    ("target_written", "Every element has a written target trial specification."),
] + [("emulation_" + e, "Element '%s' is emulated, and every departure from the target trial is listed." % e) for e in ELEMENTS] + [
    ("time_zero_aligned", "Eligibility, treatment assignment and the start of follow-up fall at the same moment for each person."),
    ("confounders_before_time_zero", "Baseline confounders are named and all are measured at or before time zero."),
    ("user_definition", "Treatment starts are new users, or a prevalent-user design is argued."),
    ("comparator", "The comparator is an active comparator, or the choice of another is argued."),
    ("strategy_and_grace_period", "The strategy type and the grace period are stated, and a long grace period is handled without immortal time."),
    ("contrast_analogue", "The causal contrast is an intention-to-treat or per-protocol analogue, and the per-protocol one adjusts for adherence."),
    ("overlap_and_balance", "Overlap and covariate balance diagnostics are planned."),
    ("negative_controls", "Negative control exposures and outcomes are planned, or the reason they are not is written."),
    ("bias_analysis_handoff", "Quantitative bias analysis is planned and handed to robustness-and-sensitivity-analysis."),
    ("code_lists_recorded", "Code lists are recorded with their vocabulary and version."),
    ("data_source_order", "The de-identified OMOP source comes before the identified warehouse, and the warehouse is used only with a stated reason."),
    ("irb_status", "An IRB or privacy board determination is in hand."),
    ("data_use_agreement", "A data use agreement is in place or not needed."),
    ("minimum_necessary", "Only the minimum necessary data are requested."),
    ("no_record_level_data_in_chat", "No record-level data are in the chat."),
    ("small_cell_suppression", "A small-cell suppression threshold is set for anything exported."),
    ("export_deidentified", "Any table that leaves a private chat is de-identified first."),
    ("reporting_guidelines", "The report follows TARGET and RECORD or RECORD-PE."),
]
CHECK_IDS = [c for c, _ in CHECKS]
CHECK_TEXT = dict(CHECKS)


def _is_text(v):
    return isinstance(v, str)


def _bool_or_none(v):
    return v is None or isinstance(v, bool)


def validate_table(doc):
    """Return a list of problems with the shape of the table. An empty list means it can be checked."""
    bad = []
    if not isinstance(doc, dict):
        return ["the protocol table must be a JSON object"]
    allowed_top = {"schemaVersion", "question", "elements"} | set(SECTION_KEYS)
    extra = set(doc) - allowed_top
    if extra:
        bad.append("unknown top-level key: " + ", ".join(sorted(extra)))
    if doc.get("schemaVersion") != SCHEMA:
        bad.append("schemaVersion must be %d" % SCHEMA)
    if not _is_text(doc.get("question", "")) or len(doc.get("question", "")) > MAX_TEXT:
        bad.append("question must be text of at most %d characters" % MAX_TEXT)
    elements = doc.get("elements")
    if not isinstance(elements, dict):
        bad.append("elements must be an object")
    else:
        if set(elements) - set(ELEMENTS):
            bad.append("unknown element: " + ", ".join(sorted(set(elements) - set(ELEMENTS))))
        for name, el in elements.items():
            if name not in ELEMENTS:
                continue
            if not isinstance(el, dict) or set(el) - ELEMENT_KEYS:
                bad.append("element %s must be an object with only target, emulation, fit and imperfection" % name)
                continue
            for k in ("target", "emulation", "imperfection"):
                v = el.get(k, "")
                if not _is_text(v) or len(v) > MAX_TEXT:
                    bad.append("element %s: %s must be text of at most %d characters" % (name, k, MAX_TEXT))
            if el.get("fit", "") not in FITS and el.get("fit", "") != "":
                bad.append("element %s: fit must be one of %s" % (name, ", ".join(FITS)))
    for section, keys in SECTION_KEYS.items():
        sec = doc.get(section, {})
        if not isinstance(sec, dict):
            bad.append("%s must be an object" % section)
            continue
        if set(sec) - keys:
            bad.append("%s: unknown key: %s" % (section, ", ".join(sorted(set(sec) - keys))))
    bad += _section_types(doc)
    return bad


def _section_types(doc):
    bad = []
    sections = {s: doc.get(s, {}) for s in SECTION_KEYS}
    if not all(isinstance(v, dict) for v in sections.values()):
        return bad
    bools = {
        "design": ("protocol_written_before_data", "time_zero_aligned", "new_user", "adherence_adjustment"),
        "confounding": ("all_measured_at_or_before_time_zero", "overlap_planned", "balance_planned"),
        "controls": ("negative_control_exposure", "negative_control_outcome", "bias_analysis_planned"),
        "data": ("code_lists_recorded",),
        "governance": ("minimum_necessary", "record_level_data_in_chat", "exports_leave_private_chat", "deidentification_applied"),
    }
    for sec, keys in bools.items():
        for k in keys:
            if not _bool_or_none(sections[sec].get(k)):
                bad.append("%s.%s must be true, false or null" % (sec, k))
    enums = {
        ("design", "comparator"): COMPARATORS,
        ("design", "strategy_type"): STRATEGY_TYPES,
        ("design", "sustained_method"): SUSTAINED_METHODS,
        ("design", "causal_contrast"): CONTRASTS,
        ("data", "source"): SOURCES,
        ("governance", "irb_status"): IRB,
        ("governance", "data_use_agreement"): DUA,
    }
    for (sec, k), allowed in enums.items():
        v = sections[sec].get(k, "")
        if v != "" and v not in allowed:
            bad.append("%s.%s must be one of %s" % (sec, k, ", ".join(allowed)))
    for sec, k in (("design", "grace_period_days"), ("governance", "small_cell_threshold")):
        v = sections[sec].get(k)
        if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 0 or v > 100000):
            bad.append("%s.%s must be a whole number from 0 to 100000, or null" % (sec, k))
    for sec, k in (
        ("design", "prevalent_user_reason"), ("design", "comparator_reason"), ("design", "grace_period_handling"),
        ("controls", "negative_controls_reason"), ("data", "cdw_reason"), ("data", "code_list_vocabulary_and_version"),
    ):
        v = sections[sec].get(k, "")
        if not _is_text(v) or len(v) > MAX_TEXT:
            bad.append("%s.%s must be text of at most %d characters" % (sec, k, MAX_TEXT))
    for sec, k in (("confounding", "baseline_confounders"), ("reporting", "guidelines")):
        v = sections[sec].get(k, [])
        if not isinstance(v, list) or len(v) > 100 or any(not _is_text(x) or not x.strip() or len(x) > 100 for x in v):
            bad.append("%s.%s must be a list of at most 100 short texts" % (sec, k))
    return bad


def all_text(doc):
    """Every free-text value in the table, for the identifier screen."""
    out = [doc.get("question", "")]
    for el in (doc.get("elements") or {}).values():
        out += [el.get(k, "") for k in ("target", "emulation", "imperfection")]
    for sec in SECTION_KEYS:
        for v in (doc.get(sec) or {}).values():
            if isinstance(v, str):
                out.append(v)
            elif isinstance(v, list):
                out += [x for x in v if isinstance(x, str)]
    return [t for t in out if t]


def _row(cid, status, note):
    return {"check": cid, "status": status, "note": note}


def _missing(what):
    return "not stated: %s (a missing answer counts as a fail)" % what


def evaluate(doc):
    """Run every check on a valid table. Returns the record."""
    d = doc.get("design", {})
    c = doc.get("confounding", {})
    k = doc.get("controls", {})
    data = doc.get("data", {})
    g = doc.get("governance", {})
    rep = doc.get("reporting", {})
    rows = []

    v = d.get("protocol_written_before_data")
    if v is True:
        rows.append(_row("protocol_before_data", "pass", "written before the data were opened"))
    elif v is False:
        rows.append(_row("protocol_before_data", "caveat", "written after the data were seen; say so in the report and list what changed"))
    else:
        rows.append(_row("protocol_before_data", "fail", _missing("whether the protocol came before the data")))

    texts = all_text(doc)
    hits = sorted({name for name, rx in (("email", EMAIL), ("phone", PHONE), ("national identifier shape", SSN), ("long number", LONG_NUMBER)) for t in texts if rx.search(t)})
    if hits:
        rows.append(_row("no_identifiers", "fail", "identifier-shaped text found (%s); remove it and describe the variable instead" % ", ".join(hits)))
    else:
        rows.append(_row("no_identifiers", "pass", "no identifier-shaped text found"))
    if any(FULL_DATE.search(t) for t in texts):
        rows.append(_row("dates_are_not_individual", "caveat", "a full calendar date is in the table; give a year or a relative time unless it is a fixed study boundary"))
    else:
        rows.append(_row("dates_are_not_individual", "pass", "no full calendar dates"))

    elements = doc.get("elements", {})
    no_target = [e for e in ELEMENTS if not str(elements.get(e, {}).get("target", "")).strip()]
    rows.append(_row("target_written", "fail" if no_target else "pass",
                     ("no target written for: " + ", ".join(no_target)) if no_target else "all eight elements have a target"))
    for e in ELEMENTS:
        el = elements.get(e, {})
        fit = el.get("fit", "")
        emu = str(el.get("emulation", "")).strip()
        imp = str(el.get("imperfection", "")).strip()
        cid = "emulation_" + e
        if fit not in FITS:
            rows.append(_row(cid, "fail", _missing("fit for " + e)))
        elif fit == "not_emulable":
            rows.append(_row(cid, "fail", "the data cannot emulate this element; change the question, the data or the contrast"))
        elif not emu:
            rows.append(_row(cid, "fail", _missing("how the data emulate " + e)))
        elif fit == "exact":
            rows.append(_row(cid, "pass", "emulated as the target trial specifies"))
        elif imp:
            rows.append(_row(cid, "caveat", "approximate: " + imp))
        else:
            rows.append(_row(cid, "fail", "approximate but no imperfection is listed"))

    v = d.get("time_zero_aligned")
    if v is True:
        rows.append(_row("time_zero_aligned", "pass", "eligibility, assignment and follow-up start together"))
    elif v is False:
        rows.append(_row("time_zero_aligned", "fail", "time zero differs between these; realign them (immortal time and selection bias follow)"))
    else:
        rows.append(_row("time_zero_aligned", "fail", _missing("whether time zero is aligned")))

    confs = c.get("baseline_confounders", [])
    before = c.get("all_measured_at_or_before_time_zero")
    if not confs:
        rows.append(_row("confounders_before_time_zero", "fail", _missing("the baseline confounders")))
    elif before is True:
        rows.append(_row("confounders_before_time_zero", "pass", "%d confounders, all at or before time zero" % len(confs)))
    elif before is False:
        rows.append(_row("confounders_before_time_zero", "fail", "a confounder is measured after time zero; drop it or move it to the time-varying part of the model"))
    else:
        rows.append(_row("confounders_before_time_zero", "fail", _missing("when the confounders were measured")))

    nu = d.get("new_user")
    reason = str(d.get("prevalent_user_reason", "")).strip()
    if nu is True:
        rows.append(_row("user_definition", "pass", "new users with a washout"))
    elif nu is False and reason:
        rows.append(_row("user_definition", "caveat", "prevalent users: " + reason))
    elif nu is False:
        rows.append(_row("user_definition", "fail", "prevalent users with no argument; survivors of early events are over-represented"))
    else:
        rows.append(_row("user_definition", "fail", _missing("new-user or prevalent-user design")))

    comp = d.get("comparator", "")
    creason = str(d.get("comparator_reason", "")).strip()
    if comp == "active":
        rows.append(_row("comparator", "pass", "active comparator"))
    elif comp == "nonuser" and creason:
        rows.append(_row("comparator", "caveat", "non-user comparator: " + creason))
    elif comp == "nonuser":
        rows.append(_row("comparator", "fail", "non-user comparator with no argument; confounding by indication and immortal time are likely"))
    else:
        rows.append(_row("comparator", "fail", _missing("the comparator") if comp == "" else "no comparator strategy"))

    st = d.get("strategy_type", "")
    gp = d.get("grace_period_days")
    gh = d.get("grace_period_handling", "")
    sm = d.get("sustained_method", "")
    if st not in STRATEGY_TYPES:
        rows.append(_row("strategy_and_grace_period", "fail", _missing("strategy type")))
    elif gp is None:
        rows.append(_row("strategy_and_grace_period", "fail", _missing("the grace period in days, 0 if none")))
    elif st == "sustained" and sm == "":
        rows.append(_row("strategy_and_grace_period", "fail", "a sustained strategy needs a method for deviations (clone, censor, weight)"))
    elif gp > 0 and "clone" not in str(gh).lower():
        rows.append(_row("strategy_and_grace_period", "caveat", "a grace period of %d days with no cloning; check for immortal time" % gp))
    else:
        rows.append(_row("strategy_and_grace_period", "pass", "%s strategy, grace period %d days" % (st, gp)))

    cc = d.get("causal_contrast", "")
    adh = d.get("adherence_adjustment")
    if cc == "itt_analogue":
        rows.append(_row("contrast_analogue", "pass", "intention-to-treat analogue (observational, so it is not the trial's ITT)"))
    elif cc == "pp_analogue" and adh is True:
        rows.append(_row("contrast_analogue", "pass", "per-protocol analogue with adherence adjustment"))
    elif cc == "pp_analogue":
        rows.append(_row("contrast_analogue", "fail", "per-protocol analogue without adjustment for time-varying adherence"))
    else:
        rows.append(_row("contrast_analogue", "fail", _missing("the causal contrast")))

    if c.get("overlap_planned") is True and c.get("balance_planned") is True:
        rows.append(_row("overlap_and_balance", "pass", "overlap and balance planned"))
    else:
        rows.append(_row("overlap_and_balance", "fail", "overlap and balance diagnostics must both be planned"))

    nce, nco = k.get("negative_control_exposure"), k.get("negative_control_outcome")
    nreason = str(k.get("negative_controls_reason", "")).strip()
    if nce is True and nco is True:
        rows.append(_row("negative_controls", "pass", "negative control exposure and outcome planned"))
    elif nce is True or nco is True:
        rows.append(_row("negative_controls", "caveat", "only one kind of negative control planned" + ((": " + nreason) if nreason else "")))
    elif nreason:
        rows.append(_row("negative_controls", "caveat", "none planned: " + nreason))
    else:
        rows.append(_row("negative_controls", "fail", _missing("negative controls or the reason there are none")))

    if k.get("bias_analysis_planned") is True:
        rows.append(_row("bias_analysis_handoff", "pass", "handed to robustness-and-sensitivity-analysis"))
    else:
        rows.append(_row("bias_analysis_handoff", "caveat", "no quantitative bias analysis planned; the report must say how far unmeasured confounding could move the result"))

    if data.get("code_lists_recorded") is True and str(data.get("code_list_vocabulary_and_version", "")).strip():
        rows.append(_row("code_lists_recorded", "pass", "code lists with vocabulary and version"))
    else:
        rows.append(_row("code_lists_recorded", "fail", "record every code list with its vocabulary and version"))

    src = data.get("source", "")
    if src == "":
        rows.append(_row("data_source_order", "fail", _missing("the data source")))
    elif src == "cdw" and not str(data.get("cdw_reason", "")).strip():
        rows.append(_row("data_source_order", "fail", "the identified warehouse needs a reason the OMOP source cannot serve"))
    elif src == "cdw":
        rows.append(_row("data_source_order", "caveat", "identified warehouse: " + data["cdw_reason"].strip()))
    else:
        rows.append(_row("data_source_order", "pass", "source: " + src))

    irb = g.get("irb_status", "")
    rows.append(_row("irb_status", "pass" if irb in IRB_OK else "fail",
                     ("determination: " + irb) if irb in IRB_OK else (_missing("the IRB status") if irb == "" else "IRB status is %s; no data access until it is settled" % irb)))
    dua = g.get("data_use_agreement", "")
    rows.append(_row("data_use_agreement", "pass" if dua in DUA_OK else "fail",
                     ("agreement: " + dua) if dua in DUA_OK else (_missing("the data use agreement") if dua == "" else "agreement is %s; no data access until it is settled" % dua)))
    rows.append(_row("minimum_necessary", "pass" if g.get("minimum_necessary") is True else "fail",
                     "minimum necessary data only" if g.get("minimum_necessary") is True else "state that only the minimum necessary data are requested"))
    rl = g.get("record_level_data_in_chat")
    if rl is False:
        rows.append(_row("no_record_level_data_in_chat", "pass", "counts and tables only"))
    elif rl is True:
        rows.append(_row("no_record_level_data_in_chat", "fail", "record-level data are in the chat; stop, move to a private chat and de-identify"))
    else:
        rows.append(_row("no_record_level_data_in_chat", "fail", _missing("whether record-level data are in the chat")))
    th = g.get("small_cell_threshold")
    if th is None or th < 1:
        rows.append(_row("small_cell_suppression", "fail", _missing("a small-cell threshold of 1 or more")))
    elif th < 11:
        rows.append(_row("small_cell_suppression", "caveat", "threshold %d is below 11, a common convention; confirm it against the site policy and the data agreement" % th))
    else:
        rows.append(_row("small_cell_suppression", "pass", "cells under %d are suppressed in exports" % th))
    ex, de = g.get("exports_leave_private_chat"), g.get("deidentification_applied")
    if ex is False:
        rows.append(_row("export_deidentified", "pass", "nothing leaves the private chat"))
    elif ex is True and de is True:
        rows.append(_row("export_deidentified", "pass", "exports are de-identified first (phi-deidentification)"))
    elif ex is True:
        rows.append(_row("export_deidentified", "fail", "a table leaves the private chat without de-identification; run phi-deidentification first"))
    else:
        rows.append(_row("export_deidentified", "fail", _missing("whether any table leaves the private chat")))

    gl = {x.strip().upper() for x in rep.get("guidelines", [])}
    if "TARGET" in gl and ({"RECORD", "RECORD-PE"} & gl):
        rows.append(_row("reporting_guidelines", "pass", "TARGET with RECORD"))
    elif "TARGET" in gl:
        rows.append(_row("reporting_guidelines", "caveat", "add RECORD, or RECORD-PE for a drug study"))
    else:
        rows.append(_row("reporting_guidelines", "fail", "the report must follow TARGET"))

    order = {cid: i for i, cid in enumerate(CHECK_IDS)}
    rows.sort(key=lambda r: order[r["check"]])
    fails = [r["check"] for r in rows if r["status"] == "fail"]
    caveats = [r["check"] for r in rows if r["status"] == "caveat"]
    if fails:
        verdict = "fail"
    elif caveats:
        verdict = "caveated pass"
    else:
        verdict = "pass"
    return {"schemaVersion": SCHEMA, "verdict": verdict, "fail": fails, "caveat": caveats, "checks": rows}


def read_table(path):
    if not path.endswith(".json"):
        raise SystemExit("the protocol table must be a .json file")
    try:
        size = os.path.getsize(path)
    except OSError as e:
        raise SystemExit("cannot read %s: %s" % (path, e.strerror))
    if size > MAX_FILE_BYTES:
        raise SystemExit("the protocol table is larger than %d bytes; it should hold design words only" % MAX_FILE_BYTES)
    try:
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError) as e:
        raise SystemExit("cannot read %s as JSON: %s" % (path, e))
    problems = validate_table(doc)
    if problems:
        raise SystemExit("invalid protocol table:\n  " + "\n  ".join(problems))
    return doc


def write_new(path, record):
    if not path.endswith(".json"):
        raise SystemExit("the record file must end in .json")
    if os.path.exists(path) or os.path.islink(path):
        raise SystemExit("%s already exists; this script never overwrites" % path)
    folder = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(record, fh, indent=2)
            fh.write("\n")
        os.link(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("template")
    sub.add_parser("checks")
    s = sub.add_parser("check")
    s.add_argument("file")
    s.add_argument("--json", action="store_true")
    s.add_argument("--out")
    a = p.parse_args(argv)

    if a.cmd == "template":
        print(json.dumps(template(), indent=2))
        return 0
    if a.cmd == "checks":
        for cid, text in CHECKS:
            print("%s  %s" % (cid, text))
        return 0
    try:
        doc = read_table(a.file)
    except SystemExit as e:
        print(e, file=sys.stderr)
        return 2
    rec = evaluate(doc)
    if a.out:
        try:
            write_new(a.out, rec)
        except SystemExit as e:
            print(e, file=sys.stderr)
            return 2
    if a.json:
        print(json.dumps(rec, indent=2))
    else:
        print("verdict: %s" % rec["verdict"])
        for r in rec["checks"]:
            print("  [%s] %s: %s" % (r["status"], r["check"], r["note"]))
    return 1 if rec["verdict"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())

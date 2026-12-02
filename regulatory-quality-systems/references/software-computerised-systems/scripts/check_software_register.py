#!/usr/bin/env python3
"""Structural check of a software and computerised-systems evidence register.

Standard library only, no network. Reads one bounded JSON file and reports which
evidence items are missing for each system, given its declared roles and
classification. It checks that evidence is named, never that it is adequate, and it
never decides applicability, classification, compliance or conformity.

The required-evidence tables below are a starting profile written for Biorouter.
The quality owner confirms them against the licensed standards before relying on them.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

MAX_BYTES = 2_000_000
MAX_SYSTEMS = 2_000
MAX_TEXT = 2_000
EXIT_OK, EXIT_FINDINGS, EXIT_INPUT = 0, 1, 2

DISCLAIMER = (
    "Structural evidence check only. A zero-finding result does not establish that "
    "software is or is not a device, that any class or scope is right, regulatory "
    "compliance, conformity, validation adequacy or inspection readiness."
)

ROLES = {
    "device_software_function",
    "production_or_quality_system_software",
    "laboratory_or_study_data_system",
    "research_only",
}
YES_NO = {"yes", "no"}
PLACEHOLDER = re.compile(r"^(?:tbd|todo|unknown|n/?a|none|replace[-_ ]?me|<[^>]+>|\[[^\]]+\])$", re.I)

# Starting profile: evidence keys required per software safety class (device software).
BASE_DEVICE = ["lifecycle_plan", "requirements", "risk_link", "system_test", "release_record",
               "change_and_problem_procedure"]
CLASS_EXTRA = {
    "A": [],
    "B": ["architecture", "detailed_design", "unit_verification", "integration_test", "soup_list"],
    "C": ["architecture", "detailed_design", "unit_verification", "unit_acceptance_criteria",
          "integration_test", "soup_list"],
}
# Required for any system whose software is not device software but is GxP-relevant.
GXP_BASE = ["lifecycle_plan", "requirements", "validation_summary", "change_and_problem_procedure",
            "release_record"]
GLP_EXTRA = ["backup_restore_test", "qa_unit_coverage", "archive_statement"]
PART11_BASE = ["access_control", "audit_trail", "record_copies", "retention_and_retrieval", "training"]
PART11_SIGNATURE = ["signature_manifestation", "signature_record_link"]
USABILITY_ROLE = "device_software_function"


class InputError(ValueError):
    pass


def _reject_constant(value: str) -> None:
    raise InputError(f"non-finite JSON number is not permitted: {value}")


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise InputError(f"duplicate JSON key is not permitted: {key}")
        out[key] = value
    return out


def load(path_text: str) -> dict[str, Any]:
    path = Path(path_text)
    if path.is_symlink():
        raise InputError("symbolic-link input is refused")
    try:
        st = path.stat()
    except OSError as exc:
        raise InputError(f"cannot stat input: {exc}") from exc
    if not path.is_file() or path.suffix.lower() != ".json":
        raise InputError("input must be a regular .json file")
    if st.st_size > MAX_BYTES:
        raise InputError(f"input exceeds {MAX_BYTES} bytes")
    try:
        value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique,
                           parse_constant=_reject_constant)
    except InputError:
        raise
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        raise InputError(f"cannot read JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise InputError("JSON root must be an object")
    return value


def named(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and not PLACEHOLDER.fullmatch(value.strip()) \
        and len(value) <= MAX_TEXT


def validate(data: dict[str, Any]) -> tuple[list[dict[str, str]], dict[str, int]]:
    findings: list[dict[str, str]] = []

    def add(code: str, path: str, message: str) -> None:
        findings.append({"code": code, "path": path, "message": message})

    meta = data.get("metadata")
    if not isinstance(meta, dict):
        add("TYPE_OBJECT", "metadata", "must be an object")
    else:
        for key in ("register_id", "review_date", "owner"):
            if not named(meta.get(key)):
                add("TEXT_REQUIRED", f"metadata.{key}", "requires non-placeholder text")
        if not (isinstance(meta.get("jurisdictions"), list) and meta["jurisdictions"]
                and all(named(j) for j in meta["jurisdictions"])):
            add("JURISDICTION_REQUIRED", "metadata.jurisdictions",
                "name at least one jurisdiction; rules differ by jurisdiction")
        if not (isinstance(meta.get("source_checks"), list) and meta["source_checks"]):
            add("SOURCE_CHECK_REQUIRED", "metadata.source_checks",
                "record which sources were confirmed at the issuer and when")
    systems = data.get("systems")
    if not isinstance(systems, list) or not systems:
        add("LIST_EMPTY", "systems", "must be a non-empty array")
        return findings, {"systems": 0}
    if len(systems) > MAX_SYSTEMS:
        add("LIST_BOUNDED", "systems", f"at most {MAX_SYSTEMS} systems")
        systems = systems[:MAX_SYSTEMS]
    seen: set[str] = set()
    for i, system in enumerate(systems):
        p = f"systems[{i}]"
        if not isinstance(system, dict):
            add("TYPE_OBJECT", p, "must be an object")
            continue
        sid = system.get("id")
        if not named(sid):
            add("TEXT_REQUIRED", f"{p}.id", "requires non-placeholder text")
        elif sid in seen:
            add("DUPLICATE_ID", f"{p}.id", f"duplicate system id {sid}")
        else:
            seen.add(sid)
        for key in ("name", "version", "owner"):
            if not named(system.get(key)):
                add("TEXT_REQUIRED", f"{p}.{key}", "requires non-placeholder text")
        roles = system.get("roles")
        if not (isinstance(roles, list) and roles
                and all(isinstance(r, str) and r in ROLES for r in roles)):
            add("ROLE_INVALID", f"{p}.roles", f"non-empty list of: {', '.join(sorted(ROLES))}")
            roles = []
        for key in ("records_regulated", "electronic_signatures", "glp_study_data"):
            value = system.get(key)
            if not (isinstance(value, str) and value in YES_NO):
                add("CHOICE_INVALID", f"{p}.{key}", "must be yes or no (fail closed: use yes when unsure)")
        if not named(system.get("classified_by")):
            add("CLASSIFIER_REQUIRED", f"{p}.classified_by",
                "a named person makes the classification, not this script")
        ev = system.get("evidence")
        if not isinstance(ev, dict):
            add("TYPE_OBJECT", f"{p}.evidence", "must be an object")
            ev = {}
        p11 = system.get("part11_controls")
        if not isinstance(p11, dict):
            p11 = {}

        def need(keys: list[str], source: dict[str, Any], base: str, why: str) -> None:
            for key in keys:
                if not named(source.get(key)):
                    add("EVIDENCE_MISSING", f"{base}.{key}", f"no evidence named ({why})")

        if "research_only" in roles:
            if not named(system.get("role_rationale")):
                add("RATIONALE_REQUIRED", f"{p}.role_rationale",
                    "a research-only label needs a recorded rationale")
            if len(roles) == 1 and (system.get("records_regulated") == "yes"
                                    or system.get("glp_study_data") == "yes"):
                add("ROLE_CONFLICT", f"{p}.roles",
                    "research_only conflicts with regulated records or GLP study data")
        if USABILITY_ROLE in roles:
            cls = system.get("safety_class")
            if not (isinstance(cls, str) and cls in CLASS_EXTRA):
                add("CHOICE_INVALID", f"{p}.safety_class", "must be A, B or C for device software")
            else:
                if not named(system.get("safety_class_rationale")):
                    add("RATIONALE_REQUIRED", f"{p}.safety_class_rationale",
                        "record why this safety class was assigned")
                need(BASE_DEVICE + CLASS_EXTRA[cls], ev, f"{p}.evidence", f"device software class {cls}")
            need(["usability_file"], ev, f"{p}.evidence", "usability engineering file")
        gxp_roles = {"production_or_quality_system_software", "laboratory_or_study_data_system"}
        if gxp_roles & set(roles):
            need(GXP_BASE, ev, f"{p}.evidence", "validated computerised system")
        if system.get("glp_study_data") == "yes":
            need(GLP_EXTRA, ev, f"{p}.evidence", "GLP study data")
        if system.get("records_regulated") == "yes":
            need(PART11_BASE, p11, f"{p}.part11_controls", "regulated electronic records")
        if system.get("electronic_signatures") == "yes":
            # Signatures are checked on their own: a system that declares signatures is
            # never passed because it did not also declare regulated records.
            need(PART11_SIGNATURE, p11, f"{p}.part11_controls", "electronic signatures")
            if system.get("records_regulated") == "no":
                add("ROLE_CONFLICT", f"{p}.electronic_signatures",
                    "signatures declared with records_regulated no; signed records are records, "
                    "so confirm records_regulated (fail closed: use yes when unsure)")
    return findings, {"systems": len(systems)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=DISCLAIMER)
    parser.add_argument("input", help="register JSON file")
    parser.add_argument("--compact", action="store_true", help="emit compact JSON")
    args = parser.parse_args()
    try:
        findings, metrics = validate(load(args.input))
    except InputError:
        raise
    except Exception as exc:  # malformed shape: input refused (exit 2), never the gaps code
        raise InputError(f"unexpected input shape: {type(exc).__name__}") from exc
    findings.sort(key=lambda f: (f["path"], f["code"], f["message"]))
    report = {
        "tool": "check_software_register",
        "disclaimer": DISCLAIMER,
        "findings": findings,
        "metrics": metrics,
        "result": "gaps-found" if findings else "complete-for-human-review",
    }
    text = json.dumps(report, indent=None if args.compact else 2, sort_keys=True, ensure_ascii=False,
                      allow_nan=False)
    sys.stdout.write(text + "\n")
    return EXIT_FINDINGS if findings else EXIT_OK


if __name__ == "__main__":
    try:
        code = main()
    except InputError as exc:
        print(f"INPUT_ERROR: {exc}", file=sys.stderr)
        code = EXIT_INPUT
    raise SystemExit(code)

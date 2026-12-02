#!/usr/bin/env python3
"""Check a simulated-panel findings file against the manuscript text it cites.

Made by the Baranzini Lab (Wanjun Gu, UCSF).

Local and offline. It reads a findings JSON file (the panel finding contract in
references/panel-and-re-review.md) and the plain-text manuscript, then:

* checks the contract: a simulated label, unique ids, severity that follows decision impact,
  a checkable source for any field-norm severity, dated missing-reference findings, typed anchors;
* grades every quote anchor with the quote matcher of the claim-evidence-integrity skill
  (_quote_match.py), loaded from a folder the person names.

The report names finding ids, anchor positions and grades. It never prints a quote, a title or any
manuscript text, because both inputs may be confidential.

Exit codes: 0 all checks passed, 1 a finding needs attention, 2 a usage or input error.
Run as: python3 -I <skill folder>/scripts/check_finding_anchors.py FINDINGS.json MANUSCRIPT.txt \
        --quote-match-dir <installed claim-evidence-integrity folder>/scripts
"""

from __future__ import annotations

import argparse
import datetime
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

MAX_BYTES = 4 * 1024 * 1024
MAX_FINDINGS = 500
MAX_ANCHORS = 10
SCHEMA = "panel-findings/1"
SEVERITIES = ("critical", "major", "minor")
BASES = ("decision_impact", "field_norm")
KINDS = ("evidence", "missing_reference", "question", "other")
ANCHOR_TYPES = ("quote", "table", "figure", "equation", "supplement", "not_reported")
IMPACT_FOR_SEVERITY = {
    "critical": {"invalidates_central_claim"},
    "major": {"limits_central_claim"},
    "minor": {"limits_secondary_claim", "local_fix"},
}
ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9._:-]{0,63}$")
VERIFIED = ("EXACT", "INTERLEAVED")


class InputError(ValueError):
    pass


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise InputError(f"JSON object contains a duplicate key: {key}")
        out[key] = value
    return out


def _safe_file(raw: str, suffixes: tuple[str, ...]) -> Path:
    path = Path(raw)
    if path.is_symlink():
        raise InputError(f"symlink inputs are not allowed: {path.name}")
    try:
        resolved = path.resolve(strict=True)
    except FileNotFoundError as exc:
        raise InputError(f"input file does not exist: {path.name}") from exc
    if not resolved.is_file():
        raise InputError(f"input is not a regular file: {path.name}")
    if resolved.suffix.lower() not in suffixes:
        raise InputError(f"expected one of {list(suffixes)}: {path.name}")
    if resolved.stat().st_size > MAX_BYTES:
        raise InputError(f"input is larger than {MAX_BYTES} bytes: {path.name}")
    return resolved


def read_text(raw: str, suffixes: tuple[str, ...]) -> str:
    path = _safe_file(raw, suffixes)
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise InputError(f"input must be UTF-8: {path.name}") from exc
    if "\x00" in text:
        raise InputError(f"input contains a NUL byte: {path.name}")
    return text


def load_matcher(raw_dir: str):
    """Load _quote_match.py from an absolute folder, without touching sys.path."""
    folder = Path(raw_dir)
    if not folder.is_absolute():
        raise InputError("--quote-match-dir must be an absolute path")
    if folder.is_symlink() or not folder.is_dir():
        raise InputError("--quote-match-dir must be a real folder, not a link")
    module_path = folder / "_quote_match.py"
    if module_path.is_symlink() or not module_path.is_file():
        raise InputError("_quote_match.py was not found as a regular file in --quote-match-dir")
    spec = importlib.util.spec_from_file_location("_panel_quote_match", module_path)
    if spec is None or spec.loader is None:
        raise InputError("_quote_match.py could not be loaded")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:  # fail closed on any import problem, never echo its text
        raise InputError(f"_quote_match.py failed to load ({type(exc).__name__})") from exc
    if not callable(getattr(module, "match_quality", None)):
        raise InputError("_quote_match.py has no match_quality function")
    return module.match_quality


def _is_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def check_contract(doc: Any) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Return (findings that are well formed enough to grade, contract issues)."""
    issues: list[dict[str, str]] = []

    def add(rule: str, where: str) -> None:
        issues.append({"rule": rule, "where": where})

    if not isinstance(doc, dict):
        raise InputError("the findings file must be a JSON object")
    if doc.get("schema") != SCHEMA:
        add("SCHEMA", "top level")
    if doc.get("simulated") is not True:
        add("NOT_LABELLED_SIMULATED", "top level")
    version = doc.get("manuscript_version")
    if not isinstance(version, str) or not version.strip():
        add("MANUSCRIPT_VERSION_MISSING", "top level")
    findings = doc.get("findings")
    if not isinstance(findings, list):
        raise InputError("findings must be a list (an empty list is allowed; there is no quota)")
    if len(findings) > MAX_FINDINGS:
        raise InputError(f"more than {MAX_FINDINGS} findings")
    gradable: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, finding in enumerate(findings):
        label = f"finding #{index + 1}"
        if not isinstance(finding, dict):
            add("FINDING_NOT_OBJECT", label)
            continue
        fid = finding.get("id")
        if not isinstance(fid, str) or not ID_RE.match(fid):
            add("ID_INVALID", label)
            fid = None
        elif fid in seen:
            add("ID_DUPLICATE", fid)
        else:
            seen.add(fid)
        where = fid or label
        severity = finding.get("severity")
        basis = finding.get("severity_basis")
        impact = finding.get("decision_impact")
        kind = finding.get("kind")
        if severity not in SEVERITIES:
            add("SEVERITY_INVALID", where)
        if basis not in BASES:
            add("SEVERITY_BASIS_INVALID", where)
        if kind not in KINDS:
            add("KIND_INVALID", where)
        if severity in SEVERITIES and basis == "decision_impact":
            if not isinstance(impact, str) or impact not in IMPACT_FOR_SEVERITY[severity]:
                add("SEVERITY_DOES_NOT_FOLLOW_DECISION_IMPACT", where)
        if basis == "field_norm":
            source = finding.get("field_norm_source")
            if not isinstance(source, str) or not source.strip():
                add("FIELD_NORM_WITHOUT_SOURCE_DOWNGRADE", where)
            if severity == "critical":
                add("FIELD_NORM_CANNOT_BE_CRITICAL", where)
        if kind == "missing_reference":
            if severity == "critical":
                add("MISSING_REFERENCE_CANNOT_BE_CRITICAL", where)
            check = finding.get("reference_check")
            ok = (
                isinstance(check, dict)
                and isinstance(check.get("manuscript_version"), str)
                and check.get("manuscript_version") == version
                and _is_date(check.get("checked_on"))
            )
            if not ok:
                add("MISSING_REFERENCE_NOT_DATED_TO_VERSION", where)
        anchors = finding.get("anchors")
        if not isinstance(anchors, list) or not 1 <= len(anchors) <= MAX_ANCHORS:
            add("ANCHORS_MISSING_OR_TOO_MANY", where)
            anchors = []
        clean_anchors: list[dict[str, Any]] = []
        for a_index, anchor in enumerate(anchors):
            a_where = f"{where} anchor {a_index + 1}"
            if not isinstance(anchor, dict) or anchor.get("type") not in ANCHOR_TYPES:
                add("ANCHOR_TYPE_INVALID", a_where)
                continue
            loc = anchor.get("location")
            if not isinstance(loc, str) or not loc.strip() or len(loc) > 200:
                add("ANCHOR_LOCATION_MISSING", a_where)
            if anchor["type"] == "quote":
                quote = anchor.get("quote")
                if not isinstance(quote, str) or len(quote.split()) < 4 or len(quote) > 1000:
                    add("QUOTE_TOO_SHORT_OR_LONG", a_where)
                    continue
                clean_anchors.append((a_index + 1, anchor))
            elif "quote" in anchor:
                add("QUOTE_ON_NON_QUOTE_ANCHOR", a_where)
        finding_copy = dict(finding)
        finding_copy["_id"] = where
        finding_copy["_quote_anchors"] = clean_anchors
        gradable.append(finding_copy)
    return gradable, issues


def grade(findings: list[dict[str, Any]], manuscript: str, match_quality) -> list[dict[str, Any]]:
    rows = []
    for finding in findings:
        grades = []
        for position, anchor in finding["_quote_anchors"]:
            result = match_quality(anchor["quote"], manuscript)
            grades.append({"anchor": position, "grade": result.get("grade", "ABSENT")})
        rows.append({"id": finding["_id"], "quote_anchors": grades})
    return rows


def build_report(doc: Any, manuscript: str, match_quality) -> dict[str, Any]:
    findings, issues = check_contract(doc)
    rows = grade(findings, manuscript, match_quality)
    counts = {"EXACT": 0, "INTERLEAVED": 0, "PARTIAL": 0, "ABSENT": 0}
    needs_attention = bool(issues)
    for row in rows:
        row_status = "ok"
        for g in row["quote_anchors"]:
            counts[g["grade"]] = counts.get(g["grade"], 0) + 1
            if g["grade"] not in VERIFIED:
                row_status = "unresolved" if g["grade"] == "PARTIAL" else "quote_absent"
        row["status"] = row_status
        if row_status != "ok":
            needs_attention = True
    return {
        "status": "NEEDS_ATTENTION" if needs_attention else "ALL_CHECKS_PASSED",
        "findings": len(rows),
        "quote_grades": counts,
        "contract_issues": issues,
        "rows": rows,
        "note": "PARTIAL is unresolved and needs a human look; ABSENT means the quote is not in the manuscript text.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("findings", help="findings JSON (panel-findings/1)")
    parser.add_argument("manuscript", help="manuscript as UTF-8 plain text or Markdown")
    parser.add_argument(
        "--quote-match-dir",
        required=True,
        help="absolute path of the installed claim-evidence-integrity scripts folder",
    )
    args = parser.parse_args(argv)
    try:
        match_quality = load_matcher(args.quote_match_dir)
        findings_text = read_text(args.findings, (".json",))
        try:
            doc = json.loads(findings_text, object_pairs_hook=_no_duplicates)
        except json.JSONDecodeError as exc:
            raise InputError(f"invalid JSON at line {exc.lineno}, column {exc.colno}") from exc
        manuscript = read_text(args.manuscript, (".txt", ".md"))
        report = build_report(doc, manuscript, match_quality)
    except InputError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False))
    return 0 if report["status"] == "ALL_CHECKS_PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())

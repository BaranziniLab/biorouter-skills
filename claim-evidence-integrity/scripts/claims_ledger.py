#!/usr/bin/env python3
"""Check a claims ledger against the rules of claim-evidence-integrity. Offline, stdlib only.

A ledger is a TSV (or a JSON list of objects) with one row per claim-and-source pair. The
checker never decides whether a source supports a claim. It decides whether a recorded
verdict is allowed to stand, and it writes proposals, never edits.

Columns (a missing required column is a failure, not a default):
  claim_id          short id, unique per claim and source
  claim_public      the claim restated in public words: no unpublished data, no patient or
                    participant detail, no internal names. This is the only claim text a
                    checker subagent or a lookup ever sees.
  ref_id            the reference's id in qc/reference_audit.json
  coverage          full_text | sections | abstract_only | title_only | unknown
  locator           section, page, table or figure where the evidence sits
  quote             a short verbatim passage from the source (optional; see --sources)
  source_file       file under --project-root that holds the source text (optional)
  verdict           supports | partly_supports | does_not_support | contradicts | cannot_tell
  version_read      preprint | accepted | published | unknown (optional)
  version_cited     preprint | accepted | published | unknown (optional)
  checker           self | independent
  fabricated_call   yes when a person is calling the reference fabricated (optional)
  link_failed       yes | no   (needed for a fabricated_call)
  search_failed     yes | no   (an independent search also found nothing; needed for a fabricated_call)

Rules enforced:
  1. supports needs full_text or sections coverage and a locator.
  2. A quote, when given with a source_file, must appear in that file (whitespace and case
     folded). Files are read only under --project-root; a path that leaves it is refused.
  3. A source whose audit status is RETRACTED, EXPRESSION_OF_CONCERN, FABRICATED or MISMATCH
     cannot back supports or partly_supports. A CORRECTED one needs a note that the correction
     was read.
  4. A reference absent from the audit, or one whose retraction check was not_run, no_coverage
     or check_failed, is reported: the status is unknown, not clear.
  5. version_read different from version_cited stops supports until a person records why.
  6. A fabricated call needs BOTH link_failed=yes and search_failed=yes.
  7. A claim_public that contains a long digit run, an email address, a path or a date of birth
     pattern is held for a person to read before any lookup.

The audit is required: pass --audit, or --no-audit to say on purpose that none exists. Without
either the check fails (exit 2). With --no-audit every row that claims support is held, because
rules 3 and 4 could not run.

Exit 0 when every row stands with nothing held, 1 when any row is lowered, blocked or held for a
person, or a claim id repeats, 2 when the check itself failed: an unreadable or malformed ledger
or audit, a missing required column or value, an unknown verdict or coverage word, or neither
--audit nor --no-audit given (a "check failed" notice, never a pass).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _integrity as integ  # noqa: E402

REQUIRED = ("claim_id", "claim_public", "ref_id", "coverage", "verdict", "checker")
VERDICTS = {"supports", "partly_supports", "does_not_support", "contradicts", "cannot_tell"}
COVERAGES = {"full_text", "sections", "abstract_only", "title_only", "unknown"}
BLOCKED_STATUSES = {"RETRACTED", "EXPRESSION_OF_CONCERN", "FABRICATED", "MISMATCH"}
_PRIVATE_PATTERNS = (
    (re.compile(r"\b\d{6,}\b"), "a run of six or more digits"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "an email address"),
    (re.compile(r"(?:/Users/|/home/|[A-Za-z]:\\)"), "a file path"),
    (re.compile(r"\b(?:dob|date of birth|mrn|ssn)\b", re.I), "a personal identifier word"),
)


def fold(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def load_rows(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
            raise ValueError("a JSON ledger is a list of objects")
        return data
    lines = text.splitlines()
    if not lines:
        raise ValueError("the ledger is empty")
    dialect = csv.excel_tab if "\t" in lines[0] else csv.excel
    return list(csv.DictReader(lines, dialect=dialect))


def read_source(root: Path, name: str) -> str | None:
    target = (root / name).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        return None
    if not target.is_file() or target.stat().st_size > 20_000_000:
        return None
    return target.read_text(encoding="utf-8", errors="replace")


def yes(v: object) -> bool:
    return str(v or "").strip().lower() in ("yes", "y", "true", "1")


def check_row(row: dict, audit: dict[str, dict] | None, root: Path) -> dict:
    out = {"claim_id": (row.get("claim_id") or "").strip(), "ref_id": (row.get("ref_id") or "").strip(),
           "recorded_verdict": (row.get("verdict") or "").strip(), "problems": [], "holds": []}
    missing = [c for c in REQUIRED if not (str(row.get(c) or "").strip())]
    if missing:
        out["problems"].append("missing required value(s): " + ", ".join(missing))
        out["allowed_verdict"] = "cannot_tell"
        return out

    verdict, reasons = integ.cap_verdict(out["recorded_verdict"], row.get("coverage") or "", row.get("locator") or "")
    out["problems"] += reasons

    quote, sfile = (row.get("quote") or "").strip(), (row.get("source_file") or "").strip()
    if quote and sfile:
        body = read_source(root, sfile)
        if body is None:
            out["problems"].append(f"source_file {sfile!r} is outside the project root or unreadable; quote not checked")
            verdict = "cannot_tell" if verdict == "supports" else verdict
        elif fold(quote) not in fold(body):
            out["problems"].append("the quote does not appear in the source file; it may be paraphrased or invented")
            verdict = "cannot_tell" if verdict in ("supports", "partly_supports") else verdict
    elif verdict == "supports" and not quote:
        out["holds"].append("supports without a quote: another person cannot find the passage by text")

    vr, vc = (row.get("version_read") or "").strip().lower(), (row.get("version_cited") or "").strip().lower()
    if vr and vc and vr != vc and "unknown" not in (vr, vc):
        out["problems"].append(f"version read ({vr}) differs from version cited ({vc}); record why they agree before supports")
        if verdict == "supports":
            verdict = "cannot_tell"

    if audit is None and verdict in ("supports", "partly_supports"):
        out["holds"].append("no audit was given; retraction and correction status was not checked")
    if audit is not None:
        rec = audit.get(out["ref_id"])
        if rec is None:
            out["problems"].append("the reference is not in the audit; rerun verify_refs.py on the current list")
            if verdict in ("supports", "partly_supports"):
                verdict = "cannot_tell"
        else:
            status = rec.get("status")
            if status in BLOCKED_STATUSES and verdict in ("supports", "partly_supports"):
                out["problems"].append(f"the reference is {status} in the audit; it cannot back a claim")
                verdict = "cannot_tell"
            if status == "CORRECTED" and verdict in ("supports", "partly_supports") and "correct" not in (row.get("note") or "").lower():
                out["holds"].append("the reference has a correction notice; note that the corrected text was read")
            ic = rec.get("integrity_check", "not_run")
            if ic in ("not_run", "no_coverage", "check_failed"):
                out["holds"].append(f"retraction and correction status is unknown (integrity_check={ic}); not a clearance")

    if yes(row.get("fabricated_call")) and not (yes(row.get("link_failed")) and yes(row.get("search_failed"))):
        out["problems"].append("a fabricated call needs the link to fail AND an independent search to find nothing; "
                               "otherwise call it unverified")

    for pat, what in _PRIVATE_PATTERNS:
        if pat.search(row.get("claim_public") or ""):
            out["holds"].append(f"claim_public contains {what}; a person reads it before any lookup")
    out["allowed_verdict"] = verdict
    return out


def schema_errors(rows: list[dict]) -> list[str]:
    """Reasons the ledger cannot be checked at all. Any of them makes the whole check fail."""
    errs: list[str] = []
    if not rows:
        errs.append("the ledger has no rows")
    for n, row in enumerate(rows, 1):
        missing = [c for c in REQUIRED if not str(row.get(c) or "").strip()]
        if missing:
            errs.append(f"row {n}: missing required value(s): {', '.join(missing)}")
        v = str(row.get("verdict") or "").strip()
        if v and v not in VERDICTS:
            errs.append(f"row {n}: unknown verdict {v!r}")
        c = str(row.get("coverage") or "").strip()
        if c and c not in COVERAGES:
            errs.append(f"row {n}: unknown coverage {c!r}")
    return errs


def run(ledger: Path, audit_path: Path | None, root: Path) -> tuple[dict, int]:
    rows = load_rows(ledger)
    errs = schema_errors(rows)
    if errs:
        raise ValueError("; ".join(errs[:10]) + (f" (and {len(errs) - 10} more)" if len(errs) > 10 else ""))
    audit = None
    if audit_path is not None:
        data = json.loads(audit_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("records"), list) \
                or not all(isinstance(r, dict) for r in data["records"]):
            raise ValueError("the audit must be an object with a list of record objects under 'records'")
        audit = {str(r.get("ref_id", "")).strip(): r for r in data["records"]}
    results = [check_row(r, audit, root) for r in rows]
    ids = [r["claim_id"] for r in results if r["claim_id"]]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    lowered = [r for r in results if r["allowed_verdict"] != r["recorded_verdict"] or r["problems"]]
    report = {
        "rows": len(results),
        "duplicate_claim_ids": dup,
        "rows_lowered_or_blocked": len(lowered),
        "rows_held_for_a_person": sum(1 for r in results if r["holds"]),
        "results": results,
        "proposals_only": "this report proposes verdicts; it never edits the manuscript or the ledger",
    }
    report["audit_checked"] = audit is not None
    held = report["rows_held_for_a_person"]
    return report, (1 if (lowered or dup or held) else 0)


def main() -> int:
    ap = argparse.ArgumentParser(description="Check a claims ledger against the integrity rules.")
    ap.add_argument("ledger", help="ledger .tsv, .csv or .json")
    ap.add_argument("--audit", help="qc/reference_audit.json from verify_refs.py")
    ap.add_argument("--no-audit", action="store_true",
                    help="run without an audit; every row that claims support is then held (exit 1)")
    ap.add_argument("--project-root", default=".", help="source_file paths are read only under this folder")
    ap.add_argument("--out", help="write the report here (default qc/claims_ledger_check.json under the root)")
    args = ap.parse_args()
    root = Path(args.project_root).resolve()
    if bool(args.audit) == bool(args.no_audit):
        print("CHECK FAILED: pass exactly one of --audit FILE or --no-audit; without an audit the "
              "retraction and status rules cannot run", file=sys.stderr)
        return 2
    try:
        report, code = run(Path(args.ledger).resolve(), Path(args.audit).resolve() if args.audit else None, root)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, csv.Error) as err:
        print(f"CHECK FAILED: cannot read the ledger or the audit: {err}", file=sys.stderr)
        return 2
    out = Path(args.out) if args.out else root / "qc" / "claims_ledger_check.json"
    try:
        out.resolve().relative_to(root)
    except ValueError:
        print("CHECK FAILED: --out is outside the project root", file=sys.stderr)
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("rows", "rows_lowered_or_blocked", "rows_held_for_a_person",
                                              "duplicate_claim_ids", "audit_checked")}, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())

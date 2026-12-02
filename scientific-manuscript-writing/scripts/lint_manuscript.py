"""Lint manuscript Markdown for placeholders, language risks, and sensitive content."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import re
from dataclasses import dataclass, field
from typing import Any

import sys
from pathlib import Path

# Run as `python3 -I`, which leaves this folder off sys.path: import the
# bundled helpers from the script's own folder, never the working folder,
# and write no bytecode cache into the installed skill.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import (  # noqa: E402
    InputError,
    Issue,
    emit_report,
    issue,
    read_json,
    read_text,
    require_list,
    require_object,
    run,
)

TOOL = "lint_manuscript"
PLACEHOLDER_PATTERNS = (
    re.compile(r"\[\[\s*TODO\b", re.IGNORECASE),
    re.compile(r"\b(?:TODO|TBD|TK)\b", re.IGNORECASE),
    re.compile(r"\[\s*(?:insert|add|describe|replace)[^\]]*\]", re.IGNORECASE),
    re.compile(r"\blorem ipsum\b", re.IGNORECASE),
    re.compile(r"\bX{4,}\b"),
)
SENSITIVE_PATTERNS = (
    re.compile(r"\b(?:MRN|medical record number)\s*[:#]", re.IGNORECASE),
    re.compile(r"\b(?:SSN|social security number)\s*[:#]", re.IGNORECASE),
    re.compile(r"\b(?:DOB|date of birth)\s*[:#]", re.IGNORECASE),
    re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    re.compile(
        r"\b(?:PHI|protected health information|patient name|participant name)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\b(?:confidential|proprietary|trade secret)\b", re.IGNORECASE),
    re.compile(
        r"\b(?:peer[- ]review material|unpublished manuscript)\b", re.IGNORECASE
    ),
)
DECLARATION_RE = re.compile(
    r"\b(?:ethics (?:approval|committee)|IRB|informed consent|funded by|"
    r"conflict[s]? of interest|data (?:are|is) available|code (?:is|are) available)\b",
    re.IGNORECASE,
)
OVERSTATEMENT_RE = re.compile(
    r"\b(?:proves?|definitively|guarantees?|no limitations|universally|"
    r"highly significant|no effect)\b",
    re.IGNORECASE,
)
CAUSAL_RE = re.compile(
    r"\b(?:causes?|caused|proves?|demonstrates? that)\b", re.IGNORECASE
)
CLAIM_MARKER_RE = re.compile(r"\[claim:C[0-9]{3,8}\]")
CLAIM_ID_MARKER_RE = re.compile(r"\[claim:(C[0-9]{3,8})\]")
EVIDENCE_MARKER_RE = re.compile(r"(?:\[evidence:E[0-9]|\[@E[0-9])")
EVIDENCE_ID_MARKER_RE = re.compile(
    r"\[evidence:((?:E[0-9]{3,8})(?:\s*,\s*E[0-9]{3,8})*)\]|\[@(E[0-9]{3,8})\]"
)
LEDGER_ID_RE = re.compile(r"^(C[0-9]{3,8})[a-z]?$")
EVIDENCE_ID_RE = re.compile(r"^E[0-9]{3,8}$")
NUMERIC_RE = re.compile(r"(?<![A-Za-z])(?:[<>]=?\s*)?[0-9]+(?:\.[0-9]+)?%?")
OBSERVATIONAL_DESIGNS = {
    "observational",
    "cohort",
    "case_control",
    "cross_sectional",
    "routinely_collected_health_data",
}


def load_manifest(path: str | None) -> tuple[dict[str, Any] | None, list[Issue]]:
    if path is None:
        return None, [
            issue(
                "warning",
                "CONFIDENTIALITY_GATE_NOT_CHECKED",
                location="manifest",
            )
        ]
    data = require_object(read_json(path), "manuscript_manifest")
    issues: list[Issue] = []
    review = require_object(
        data.get("confidentiality_review"), "confidentiality_review"
    )
    if review.get("completed") is not True:
        issues.append(
            issue("error", "CONFIDENTIALITY_REVIEW_INCOMPLETE", location="manifest")
        )
    if review.get("policy_checked") is not True:
        issues.append(issue("error", "POLICY_REVIEW_INCOMPLETE", location="manifest"))
    return data, issues


def lint_text(text: str, manifest: dict[str, Any] | None) -> list[Issue]:
    issues: list[Issue] = []
    study_design = str((manifest or {}).get("study_design", "")).casefold()
    submission_ready = (manifest or {}).get("submission_ready") is True
    in_fence = False
    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        location = f"line:{line_number}"
        for pattern in PLACEHOLDER_PATTERNS:
            if pattern.search(line):
                issues.append(
                    issue("error", "UNRESOLVED_PLACEHOLDER", location=location)
                )
                break
        for pattern in SENSITIVE_PATTERNS:
            if pattern.search(line):
                issues.append(
                    issue("warning", "POTENTIAL_RESTRICTED_CONTENT", location=location)
                )
                break
        if DECLARATION_RE.search(line) and not (
            CLAIM_MARKER_RE.search(line) and EVIDENCE_MARKER_RE.search(line)
        ):
            issues.append(
                issue(
                    "error", "DECLARATION_WITHOUT_EVIDENCE_MARKERS", location=location
                )
            )
        if OVERSTATEMENT_RE.search(line):
            issues.append(
                issue("warning", "POTENTIAL_OVERSTATEMENT", location=location)
            )
        if study_design in OBSERVATIONAL_DESIGNS and CAUSAL_RE.search(line):
            issues.append(
                issue(
                    "warning",
                    "CAUSAL_LANGUAGE_FOR_OBSERVATIONAL_DESIGN",
                    location=location,
                )
            )
        if submission_ready and "NOT FOR SUBMISSION" in line.upper():
            issues.append(
                issue("error", "DRAFT_BANNER_ON_READY_MANUSCRIPT", location=location)
            )
    if not text.strip():
        issues.append(issue("error", "EMPTY_MANUSCRIPT", location="document"))
    return issues


@dataclass
class LedgerClaim:
    evidence_ids: set[str] = field(default_factory=set)
    text_digests: set[str] = field(default_factory=set)


def claim_text_sha256(line: str) -> str:
    unmarked = EVIDENCE_ID_MARKER_RE.sub("", CLAIM_ID_MARKER_RE.sub("", line))
    normalized = " ".join(unmarked.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def load_ledger(path: str) -> dict[str, LedgerClaim]:
    """Group the per-source ledger rows (C001, C001b, etc.) by claim marker."""
    text = read_text(path, {".tsv", ".csv"})
    delimiter = "\t" if path.lower().endswith(".tsv") else ","
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
    fields = reader.fieldnames or []
    if "claim_id" not in fields or "ref_id" not in fields:
        raise InputError("ledger needs claim_id and ref_id columns")
    claims: dict[str, LedgerClaim] = {}
    for row in reader:
        match = LEDGER_ID_RE.fullmatch((row.get("claim_id") or "").strip())
        if match is None:
            raise InputError("ledger claim_id must look like C001 or C001b")
        claim = claims.setdefault(match.group(1), LedgerClaim())
        claim.evidence_ids.add((row.get("ref_id") or "").strip())
        claim.text_digests.add((row.get("claim_text_sha256") or "").strip())
    return claims


def load_source_ids(path: str) -> dict[str, bool]:
    data = require_object(read_json(path), "source_manifest")
    sources: dict[str, bool] = {}
    for raw in require_list(data.get("sources"), "sources"):
        source = require_object(raw, "source")
        evidence_id = source.get("evidence_id")
        if not isinstance(evidence_id, str) or not EVIDENCE_ID_RE.fullmatch(evidence_id):
            raise InputError("source manifest contains an invalid evidence_id")
        verification = require_object(source.get("verification"), "verification")
        sources[evidence_id] = (
            verification.get("status") == "verified"
            and verification.get("source_opened") is True
        )
    return sources


def lint_markers(
    text: str,
    ledger: dict[str, LedgerClaim] | None,
    sources: dict[str, bool] | None,
) -> list[Issue]:
    """Check claim and evidence markers against the ledger and source manifest."""
    issues: list[Issue] = []
    in_fence = False
    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence or not stripped or stripped.startswith(("#", "<!--")):
            continue
        location = f"line:{line_number}"
        claim_ids = CLAIM_ID_MARKER_RE.findall(line)
        if len(claim_ids) > 1:
            issues.append(issue("error", "MULTIPLE_CLAIMS_ON_LINE", location=location))
        line_evidence: set[str] = set()
        for group, single in EVIDENCE_ID_MARKER_RE.findall(line):
            line_evidence.update(
                part.strip() for part in (group or single).split(",") if part.strip()
            )
        if sources is not None:
            for evidence_id in sorted(line_evidence):
                if evidence_id not in sources:
                    issues.append(
                        issue("error", "UNKNOWN_CITATION_MARKER", location=location, item_id=evidence_id)
                    )
                elif not sources[evidence_id]:
                    issues.append(
                        issue("error", "UNVERIFIED_CITATION_MARKER", location=location, item_id=evidence_id)
                    )
        if ledger is not None:
            for claim_id in claim_ids:
                claim = ledger.get(claim_id)
                if claim is None:
                    issues.append(
                        issue("error", "UNKNOWN_CLAIM_MARKER", location=location, item_id=claim_id)
                    )
                    continue
                if claim.text_digests != {claim_text_sha256(line)}:
                    issues.append(
                        issue(
                            "error",
                            "CLAIM_TEXT_REVERIFICATION_REQUIRED",
                            location=location,
                            item_id=claim_id,
                        )
                    )
                if not claim.evidence_ids.issubset(line_evidence):
                    issues.append(
                        issue(
                            "error",
                            "CLAIM_MARKER_MISSING_EVIDENCE_MARKER",
                            location=location,
                            item_id=claim_id,
                        )
                    )
            if NUMERIC_RE.search(line) and not claim_ids:
                issues.append(issue("error", "UNTAGGED_NUMERIC_CONTENT", location=location))
    return issues


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Lint local Markdown without echoing source text. Flags unresolved "
            "placeholders, risky declarations, possible sensitive content, and "
            "language that needs human review."
        )
    )
    parser.add_argument("manuscript", help="UTF-8 Markdown manuscript")
    parser.add_argument(
        "--manifest",
        help="optional UTF-8 JSON manuscript manifest with confidentiality gates",
    )
    parser.add_argument(
        "--ledger",
        help=(
            "claims ledger (.tsv or .csv) from claim-evidence-integrity; checks "
            "[claim:C...] markers and text digests and flags untagged numeric lines"
        ),
    )
    parser.add_argument(
        "--sources",
        help="source_manifest.json; checks [evidence:E...] and [@E...] markers",
    )
    parser.add_argument(
        "--claim-text-sha256",
        type=int,
        metavar="LINE",
        help="print the local digest for one marked line after a human checks its evidence",
    )
    return parser


def cli() -> int:
    parser = build_parser()
    args = parser.parse_args()
    text = read_text(args.manuscript, {".md", ".markdown"})
    if args.claim_text_sha256 is not None:
        if args.manifest or args.ledger or args.sources:
            parser.error("--claim-text-sha256 cannot be combined with lint options")
        lines = text.splitlines()
        if not 1 <= args.claim_text_sha256 <= len(lines):
            raise InputError("claim line number is outside the manuscript")
        line = lines[args.claim_text_sha256 - 1]
        if len(CLAIM_ID_MARKER_RE.findall(line)) != 1:
            raise InputError("the selected line must have exactly one claim marker")
        print(claim_text_sha256(line))
        return 0
    manifest, issues = load_manifest(args.manifest)
    issues.extend(lint_text(text, manifest))
    if args.ledger or args.sources:
        ledger = load_ledger(args.ledger) if args.ledger else None
        sources = load_source_ids(args.sources) if args.sources else None
        issues.extend(lint_markers(text, ledger, sources))
    return emit_report(
        TOOL,
        issues,
        summary={"lines_checked": len(text.splitlines()), "raw_text_echoed": False},
    )


if __name__ == "__main__":
    run(TOOL, cli)

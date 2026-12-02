"""Pure helpers for the integrity checks in claim-evidence-integrity (standard library only).

Nothing in this module touches the network or the file system. It turns records that a
registry already returned (a Crossref work, an OpenAlex work) into verdicts, so every rule
here can be tested on recorded answers.

Written for Biorouter. The retraction and correction states follow Crossref's published
update-type vocabulary and OpenAlex's `is_retracted` flag. The ideas of a read-coverage
level, an independent number check and a claim ledger whose edits are only proposals come
from the sources named in LICENSE-UPSTREAM.
"""

from __future__ import annotations

import re
from typing import Iterable

# --- retraction and correction status ---------------------------------------------------

STATUS_RETRACTED = "RETRACTED"
STATUS_EOC = "EXPRESSION_OF_CONCERN"
STATUS_CORRECTED = "CORRECTED"

# Highest first. A reference carrying several notices takes the first one present.
FLAG_ORDER = (STATUS_RETRACTED, STATUS_EOC, STATUS_CORRECTED)

# Statuses that stop a submission. A correction does not, but it must be read.
BLOCKING_FLAGS = frozenset({STATUS_RETRACTED, STATUS_EOC})

# Crossref update types (https://www.crossref.org/documentation/ metadata for update notices).
# partial_retraction is treated as a concern, not a plain correction, so that it blocks until a
# person has read the notice. new_version and new_edition name a later edition, not a defect.
CROSSREF_TYPE_TO_FLAG = {
    "retraction": STATUS_RETRACTED,
    "withdrawal": STATUS_RETRACTED,
    "removal": STATUS_RETRACTED,
    "expression_of_concern": STATUS_EOC,
    "partial_retraction": STATUS_EOC,
    "correction": STATUS_CORRECTED,
    "corrigendum": STATUS_CORRECTED,
    "erratum": STATUS_CORRECTED,
    "addendum": STATUS_CORRECTED,
    "clarification": STATUS_CORRECTED,
}
CROSSREF_LATER_VERSION_TYPES = frozenset({"new_version", "new_edition"})


def _norm_type(value: object) -> str:
    return re.sub(r"[\s-]+", "_", str(value or "").strip().lower())


def _update_date(entry: dict) -> str:
    parts = ((entry.get("updated") or entry.get("date") or {}).get("date-parts") or [[]])[0]
    return "-".join(f"{int(p):02d}" if i else str(p) for i, p in enumerate(parts) if p)


def crossref_flags(msg: dict) -> list[dict]:
    """Retraction and correction notices a Crossref work record carries.

    `updated-by` on the cited work lists the notices that update it (Retraction Watch records
    are merged into it). `update-to` on the cited record means the cited DOI is itself a
    notice about another work; that is reported as a note, not as a status of the cited work.
    """
    flags: list[dict] = []
    for entry in msg.get("updated-by") or []:
        kind = _norm_type(entry.get("type"))
        flag = CROSSREF_TYPE_TO_FLAG.get(kind)
        if flag is None:
            continue
        flags.append({
            "status": flag,
            "source": "crossref",
            "type": kind,
            "label": entry.get("label") or kind.replace("_", " "),
            "notice_doi": entry.get("DOI") or "",
            "date": _update_date(entry),
            "origin": entry.get("source") or "",
        })
    return flags


def crossref_is_notice(msg: dict) -> list[dict]:
    """Works the cited Crossref record says it updates (it is a notice, not the work)."""
    out = []
    for entry in msg.get("update-to") or []:
        out.append({"type": _norm_type(entry.get("type")), "target_doi": entry.get("DOI") or ""})
    return out


def openalex_flags(work: dict) -> list[dict]:
    """OpenAlex marks a work retracted from Retraction Watch data. It has no correction field."""
    if work.get("is_retracted") is True:
        return [{"status": STATUS_RETRACTED, "source": "openalex", "type": "retraction",
                 "label": "is_retracted", "notice_doi": "", "date": "", "origin": "retraction-watch"}]
    return []


def top_flag(flags: Iterable[dict]) -> str:
    present = {f["status"] for f in flags}
    for status in FLAG_ORDER:
        if status in present:
            return status
    return ""


def dedupe_flags(flags: Iterable[dict]) -> list[dict]:
    seen, out = set(), []
    for f in flags:
        key = (f["status"], f["source"], f.get("notice_doi", ""), f.get("type", ""))
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


def integrity_verdict(flags: list[dict], answered: list[str], failed: list[str]) -> str:
    """One word for the retraction and correction check of one reference.

    `flagged`        a notice was found.
    `check_failed`   a source could not be reached or answered with an error and nothing was
                     found; this is NOT "nothing found" and a gate must treat it as a stop.
    `nothing_found`  at least one source answered and none reported a notice.
    `no_coverage`    no source holds a record of the work (for example a title-only match).
    """
    if flags:
        return "flagged"
    if failed:
        return "check_failed"
    if answered:
        return "nothing_found"
    return "no_coverage"


def integrity_sentence(verdict: str, flags: list[dict], answered: list[str], failed: list[str]) -> str:
    """The sentence to show a person. "Not retracted" is never claimed, only what was checked."""
    if verdict == "flagged":
        parts = []
        for f in flags:
            when = f" {f['date']}" if f.get("date") else ""
            nd = f" (notice {f['notice_doi']})" if f.get("notice_doi") else ""
            parts.append(f"{f['status']} per {f['source']}: {f['label']}{when}{nd}")
        return "; ".join(parts)
    if verdict == "check_failed":
        return ("CHECK FAILED: could not read " + ", ".join(failed)
                + "; retraction and correction status is unknown, not clear")
    if verdict == "nothing_found":
        return "no retraction or correction notice found in " + ", ".join(answered) + " (sources checked; not a clearance)"
    if verdict == "no_coverage":
        return "no source holds a record to check; status unknown"
    return "retraction and correction check not run"


# --- cited version -------------------------------------------------------------------------

def version_status(msg: dict) -> dict:
    """Preprint and published-version facts from a Crossref work record, or {}."""
    out: dict = {}
    is_preprint = msg.get("subtype") == "preprint" or msg.get("type") == "posted-content"
    relation = msg.get("relation") or {}
    if is_preprint:
        out["cited_version"] = "preprint"
        published = [r.get("id") for r in relation.get("is-preprint-of") or [] if r.get("id")]
        if published:
            out["published_version"] = published[0]
    else:
        earlier = [r.get("id") for r in relation.get("has-preprint") or [] if r.get("id")]
        if earlier:
            out["cited_version"] = "published"
            out["preprint_version"] = earlier[0]
    later = [u for u in msg.get("updated-by") or [] if _norm_type(u.get("type")) in CROSSREF_LATER_VERSION_TYPES]
    if later:
        out["later_version_notice"] = later[0].get("DOI") or ""
    return out


def version_sentence(vs: dict) -> str:
    if vs.get("cited_version") == "preprint" and vs.get("published_version"):
        return (f"CITED VERSION: this is a preprint and a published version exists ({vs['published_version']}); "
                "cite the published version, or say the preprint is what was read and check the two agree on the cited point")
    if vs.get("cited_version") == "preprint":
        return "CITED VERSION: preprint with no published version recorded; say so in the text"
    if vs.get("preprint_version"):
        return f"CITED VERSION: published article that also has a preprint ({vs['preprint_version']}); cite the one that was read"
    return ""


# --- read coverage -------------------------------------------------------------------------

# What the checker actually read, from most to least. Only the first two can support a claim.
COVERAGE_LEVELS = ("full_text", "sections", "abstract_only", "title_only", "unknown")
COVERAGE_CAN_SUPPORT = frozenset({"full_text", "sections"})

VERDICTS = ("supports", "partly_supports", "does_not_support", "contradicts", "cannot_tell")


def normalise_coverage(value: str) -> str:
    v = re.sub(r"[\s-]+", "_", (value or "").strip().lower())
    aliases = {"full": "full_text", "fulltext": "full_text", "section": "sections",
               "abstract": "abstract_only", "title": "title_only", "": "unknown"}
    v = aliases.get(v, v)
    return v if v in COVERAGE_LEVELS else "unknown"


def supports_allowed(coverage: str) -> bool:
    return normalise_coverage(coverage) in COVERAGE_CAN_SUPPORT


def cap_verdict(verdict: str, coverage: str, locator: str) -> tuple[str, list[str]]:
    """Return the strongest verdict the reading allows, with the reasons it was lowered.

    An abstract, a title or an unknown reading can show that a claim is consistent with what
    was read; it cannot show that the source supports it. A supports verdict also needs a
    locator (section, page, table or figure) so another person can find the passage.
    """
    reasons: list[str] = []
    v = verdict if verdict in VERDICTS else "cannot_tell"
    if v != verdict:
        reasons.append(f"verdict {verdict!r} is not one of {', '.join(VERDICTS)}; recorded as cannot_tell")
    cov = normalise_coverage(coverage)
    if v == "supports" and cov not in COVERAGE_CAN_SUPPORT:
        reasons.append(f"read coverage is {cov}; abstract-only, title-only and unknown readings never yield supports")
        v = "cannot_tell"
    if v in ("supports", "partly_supports") and not (locator or "").strip():
        reasons.append("no locator (section, page, table or figure) given")
        v = "cannot_tell" if v == "supports" else v
    return v, reasons

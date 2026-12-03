#!/usr/bin/env python3
"""Audit a paper reading note against the format in references/reading-note.md.

Standard library only; reads one Markdown file; no process, no network.

  python3 -I note_audit.py --note paper-note.md [--json]

Exit codes: 0 no errors (warnings may remain), 2 errors, 1 the file could not be read.
It checks form and traceability. It does not check that the science is right.
"""

import argparse
import json
import re
import sys
from pathlib import Path

MODES = ("page-grounded", "structure-grounded", "source-limited")
COVERAGE = ("Full paper", "Partial paper", "Abstract only", "Metadata only")
CONFIDENCE = ("High", "Mixed", "Low")
CONTEXT = ("Paper only", "Targeted external check", "Externally verified")
SCAN = ("clean", "flagged", "incomplete", "not run")
LABELS = ("Paper", "External", "Analysis", "Hypothesis", "User")
SOURCE_LIMITED_OK = ("Abstract", "Metadata", "User-provided excerpt")
MAX_QUOTES = 2
MAX_QUOTE_WORDS = 25
MIN_QUOTE_WORDS = 4

HEADER_FIELDS = {
    "Source coverage": COVERAGE,
    "Locator mode": MODES,
    "Extraction confidence": CONFIDENCE,
    "Source scan": None,
    "Context verification": CONTEXT,
    "Design lens": None,
    "Language": None,
}

REQUIRED_SECTIONS = [
    ("question and answer", r"question and answer"),
    ("design and data", r"design and data"),
    ("results", r"results"),
    ("robustness", r"robustness"),
    ("limitations", r"limitations"),
    ("evidence inventory", r"evidence inventory"),
    ("claim-evidence matrix", r"claim[- ]evidence matrix"),
    ("numbers check", r"numbers check"),
    ("what it supports and what it does not", r"what it supports"),
    ("reproducibility", r"reproducibility"),
    ("not read or not assessable", r"not read or not assessable"),
]

POINTER = re.compile(r"\[(Paper|External|Analysis|Hypothesis|User)\b([^\]]*)\]")
ANY_BRACKET_LABEL = re.compile(r"\[([A-Za-z]+)\s*:")
PAGE_PTR = re.compile(r"\bPDF\s+pp?\.\s*(\d+)(?:\s*[-\u2013]\s*(\d+))?")
LOOSE_PAGE = re.compile(r"(?<![A-Za-z])(?:pp?\.|pages?)\s*\d+", re.IGNORECASE)
QUOTE = re.compile(r"“([^”]{1,600})”|\"([^\"\n]{1,600})\"")
NOVELTY = re.compile(r"\b(novel|first to|first-ever|unprecedented|state[- ]of[- ]the[- ]art|groundbreaking)\b", re.IGNORECASE)
NUMBERY = re.compile(r"\d+\.\d+|\d+\s?%|\bCI\b|\bp\s?[<=>]\s?0?\.\d+|\bn\s?=\s?\d+", re.IGNORECASE)


class Audit:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def error(self, code, line, message):
        self.errors.append({"code": code, "line": line, "message": message})

    def warn(self, code, line, message):
        self.warnings.append({"code": code, "line": line, "message": message})


def strip_code(lines):
    """Blank out fenced code so a fenced example is not audited as the note's own text."""
    out, fenced = [], False
    for ln in lines:
        if ln.strip().startswith("```"):
            fenced = not fenced
            out.append("")
            continue
        out.append("" if fenced else ln)
    return out


def header(audit, lines):
    found = {}
    for i, ln in enumerate(lines, 1):
        m = re.match(r">\s*([A-Za-z ]+?):\s*(.*\S)\s*$", ln)
        if m and m.group(1) in HEADER_FIELDS or (m and m.group(1) == "Pages"):
            found[m.group(1)] = (m.group(2), i)
    for key, allowed in HEADER_FIELDS.items():
        if key not in found:
            audit.error("header-missing", None, f"header line '{key}' is missing")
            continue
        value, i = found[key]
        if allowed and not any(value.startswith(a) for a in allowed):
            audit.error("header-value", i, f"'{key}' must start with one of: {', '.join(allowed)}")
    if key_value(found, "Source scan") and not any(key_value(found, "Source scan").startswith(s) for s in SCAN):
        audit.error("header-value", found["Source scan"][1], f"'Source scan' must start with one of: {', '.join(SCAN)}")
    return found


def key_value(found, key):
    return found[key][0] if key in found else None


def sections(audit, lines):
    heads = [(i, re.sub(r"^#{1,6}\s*(?:\d+[.)]?\s*)?", "", ln).strip().lower()) for i, ln in enumerate(lines, 1) if re.match(r"#{1,6}\s", ln)]
    for name, rx in REQUIRED_SECTIONS:
        if not any(re.search(rx, h) for _, h in heads):
            audit.error("section-missing", None, f"section '{name}' is missing")
    return heads


def locators(audit, lines, mode, pages):
    pointers = 0
    for i, ln in enumerate(lines, 1):
        for m in ANY_BRACKET_LABEL.finditer(ln):
            if m.group(1) not in LABELS:
                audit.error("label-unknown", i, f"unknown label '[{m.group(1)}:' (use {', '.join(LABELS)})")
        for m in POINTER.finditer(ln):
            label, rest = m.group(1), m.group(2).strip()
            if label != "Paper":
                if label == "External" and not rest.lstrip(":").strip():
                    audit.error("external-empty", i, "[External] needs an identifier or URL")
                continue
            pointers += 1
            body = rest.lstrip(":").strip()
            if not body:
                audit.error("paper-pointer-empty", i, "[Paper] needs a locator")
                continue
            if mode == "page-grounded":
                has_page = PAGE_PTR.search(body)
                structural_only = any(body.startswith(s) for s in ("Abstract", "Metadata", "User-provided excerpt"))
                if not has_page and not structural_only:
                    audit.error("locator-no-page", i, f"page-grounded mode needs 'PDF p. N' in [Paper: {body}]")
                if has_page:
                    last = int(has_page.group(2) or has_page.group(1))
                    first = int(has_page.group(1))
                    if first < 1 or (has_page.group(2) and last < first):
                        audit.error("locator-page-range", i, f"page range in [Paper: {body}] is not valid")
                    if pages and last > pages:
                        audit.error("locator-page-range", i, f"page {last} is beyond the {pages} pages the header declares")
                if LOOSE_PAGE.search(PAGE_PTR.sub("", body)):
                    audit.error("locator-loose-page", i, f"use 'PDF p. N', not another page form, in [Paper: {body}]")
            elif mode == "structure-grounded":
                if PAGE_PTR.search(body) or LOOSE_PAGE.search(body):
                    audit.error("locator-page-in-structure-mode", i, f"structure-grounded mode never carries a page number: [Paper: {body}]")
            elif mode == "source-limited":
                if not any(body.startswith(s) for s in SOURCE_LIMITED_OK):
                    audit.error("locator-beyond-source", i, f"source-limited mode allows only {', '.join(SOURCE_LIMITED_OK)}: [Paper: {body}]")
    if pointers == 0:
        audit.error("no-pointers", None, "the note has no [Paper: ...] locator at all")


def quotes(audit, lines):
    n = 0
    for i, ln in enumerate(lines, 1):
        if ln.lstrip().startswith(">"):
            continue
        for m in QUOTE.finditer(ln):
            text = (m.group(1) or m.group(2) or "").strip()
            words = len(text.split())
            if words < MIN_QUOTE_WORDS:
                continue
            n += 1
            if words > MAX_QUOTE_WORDS:
                audit.error("quote-long", i, f"a quotation of {words} words; keep each under {MAX_QUOTE_WORDS + 1}")
    if n > MAX_QUOTES:
        audit.error("quote-count", None, f"{n} quotations; at most {MAX_QUOTES} short ones, paraphrase the rest")


def author_limits(audit, lines, heads):
    """The authors' limitations section must hold no [Analysis]; the concerns section must hold none of theirs."""
    own = next((i for i, h in heads if "limitations stated by the authors" in h), None)
    mine = next((i for i, h in heads if "concerns from this reading" in h), None)
    if own is None:
        audit.error("limits-not-split", None, "no subsection 'Limitations stated by the authors'")
    if mine is None:
        audit.error("limits-not-split", None, "no subsection 'Concerns from this reading'")
    if own is None or mine is None:
        return
    ends = sorted(i for i, _ in heads if i > own)
    own_end = next((i for i in ends), len(lines) + 1)
    for i in range(own, own_end - 1):
        if "[Analysis" in lines[i] or "[Hypothesis" in lines[i]:
            audit.error("limits-mixed", i + 1, "the authors' limitations hold your own analysis; move it to 'Concerns from this reading'")
    ends = sorted(i for i, _ in heads if i > mine)
    mine_end = next((i for i in ends), len(lines) + 1)
    for i in range(mine, mine_end - 1):
        ln = lines[i].strip()
        if ln.startswith(("-", "*")) and "[Analysis" not in ln and "[Hypothesis" not in ln and "[Paper" not in ln and len(ln) > 3:
            audit.warn("concern-unlabelled", i + 1, "a concern without [Analysis], [Hypothesis] or a [Paper] pointer")


def numbers(audit, lines):
    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        if not s or s.startswith("#") or s.startswith(">"):
            continue
        if (s.startswith(("-", "*", "|")) or re.match(r"\d+[.)]\s", s)) and NUMBERY.search(s) and not re.search(r"\[(Paper|External|Analysis|Hypothesis|User)", s):
            if re.fullmatch(r"\|[\s\-:|]+\|?", s):
                continue
            audit.warn("number-unlabelled", i, "a line with a number or interval has no label and locator")
    for i, ln in enumerate(lines, 1):
        if NOVELTY.search(ln) and not re.search(r"\[(External|Hypothesis)", ln) and not re.search(r"\[Paper[^\]]*\]\s*$", ln.strip()):
            if re.search(r"\b(authors?|paper|they)\b.{0,40}\b(claim|state|describe|call)s?\b", ln, re.IGNORECASE):
                continue
            audit.warn("novelty-word", i, "'novel', 'first' or 'state of the art' without an external source; say what the authors claim instead")


def numbers_section(audit, lines, heads):
    idx = next((i for i, h in heads if "numbers check" in h), None)
    if idx is None:
        return
    ends = sorted(i for i, _ in heads if i > idx)
    end = next((i for i in ends), len(lines) + 1)
    body = " ".join(l.strip() for l in lines[idx:end - 1] if l.strip())
    if len(body) < 12:
        audit.error("numbers-empty", idx, "the Numbers check section is empty; list what you recomputed or write 'None recomputed' and why")


def run(text):
    audit = Audit()
    raw = text.splitlines()
    lines = strip_code(raw)
    found = header(audit, lines)
    mode = None
    if "Locator mode" in found:
        v = found["Locator mode"][0]
        mode = next((m for m in MODES if v.startswith(m)), None)
    pages = None
    if "Pages" in found:
        m = re.match(r"\d+", found["Pages"][0])
        pages = int(m.group()) if m else None
        if mode == "page-grounded" and not m:
            audit.error("header-value", found["Pages"][1], "'Pages' must start with a number")
    elif mode == "page-grounded":
        audit.error("header-missing", None, "page-grounded mode needs a 'Pages:' header line")
    cov = found.get("Source coverage", ("", 0))[0]
    if cov.startswith(("Abstract only", "Metadata only")) and mode in ("page-grounded", "structure-grounded"):
        audit.error("mode-vs-coverage", found["Locator mode"][1], f"coverage '{cov.split()[0]} {cov.split()[1]}' allows only source-limited mode")
    heads = sections(audit, lines)
    if mode:
        locators(audit, lines, mode, pages)
    quotes(audit, lines)
    author_limits(audit, lines, heads)
    numbers_section(audit, lines, heads)
    numbers(audit, lines)
    return {"errors": audit.errors, "warnings": audit.warnings, "locator_mode": mode, "ok": not audit.errors}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--note", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        text = Path(args.note).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print(f"note_audit: cannot read the note: {e}", file=sys.stderr)
        return 1
    report = run(text)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for e in report["errors"]:
            print(f"error {e['code']}" + (f" line {e['line']}" if e["line"] else "") + f": {e['message']}")
        for w in report["warnings"]:
            print(f"warning {w['code']}" + (f" line {w['line']}" if w["line"] else "") + f": {w['message']}")
        print("note audit: " + ("no errors" if report["ok"] else f"{len(report['errors'])} error(s)") + f", {len(report['warnings'])} warning(s)")
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())

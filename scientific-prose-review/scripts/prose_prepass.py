#!/usr/bin/env python3
"""Offline pre-pass for scientific-prose-review.

Stdlib only. Reads one text, Markdown or simple LaTeX file and prints a JSON
list of findings. It makes no network request and reads no file except the
one named (relative link targets are only tested for existence, and only
inside the document's own folder).

Checks (choose with --checks, default all):
  acronyms      an acronym used before its definition, or never defined.
                The abstract and the body are separate scopes: each must
                define an acronym for itself.
  readability   Flesch-Kincaid grade per section (a heuristic for trends)
                with the hardest sentences listed.
  structure     manuscript blocks that are absent: methods, data
                availability, funding, competing interests.
  links         relative Markdown links whose target is missing, or that
                point outside the document's folder. Web links are never
                followed.
  dashes        em dashes and spaced double hyphens, for the dash rule.

Adapted from check_doc.py in glebis/claude-skills (whitepaper-audit),
MIT licence, Copyright (c) 2025-2026 Gleb Kalinin, at commit 6ad40256.
Changes for Biorouter: the web link checks are removed; acronyms are judged
per scope (abstract and body) with a biomedical allowlist; the required
blocks are those of a research manuscript; link targets are confined to the
document folder; dash and LaTeX handling are added. See LICENSE-UPSTREAM.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ALL_CHECKS = ("acronyms", "readability", "structure", "links", "dashes")


def finding(check_id, severity, location, evidence, why, fix):
    return {
        "check_id": check_id,
        "severity": severity,
        "location": location,
        "evidence": evidence,
        "why": why,
        "suggested_fix": fix,
    }


# ---------------------------------------------------------------- text prep

FENCE_RE = re.compile(r"^(```|~~~).*?^\1[ \t]*$|^(```|~~~).*\Z", re.S | re.M)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
URL_RE = re.compile(r"https?://[^\s)>\]]+")
LINK_RE = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]*)\)")
TEX_COMMENT_RE = re.compile(r"(?<!\\)%.*$", re.M)
TEX_MATH_RE = re.compile(r"\$\$.*?\$\$|\$[^$\n]+\$", re.S)
CODE_SPAN_RE = re.compile(r"`[^`\n]*`")


def blank_like(match: re.Match) -> str:
    """Replace a span by spaces, keeping newlines, so line numbers hold."""
    return re.sub(r"[^\n]", " ", match.group(0))


def context(text: str, a: int, b: int, width: int = 40) -> str:
    """The words around text[a:b], cut at word boundaries."""
    lo, hi = max(0, a - width), min(len(text), b + width)
    left = text[lo:a].split(" ")
    right = text[b:hi].split(" ")
    if lo > 0 and text[lo - 1] != " ":
        left = left[1:]
    if hi < len(text) and text[hi] != " ":
        right = right[:-1]
    return " ".join((" ".join(left) + text[a:b] + " ".join(right)).split())


def clean(text: str) -> str:
    """Blank out what is not prose: code, comments, math, URLs."""
    text = FENCE_RE.sub(blank_like, text)
    text = COMMENT_RE.sub(blank_like, text)
    text = TEX_COMMENT_RE.sub(blank_like, text)
    text = TEX_MATH_RE.sub(blank_like, text)
    text = CODE_SPAN_RE.sub(blank_like, text)
    text = URL_RE.sub(blank_like, text)
    return text


HEADING_RE = re.compile(
    r"^(?:#{1,6}[ \t]+(?P<md>.+?)[ \t#]*"
    r"|\\(?:sub)*section\*?\{(?P<tex>[^}]*)\}.*"
    r"|(?P<abs>\\begin\{abstract\}))$",
    re.M,
)


def split_sections(text: str):
    """Yield (title, first_line_number, body) for each section.

    Text before the first heading is the section "(preamble)".
    """
    marks = []
    for m in HEADING_RE.finditer(text):
        title = (m.group("md") or m.group("tex") or "abstract").strip()
        marks.append((title, m.start(), m.end()))
    out = []
    first = marks[0][1] if marks else len(text)
    out.append(("(preamble)", 1, text[:first]))
    for i, (title, _s, e) in enumerate(marks):
        stop = marks[i + 1][1] if i + 1 < len(marks) else len(text)
        out.append((title, text.count("\n", 0, e) + 1, text[e:stop]))
    return out


ABSTRACT_TITLE = re.compile(r"^(abstract|summary|synopsis)\b", re.I)
END_TITLE = re.compile(
    r"^(references?|bibliography|works cited|literature cited)\b", re.I
)


def scopes(text: str):
    """Return {'abstract': [(offset_text)], 'body': [...]} as lists of
    (start_offset, text) so findings can report real line numbers."""
    abstract, body = [], []
    marks = [(m.start(), m.end(), (m.group("md") or m.group("tex") or "abstract").strip())
             for m in HEADING_RE.finditer(text)]
    pos = marks[0][0] if marks else len(text)
    if pos > 0:
        body.append((0, text[:pos]))
    mode = "body"
    for i, (s, e, title) in enumerate(marks):
        stop = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        if ABSTRACT_TITLE.match(title):
            mode = "abstract"
        elif END_TITLE.match(title):
            mode = "end"
        else:
            mode = "body"
        if mode == "abstract":
            abstract.append((e, text[e:stop]))
        elif mode == "body":
            body.append((e, text[e:stop]))
    return {"abstract": abstract, "body": body}


# ---------------------------------------------------------------- acronyms

# Terms a biomedical reader knows without a definition. Extend with --allow.
BIOMEDICAL_ALLOWLIST = {
    "DNA", "RNA", "MRNA", "CDNA", "PCR", "QPCR", "ATP", "ADP", "GTP", "NAD",
    "NADH", "MRI", "CT", "PET", "ECG", "EEG", "EMG", "BMI", "HIV", "AIDS",
    "COVID", "SARS", "ICU", "FDA", "NIH", "WHO", "CDC", "IRB", "IACUC", "RCT",
    "PBS", "BSA", "SDS", "PAGE", "ELISA", "HPLC", "NMR", "GWAS", "SNP", "SNV",
    "BLAST", "UK", "US", "USA", "EU", "UCSF", "OR", "CI", "SD", "SE", "SEM",
    "IQR", "AUC", "ROC", "HR", "RR", "DOI", "ID", "AI", "PDF", "URL", "CSV",
    "TSV", "JSON", "HTML", "XML", "CPU", "GPU", "RAM", "GB", "MB", "KB", "TB",
    "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII",
}
# Document-level words that are written in capitals but are not acronyms.
NOT_ACRONYMS = {"NOTE", "TODO", "FIXME", "DRAFT", "FIGURE", "TABLE", "AND",
                "NOT", "THE", "FOR", "ONLY", "NA", "TBD"}

ACRONYM_RE = re.compile(r"(?<![A-Za-z0-9_\-])([A-Z]{2,7})(s?)(?![A-Za-z0-9_])")
TABLE_ROW_RE = re.compile(r"^[ \t]*\|.*$", re.M)


def is_definition(text: str, start: int, end: int) -> bool:
    """The acronym at text[start:end] is being defined here, as
    "full term (ABC)" or "ABC (full term)"."""
    before = text[max(0, start - 1):start]
    after = text[end:end + 1]
    if before == "(" and after in (")", ";", ","):
        # "(ABC)" needs at least two words ahead of it on the same line
        line_start = text.rfind("\n", 0, start) + 1
        words = re.findall(r"[A-Za-z][A-Za-z\-]*", text[line_start:start - 1])
        return len(words) >= 2
    tail = text[end:end + 120]
    m = re.match(r"s?[ \t]*\(([^()\n]{3,100})\)", tail)
    if m and len(re.findall(r"[A-Za-z][A-Za-z\-]*", m.group(1))) >= 2:
        return True
    return False


def acronym_findings(text: str, allow: set[str]) -> list[dict]:
    findings = []
    cleaned = TABLE_ROW_RE.sub(blank_like, clean(text))
    glossary = set()
    gm = re.search(r"^#{1,6}[ \t]+.*(glossar|abbreviation)", cleaned, re.I | re.M)
    if gm:
        for row in TABLE_ROW_RE.findall(text[gm.end():]):
            glossary.update(a for a, _ in ACRONYM_RE.findall(row))
    skip = BIOMEDICAL_ALLOWLIST | NOT_ACRONYMS | {a.upper() for a in allow} | glossary
    for scope_name, parts in scopes(cleaned).items():
        seen: dict[str, tuple[int, bool]] = {}  # acronym -> (offset, defined)
        later_defined: set[str] = set()
        for offset, chunk in parts:
            for m in ACRONYM_RE.finditer(chunk):
                acro = m.group(1)
                if acro in skip:
                    continue
                at = offset + m.start()
                defined = is_definition(cleaned, at, offset + m.end(1))
                if acro not in seen:
                    seen[acro] = (at, defined)
                elif defined and not seen[acro][1]:
                    later_defined.add(acro)
        for acro, (at, defined) in seen.items():
            if defined:
                continue
            line = cleaned.count("\n", 0, at) + 1
            context_text = context(cleaned, at, at + len(acro))
            if acro in later_defined:
                why = (f"{acro} is used before it is defined in the {scope_name}.")
                sev = "MAJOR" if scope_name == "abstract" else "MINOR"
            else:
                why = (f"{acro} is never defined in the {scope_name} and is not "
                       "on the allowlist or in a glossary.")
                sev = "MAJOR" if scope_name == "abstract" else "MINOR"
            findings.append(finding(
                "acronym-undefined", sev, f"line {line} ({scope_name})", context_text,
                why,
                f"Spell it out at first use in the {scope_name}: full term ({acro}). "
                "Or, if readers of the target journal know it, add it to --allow."))
    return findings


# ---------------------------------------------------------------- readability

def syllables(word: str) -> int:
    word = re.sub(r"[^a-z]", "", word.lower())
    if not word:
        return 0
    groups = len(re.findall(r"[aeiouy]+", word))
    if word.endswith("e") and groups > 1 and not word.endswith(("le", "ee")):
        groups -= 1
    return max(1, groups)


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if len(p.split()) >= 3]


def fk_grade(text: str) -> float:
    sents = sentences(text) or [text]
    words = [w for s in sents for w in re.findall(r"[A-Za-z']+", s)]
    if not words:
        return 0.0
    syl = sum(syllables(w) for w in words)
    return 0.39 * (len(words) / len(sents)) + 11.8 * (syl / len(words)) - 15.59


def prose_only(text: str) -> str:
    text = TABLE_ROW_RE.sub(" ", clean(text))
    text = LINK_RE.sub(r"\1", text)
    text = re.sub(r"\\[A-Za-z]+\*?(\[[^\]]*\])?(\{[^}]*\})?", " ", text)
    text = re.sub(r"[*_`>#]+", " ", text)
    return re.sub(r"[ \t]+", " ", text)


def readability_findings(text: str, target: float) -> list[dict]:
    findings = []
    for title, line, body in split_sections(text):
        if END_TITLE.match(title):
            continue
        prose = prose_only(body)
        if len(prose.split()) < 40:
            continue
        grade = fk_grade(prose)
        if grade <= target:
            continue
        hardest = sorted(sentences(prose), key=fk_grade, reverse=True)[:3]
        key = bool(ABSTRACT_TITLE.match(title) or re.match(r"intro", title, re.I))
        sev = "MAJOR" if key and grade > target + 3 else "MINOR"
        findings.append(finding(
            "readability", sev, f"section {title!r} (from line {line})",
            hardest[0][:200] if hardest else prose[:200],
            f"Estimated grade {grade:.1f} is above the target {target:g}. "
            "The score counts syllables and sentence length only; it cannot "
            "tell necessary technical terms from clutter.",
            "Start with the hardest sentences: " + " | ".join(h[:100] for h in hardest)))
    return findings


# ---------------------------------------------------------------- structure

BLOCKS = {
    "methods": r"^(?:#{1,6}[ \t]+|\\(?:sub)*section\*?\{)[^\n]*(methods?|materials|participants|study design|experimental procedures?)",
    "data availability": r"(data (and code )?availability|availability of (data|materials)|code availability)",
    "funding": r"(^|\n)[#*\\ ]*(funding|financial support|grant support|acknowledg(e)?ments?)\b|\bsupported by\b|\bfunded by\b",
    "competing interests": r"(competing interests?|conflicts? of interests?|declaration of interests?|disclosures?)",
}


def structure_findings(text: str) -> list[dict]:
    body = clean(text)
    out = []
    for name, pat in BLOCKS.items():
        if re.search(pat, body, re.I | re.M):
            continue
        out.append(finding(
            "structure", "MINOR", "document", f"no {name} block found",
            f"No {name} block was detected. Journals differ on whether this "
            "sits in the manuscript or in a submission form, so this is "
            "conditional, not an error.",
            f"Check the target journal. If it wants a {name} statement in the "
            "file, add one. If you are reviewing a single section, ignore this."))
    return out


# ---------------------------------------------------------------- links

def link_findings(text: str, base_dir: Path | None) -> list[dict]:
    out = []
    body = clean(text)
    # clean() blanks URLs, so read links from the text with only code removed
    scan = FENCE_RE.sub(blank_like, COMMENT_RE.sub(blank_like, text))
    scan = CODE_SPAN_RE.sub(blank_like, scan)
    root = base_dir.resolve() if base_dir else None
    for m in LINK_RE.finditer(scan):
        label, target = m.groups()
        if not target or target.startswith(("#", "mailto:", "http://", "https://")):
            continue
        line = body.count("\n", 0, m.start()) + 1
        if root is None:
            continue
        if re.match(r"^[A-Za-z][A-Za-z0-9+.\-]*:", target) or target.startswith(("/", "~")):
            out.append(finding(
                "links", "MINOR", f"line {line}", f"[{label}]({target})",
                "An absolute path or a scheme other than http(s) is not checked.",
                "Use a path relative to this document's folder."))
            continue
        rel = target.split("#")[0].split("?")[0]
        if not rel:
            continue
        path = (root / rel).resolve()
        try:
            path.relative_to(root)
        except ValueError:
            out.append(finding(
                "links", "MINOR", f"line {line}", f"[{label}]({target})",
                "The target points outside this document's folder and was not checked.",
                "Move the file into the folder or link to it another way."))
            continue
        if not path.exists():
            out.append(finding(
                "links", "MAJOR", f"line {line}", f"[{label}]({target})",
                "The link target does not exist in the document's folder.",
                "Fix the path or remove the link."))
    return out


# ---------------------------------------------------------------- dashes

DASH_RE = re.compile("\u2014| -- |(?<=\\w)--(?=\\w)")


def dash_findings(text: str) -> list[dict]:
    out = []
    body = clean(text)
    for m in DASH_RE.finditer(body):
        line = body.count("\n", 0, m.start()) + 1
        ctx = context(body, m.start(), m.end())
        out.append(finding(
            "dash", "MINOR", f"line {line}", ctx,
            "A dash used as punctuation. This skill replaces it with a comma, "
            "a colon, parentheses or a new sentence.",
            "Choose the one that keeps the meaning; leave quoted text alone."))
    return out


# ---------------------------------------------------------------- entry

def check_document(text: str, *, checks=ALL_CHECKS, base_dir: Path | None = None,
                   target_grade: float = 13.0, allow=()) -> list[dict]:
    text = text.replace("\r\n", "\n")
    out: list[dict] = []
    try:
        if "acronyms" in checks:
            out += acronym_findings(text, set(allow))
        if "readability" in checks:
            out += readability_findings(text, target_grade)
        if "structure" in checks:
            out += structure_findings(text)
        if "links" in checks:
            out += link_findings(text, base_dir)
        if "dashes" in checks:
            out += dash_findings(text)
    except Exception as exc:  # never crash on odd input
        out.append(finding("internal", "MINOR", "document", str(exc)[:200],
                           "The pre-pass failed on this input.",
                           "Review by hand and report the input to the maintainer."))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("file", type=Path)
    ap.add_argument("--checks", default=",".join(ALL_CHECKS),
                    help="comma list from: " + ", ".join(ALL_CHECKS))
    ap.add_argument("--target-grade", type=float, default=13.0)
    ap.add_argument("--allow", action="append", default=[],
                    help="acronym the readers know (repeatable)")
    args = ap.parse_args(argv)
    checks = [c.strip() for c in args.checks.split(",") if c.strip()]
    bad = [c for c in checks if c not in ALL_CHECKS]
    if bad:
        print(f"unknown check: {', '.join(bad)}", file=sys.stderr)
        return 2
    try:
        text = args.file.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        print(f"cannot read {args.file}: {exc}", file=sys.stderr)
        return 2
    result = check_document(text, checks=checks, base_dir=args.file.parent,
                            target_grade=args.target_grade, allow=args.allow)
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())

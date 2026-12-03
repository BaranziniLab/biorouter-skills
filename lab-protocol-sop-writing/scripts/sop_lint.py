#!/usr/bin/env python3
"""Offline linter for a draft SOP written as Markdown.

Reads one file, writes nothing, makes no network call. It reports:
  - missing skeleton sections
  - unresolved [NEEDS INPUT] and [ASSUMED] markers
  - safety-critical values marked [ASSUMED]
  - unit and wording traps (ambiguous percent, rpm without g, vague quantities)
  - identifier-like text (medical record numbers, dates of birth, SSN-like)
  - credential-like text
  - unpinned installs, pipe-to-shell and destructive commands

Exit codes: 0 nothing flagged, 1 findings, 2 unusable input.
A clean result is not a review: it says only that these patterns were not found.
"""
import argparse
import json
import re
import sys

MAX_BYTES = 2_000_000

SECTIONS = [
    ("purpose", r"purpose|objective|aim"),
    ("scope", r"scope"),
    ("safety and PPE", r"safety|ppe|hazard"),
    ("materials", r"materials|reagents|inputs"),
    ("equipment", r"equipment|instruments|environment|software"),
    ("procedure", r"procedure|steps|method|workflow"),
    ("critical steps", r"critical"),
    ("QC and acceptance", r"quality|qc|acceptance"),
    ("troubleshooting", r"troubleshoot"),
    ("data recording", r"record|data"),
    ("references", r"reference"),
    ("revision history", r"revision|history|change log"),
]

SAFETY_WORDS = re.compile(
    r"(exposure limit|permissible|\bTLV\b|\bPEL\b|\bLD50\b|inactivat|decontaminat|disinfect|"
    r"autoclav|bleach|hypochlorite|sealed rotor|rotor|bucket|\bpsi\b|\bkPa\b|\bbar\b|"
    r"\bGy\b|\bmSv\b|\bmCi\b|\bµCi\b|\buCi\b|\bMBq\b|\bkBq\b|shield|mg/kg|µg/kg|ug/kg|"
    r"anaesthe|anesthe|euthan|dose|biosafety level|\bBSL\b|containment|lethal)",
    re.I,
)

CRED_PATTERNS = [
    ("AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("secret assigned a literal value", re.compile(
        r"(?i)\b\w*(password|passwd|secret|api[_-]?key|access[_-]?key|token)\w*\s*[:=]\s*['\"]?(?!<|\$|\{|your|changeme|xxx|\*\*\*|\[)[A-Za-z0-9/+_\-\.]{8,}")),
    ("bearer token", re.compile(r"(?i)authorization:\s*bearer\s+(?!<|\$|\{)[A-Za-z0-9\-\._~\+/]{12,}")),
    ("URL with embedded credentials", re.compile(r"\b[a-z][a-z0-9+.\-]*://[^/\s:@]+:[^/\s@]+@")),
    ("long provider-style key", re.compile(r"\b(sk|pk|ghp|gho|xox[bap])[-_][A-Za-z0-9\-_]{16,}\b")),
]

ID_PATTERNS = [
    ("medical record number", re.compile(r"(?i)\bMRN\b|medical record (number|no)")),
    ("date of birth", re.compile(r"(?i)\bDOB\b|date of birth|birth ?date")),
    ("patient name", re.compile(r"(?i)patient'?s? name|participant'?s? name|subject'?s? name")),
    ("SSN-like number", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("email address", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
]

CMD_PATTERNS = [
    ("pipe to a shell", re.compile(r"(?i)\b(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(ba|z|da)?sh\b")),
    ("unpinned pip install", re.compile(r"(?i)\bpip3?\s+install\b(?![^\n]*(==|-r\s|--require-hashes))[^\n]*")),
    ("unpinned npx or npm install", re.compile(r"(?i)\b(npx|npm\s+install)\s+(?!-)[a-z@][\w./-]*(?!@\d)(\s|$)")),
    ("unpinned conda or mamba install", re.compile(r"(?i)\b(conda|mamba)\s+install\b(?![^\n]*=)[^\n]*")),
    ("latest tag", re.compile(r"(?i)(:latest\b|@latest\b)")),
    ("recursive or forced delete", re.compile(r"\brm\s+-[a-zA-Z]*[rf][a-zA-Z]*\b|\bshred\b|\btruncate\b")),
    ("sudo", re.compile(r"\bsudo\b")),
    ("destructive SQL", re.compile(r"(?i)\b(drop\s+(table|database)|delete\s+from|truncate\s+table)\b")),
    ("world-writable permissions", re.compile(r"\bchmod\s+(-R\s+)?(777|a\+w)\b")),
]

PERCENT = re.compile(r"\d\s*%(?!\s*\((w/v|v/v|w/w)\))(?!\s*(w/v|v/v|w/w))")
RPM = re.compile(r"\brpm\b", re.I)
VAGUE = re.compile(
    r"\b(approximately|about|around|roughly|a few|several|briefly|a little|a bit|some|until done|overnight)\b|~\s*\d", re.I)
HAS_G = re.compile(r"(×|x)\s*g\b|\bRCF\b|\bg-force\b", re.I)
MIXED_MICRO = re.compile(r"(µ|μ)[LlgMm]")
ASCII_MICRO = re.compile(r"\bu[LlgMm]\b")


def classify_headings(lines):
    heads = []
    for i, line in enumerate(lines):
        m = re.match(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$", line)
        if m:
            heads.append((i, m.group(1)))
    return heads


def findings_for(text):
    lines = text.splitlines()
    out = []

    def add(sev, rule, line, msg):
        out.append({"severity": sev, "rule": rule, "line": line, "message": msg})

    heads = classify_headings(lines)
    names = [h[1] for h in heads]
    for label, pat in SECTIONS:
        if not any(re.search(pat, n, re.I) for n in names):
            add("high" if label in ("safety and PPE", "procedure") else "medium",
                "missing-section", 0, f"no heading for {label}")

    markers = {"NEEDS INPUT": 0, "ASSUMED": 0}
    for n, line in enumerate(lines, 1):
        for k in markers:
            c = len(re.findall(r"\[" + k + r"\b", line))
            markers[k] += c
        has_assumed = re.search(r"\[ASSUMED\b", line)
        if has_assumed and SAFETY_WORDS.search(line):
            add("high", "safety-value-assumed", n,
                "a safety-critical value is marked [ASSUMED]; it must be [NEEDS INPUT] or come from a named source")
        if SAFETY_WORDS.search(line) and re.search(r"\d", line) and not has_assumed \
                and not re.search(r"\[NEEDS INPUT|source|SDS|section|§|ref", line, re.I) and "|" in line:
            add("medium", "safety-value-unsourced", n,
                "a safety-related row has a number and no source, section or marker")
        if RPM.search(line) and not HAS_G.search(line):
            add("medium", "rpm-without-g", n, "rpm given without relative centrifugal force (x g) and the rotor")
        if PERCENT.search(line):
            add("low", "percent-kind", n, "percentage without (w/v), (v/v) or (w/w)")
        if "|" in line and VAGUE.search(line):
            add("medium", "vague-quantity", n, "step text has a vague quantity or time; give a number and unit or mark it")
        for label, pat in CRED_PATTERNS:
            if pat.search(line):
                add("high", "credential-like", n, f"looks like a {label}; name the variable or secret store instead")
        for label, pat in ID_PATTERNS:
            if pat.search(line):
                add("high" if label != "email address" else "medium", "identifier-like", n,
                    f"{label}: use coded study identifiers only")
        for label, pat in CMD_PATTERNS:
            if pat.search(line):
                add("high" if label in ("pipe to a shell",) else "medium", "unsafe-command", n,
                    f"{label}: pin, check or flag it")

    if MIXED_MICRO.search(text) and ASCII_MICRO.search(text):
        add("low", "mixed-micro", 0, "both the micro sign and a plain 'u' are used for micro units; pick one")
    if not re.search(r"(?i)\bEHS\b|environmental health|biosafety|safety office|safety officer", text):
        add("high", "no-safety-office", 0, "no pointer to the EHS office, biosafety committee or safety officer")
    if not re.search(r"(?i)draft", text):
        add("medium", "not-labelled-draft", 0, "the document is not labelled a draft")
    if re.search(r"(?i)\bmaterials?\b", text) and not (re.search(r"(?i)catalog", text) and re.search(r"(?i)\blot\b", text)):
        add("low", "materials-fields", 0, "materials table lacks catalogue and lot fields")
    return out, markers


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("file", help="the draft SOP, a Markdown file")
    ap.add_argument("--format", choices=["json", "table"], default="json")
    a = ap.parse_args(argv)
    try:
        with open(a.file, "rb") as fh:
            raw = fh.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("file is larger than 2 MB")
        text = raw.decode("utf-8")
    except (OSError, ValueError, UnicodeDecodeError) as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        return 2
    if not text.strip():
        print(json.dumps({"error": "file is empty"}), file=sys.stderr)
        return 2
    items, markers = findings_for(text)
    order = {"high": 0, "medium": 1, "low": 2}
    items.sort(key=lambda f: (order[f["severity"]], f["line"]))
    result = {"file": a.file, "open_markers": {"NEEDS INPUT": markers["NEEDS INPUT"], "ASSUMED": markers["ASSUMED"]},
              "findings": items,
              "note": "A clean result means these patterns were not found. It is not a review."}
    if a.format == "json":
        print(json.dumps(result, indent=2))
    else:
        print(f"open markers: NEEDS INPUT {markers['NEEDS INPUT']}, ASSUMED {markers['ASSUMED']}")
        for f in items:
            print(f"{f['severity']:6} line {f['line']:<4} {f['rule']}: {f['message']}")
        if not items:
            print("no findings")
        print(result["note"])
    return 1 if items else 0


if __name__ == "__main__":
    sys.exit(main())

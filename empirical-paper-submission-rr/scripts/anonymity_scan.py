#!/usr/bin/env python3
"""Scan a manuscript for what can identify its authors in a blind review.

Five layers, as the new-venue resubmission procedure describes:
  terms       identifying terms you list (names, affiliations, lab and project names, grant ids)
  self-cite   self-citation phrasing ("we showed in", "our previous work")
  ack         acknowledgement, funding and thanks blocks
  prior       references to an earlier submission, rejection or its reviewers
  internal    repository and shared-drive links, email addresses, ORCID iDs, local file paths
plus, for a Word file, the author and last-modified-by properties.

It reads one file, makes no network calls and changes nothing. A hit is a finding for the authors to
judge. PDF properties, image metadata, file names and revision history are not read.

Usage: python3 -I anonymity_scan.py MANUSCRIPT [--terms FILE] [--json]
Exit status: 0 nothing found, 1 findings, 2 the file could not be read.
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _textio import UnreadableFile, die, read_manuscript, snippet  # noqa: E402

SELF_CITE = re.compile(
    r"\b(?:[Ww]e|[Oo]ur|[Mm]y|I)\s+(?:(?:have\s+)?(?:previously\s+)?"
    r"(?:showed|shown|proved|demonstrated|reported|described|developed|published)\b"
    r"|(?:own\s+)?(?:prior|previous|earlier|recent)\s+(?:work|paper|study|studies|results?|publication)s?\b)"
)
ACK_HEAD = re.compile(
    r"^\s*(?:#+\s*|\\(?:sub)*section\*?\{|\\paragraph\{|\*\*)?\s*"
    r"(?:acknowledge?ments?|funding|financial support|grant support|author contributions?)\b",
    re.IGNORECASE,
)
ACK_MARKUP = re.compile(r"\\begin\{acknowledge?ments?\}|\\acknowledge?ments?\{|\\thanks\{", re.IGNORECASE)
ACK_TEXT = re.compile(
    r"\b(?:supported by|funded by|funding from|we (?:thank|are grateful)|grant (?:no\.?|number|#)\s*\S+)",
    re.IGNORECASE,
)
PRIOR = re.compile(
    r"\b(?:rebuttal|resubmi\w*|(?:was|were|been)\s+(?:rejected|withdrawn)|previously\s+(?:submitted|rejected)"
    r"|(?:prior|earlier|previous)\s+(?:submission|review|reviewers?|round)"
    r"|reviewers?\s+(?:at|of|from)\s+[A-Z]\w+|address(?:es|ing|ed)?\s+(?:the\s+)?(?:concerns?\s+of\s+)?reviewer)",
    re.IGNORECASE,
)
INTERNAL = [
    ("repository link", re.compile(r"https?://(?:www\.)?(?:github|gitlab|bitbucket)\.(?:com|org)/[^\s)}\]>]+", re.I)),
    ("shared-drive or project link", re.compile(
        r"https?://[^\s)}\]>]*(?:overleaf\.com/(?:project|read)|docs\.google\.com|drive\.google\.com|dropbox\.com"
        r"|notion\.(?:so|site)|slack\.com|sharepoint\.com|box\.com)[^\s)}\]>]*", re.I)),
    ("email address", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")),
    ("ORCID iD", re.compile(r"\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b")),
    ("local file path", re.compile(r"(?:/Users/|/home/|[A-Za-z]:\\Users\\)[^\s\"'`)]+")),
]


def load_terms(path):
    terms = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line and not line.startswith("#"):
                terms.append(line)
    return terms


def scan(text, terms=(), props=None):
    findings = []

    def add(layer, number, line, note):
        findings.append({"layer": layer, "line": number, "note": note, "text": snippet(line)})

    for key, value in (props or {}).items():
        add("properties", 0, value, f"Word property {key} is set")
    term_res = [(t, re.compile(r"(?<!\w)" + re.escape(t) + r"(?!\w)", re.IGNORECASE)) for t in terms]
    for number, line in enumerate(text.splitlines(), start=1):
        for term, pattern in term_res:
            if pattern.search(line):
                add("terms", number, line, f"identifying term: {term}")
        for match in SELF_CITE.finditer(line):
            add("self-cite", number, line, f"self-citation phrasing: {match.group(0)}")
        if ACK_HEAD.search(line) or ACK_MARKUP.search(line):
            add("ack", number, line, "acknowledgement or funding block")
        elif ACK_TEXT.search(line):
            add("ack", number, line, "thanks or funding sentence")
        for match in PRIOR.finditer(line):
            add("prior", number, line, f"reference to a prior submission or its reviews: {match.group(0)}")
        for label, pattern in INTERNAL:
            for match in pattern.finditer(line):
                add("internal", number, line, f"{label}: {match.group(0)[:60]}")
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("manuscript")
    parser.add_argument("--terms", help="file with one identifying term per line; # starts a comment")
    parser.add_argument("--json", action="store_true", help="print findings as JSON")
    args = parser.parse_args(argv)
    try:
        text, props = read_manuscript(args.manuscript)
        terms = load_terms(args.terms) if args.terms else []
    except (UnreadableFile, OSError, UnicodeDecodeError) as err:
        return die(str(err))
    findings = scan(text, terms, props)
    if args.json:
        print(json.dumps({"file": args.manuscript, "terms_checked": len(terms), "findings": findings}, indent=2))
    else:
        if not args.terms:
            print("note: no --terms file, so layer 1 (identifying terms) was not run")
        for item in findings:
            where = f"line {item['line']}" if item["line"] else "properties"
            print(f"[{item['layer']}] {where}: {item['note']}\n    {item['text']}")
        print(f"{len(findings)} finding(s). A clean result covers only what these patterns can see.")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())

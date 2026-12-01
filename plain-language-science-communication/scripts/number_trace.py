#!/usr/bin/env python3
"""List the numbers in a plain-language draft that are not in its source.

Usage:
    python3 -I number_trace.py --source paper.txt --summary draft.md \
        [--derived 8,40] [--ignore 2024] [--json]

A number in the summary is accepted when the same value appears in the source
(commas, a trailing percent sign and a leading plus or minus are ignored;
ranges such as 12-18 and "12 to 18" are split into their two numbers). A number
you declare with --derived is accepted as a marked restatement; a number you
declare with --ignore (a year, a paragraph count) is skipped. Anything else is
reported and the command exits 1.

It reads digits only. Spelled-out numbers ("three in ten") are not checked, so
read those by eye. Standard library only; no network.
"""
import argparse
import json
import re
import sys

NUMBER = re.compile(r"(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?(?![\w])")


def strip_markup(text):
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\]\([^)]*\)", "]", text)
    lines = []
    for line in text.splitlines():
        line = re.sub(r"^\s{0,3}#{1,6}\s*", "", line)  # heading marks
        line = re.sub(r"^\s*\d+[.)]\s+", "", line)  # numbered list marks
        lines.append(line)
    return "\n".join(lines)


def norm(token):
    token = token.replace(",", "").lstrip("+-")
    if "." in token:
        token = token.rstrip("0").rstrip(".")
    token = token.lstrip("0") or "0"
    if token.startswith("."):
        token = "0" + token
    return token


def numbers_in(text):
    found = []
    for match in NUMBER.finditer(strip_markup(text)):
        raw = match.group(0)
        # A hyphen between two numbers is a range, not a sign.
        value = norm(raw)
        found.append(value)
    return found


def parse_list(value):
    return {norm(x.strip()) for x in value.split(",") if x.strip()} if value else set()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", required=True, help="the paper or source text")
    ap.add_argument("--summary", required=True, help="the plain-language draft")
    ap.add_argument("--derived", default="", help="comma list of numbers worked out from the source and marked as derived")
    ap.add_argument("--ignore", default="", help="comma list of numbers that are not evidence (a year, a count of paragraphs)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    with open(args.source, encoding="utf-8") as fh:
        source = set(numbers_in(fh.read()))
    with open(args.summary, encoding="utf-8") as fh:
        summary = numbers_in(fh.read())
    derived = parse_list(args.derived)
    ignored = parse_list(args.ignore)
    in_source, marked, skipped, unexplained = [], [], [], []
    seen = set()
    for n in summary:
        if n in seen:
            continue
        seen.add(n)
        if n in source:
            in_source.append(n)
        elif n in derived:
            marked.append(n)
        elif n in ignored:
            skipped.append(n)
        else:
            unexplained.append(n)
    report = {
        "numbers_in_summary": len(seen),
        "found_in_source": in_source,
        "declared_derived": marked,
        "declared_ignored": skipped,
        "not_in_source": unexplained,
    }
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Numbers in the summary: {len(seen)}")
        print(f"  in the source: {len(in_source)}   declared derived: {len(marked)}   ignored: {len(skipped)}")
        if unexplained:
            print("Not in the source and not declared: " + ", ".join(unexplained))
            print("Remove each one, or work it out from the source, mark it derived in the text and declare it with --derived.")
        else:
            print("Every number is in the source or declared.")
        print("Spelled-out numbers are not checked; read them by eye.")
    return 1 if unexplained else 0


if __name__ == "__main__":
    sys.exit(main())

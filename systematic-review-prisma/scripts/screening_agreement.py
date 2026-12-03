#!/usr/bin/env python3
"""Agreement between two screeners: raw counts, percent agreement, Cohen's kappa, PABAK.

Input: one table with columns record_id, reviewer, decision.
Exactly two reviewers are expected. Decisions are include, exclude or uncertain.
Uncertain is kept as its own category, never folded into include silently.
Use --collapse to treat uncertain as include (the rule that matches "when in doubt, retain").

    python3 screening_agreement.py decisions.csv [--collapse] [--json]
"""
import argparse
import json
import sys
from collections import Counter

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _safe import read_table

ALLOWED = ("include", "exclude", "uncertain")


def agreement(pairs, categories):
    n = len(pairs)
    if n == 0:
        raise ValueError("no records with two decisions")
    table = Counter(pairs)
    observed = sum(table[(c, c)] for c in categories) / n
    row = {c: sum(table[(c, d)] for d in categories) / n for c in categories}
    col = {c: sum(table[(d, c)] for d in categories) / n for c in categories}
    expected = sum(row[c] * col[c] for c in categories)
    kappa = None if expected == 1 else (observed - expected) / (1 - expected)
    k = len(categories)
    pabak = (k * observed - 1) / (k - 1)
    return {
        "n": n,
        "counts": {f"{a}|{b}": table[(a, b)] for a in categories for b in categories},
        "percent_agreement": round(observed, 4),
        "kappa": None if kappa is None else round(kappa, 4),
        "pabak": round(pabak, 4),
    }


def load_pairs(rows, collapse):
    by_record = {}
    reviewers = set()
    problems = []
    for i, row in enumerate(rows, start=2):
        rid = (row.get("record_id") or "").strip()
        who = (row.get("reviewer") or "").strip()
        dec = (row.get("decision") or "").strip().lower()
        if not rid or not who:
            problems.append(f"row {i}: missing record_id or reviewer")
            continue
        if dec not in ALLOWED:
            problems.append(f"row {i}: decision '{dec}' is not one of {', '.join(ALLOWED)}")
            continue
        if collapse and dec == "uncertain":
            dec = "include"
        reviewers.add(who)
        if who in by_record.setdefault(rid, {}):
            problems.append(f"row {i}: {who} has two decisions for {rid}")
        by_record[rid][who] = dec
    if len(reviewers) != 2:
        problems.append(f"expected exactly two reviewers, found {len(reviewers)}")
        return [], problems, sorted(reviewers)
    a, b = sorted(reviewers)
    pairs = []
    for rid, got in sorted(by_record.items()):
        if a not in got or b not in got:
            problems.append(f"record {rid} lacks a decision from {a if a not in got else b}")
            continue
        pairs.append((got[a], got[b]))
    return pairs, problems, [a, b]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("table")
    ap.add_argument("--collapse", action="store_true", help="count uncertain as include")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    pairs, problems, reviewers = load_pairs(read_table(args.table), args.collapse)
    if problems:
        for p in problems:
            print("PROBLEM: " + p, file=sys.stderr)
        return 1
    cats = ("include", "exclude") if args.collapse else ALLOWED
    result = agreement(pairs, cats)
    result["reviewers"] = reviewers
    result["collapsed_uncertain_to_include"] = args.collapse
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"reviewers: {reviewers[0]}, {reviewers[1]}   records: {result['n']}")
        print(f"percent agreement: {result['percent_agreement']}   kappa: {result['kappa']}   PABAK: {result['pabak']}")
        print("report the raw counts with kappa and PABAK; kappa falls when one category dominates:")
        for key, val in result["counts"].items():
            print(f"  {key}: {val}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

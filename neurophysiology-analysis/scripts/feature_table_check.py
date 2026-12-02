#!/usr/bin/env python3
"""Flag identifier risks in a voice or signal feature table (CSV) before it is shared.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0.

It reads one CSV file and prints findings as JSON. It never changes the file, makes
no network calls and loads nothing from the table. It flags, and it cannot prove that a
table is clean: a person still reviews the result.

Flags:
  date_column     a column named like a date or time, or holding values that parse as a
                  date finer than a year (day, month or time of day)
  date_value      a cell inside another column that looks like such a date
  free_text       a column whose cells are long text (transcripts, notes)
  identifier      a column named like a name, record number, phone, email or address
  id_not_coded    a participant id column whose values do not look like study codes
  path_with_name  a file path or name column
Run: python3 -I feature_table_check.py TABLE.csv [--id-column NAME] [--max-text 60]
Exit status 0 when nothing is flagged, 1 when something is, 2 on a usage error.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

DATE_NAME = re.compile(r"(date|time|timestamp|datetime|dob|birth|recorded|session_start|admit|visit)", re.I)
IDENT_NAME = re.compile(r"(name|mrn|record_?no|patient|phone|email|address|ssn|zip|postal)", re.I)
PATH_NAME = re.compile(r"(file|path|filename|wav|audio)", re.I)
MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
DATE_VALUE = re.compile(
    r"(?<![A-Za-z0-9])(?:\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}"
    r"|\d{4}[-/.]\d{1,2}"
    # month first: Mar 14, Mar 14, 2025, March 2025
    rf"|{MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?"
    rf"|{MONTH},?\s+\d{{4}}"
    # day first: 14 Mar, 14 Mar 2025, 14th of March 2025
    rf"|\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{MONTH}(?:,?\s+\d{{4}})?"
    r"|\d{1,2}:\d{2}(?::\d{2})?)(?![A-Za-z0-9])",
    re.I,
)
CODED_ID = re.compile(r"^[A-Za-z]{1,6}[-_]?\d{1,6}$")


def check(path: Path, id_column: str | None, max_text: int) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames or []
        rows = list(reader)
    for col in columns:
        values = [(row.get(col) or "").strip() for row in rows]
        values = [v for v in values if v]
        if DATE_NAME.search(col):
            findings.append({"flag": "date_column", "column": col, "why": "named like a date or time"})
        elif IDENT_NAME.search(col):
            findings.append({"flag": "identifier", "column": col, "why": "named like a personal identifier"})
        elif PATH_NAME.search(col):
            findings.append({"flag": "path_with_name", "column": col, "why": "file names can carry names or record numbers"})
        hits = sum(1 for v in values if DATE_VALUE.search(v))
        if hits and not DATE_NAME.search(col):
            findings.append({"flag": "date_value", "column": col, "cells": hits, "why": "cells look like dates or times"})
        elif hits and DATE_NAME.search(col):
            findings[-1]["cells"] = hits
        if values and max(len(v) for v in values) > max_text and not any(f["column"] == col for f in findings):
            findings.append({"flag": "free_text", "column": col, "why": f"cells longer than {max_text} characters"})
        if id_column and col == id_column:
            bad = sum(1 for v in values if not CODED_ID.match(v))
            if bad:
                findings.append({"flag": "id_not_coded", "column": col, "cells": bad,
                                 "why": "values are not short study codes like P-012"})
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("table", help="path of the CSV file")
    parser.add_argument("--id-column", help="name of the participant id column to check")
    parser.add_argument("--max-text", type=int, default=60, help="longest cell before a column counts as free text")
    args = parser.parse_args(argv)
    path = Path(args.table)
    if not path.is_file():
        print(f"not a file: {args.table}", file=sys.stderr)
        return 2
    with path.open(newline="", encoding="utf-8-sig") as handle:
        header = csv.DictReader(handle).fieldnames or []
    if args.id_column and args.id_column not in header:
        print(f"the table has no column named {args.id_column!r}", file=sys.stderr)
        return 2
    findings = check(path, args.id_column, args.max_text)
    print(json.dumps({"table": path.name, "flagged": len(findings), "findings": findings}, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Check a CSV or TSV file against a small rules file. Reports counts and row numbers only.

Rules file (JSON):
{
  "expected_rows": 120,                       optional exact row count
  "key": ["participant_id"],                  unique and never missing
  "columns": {
    "age":   {"type": "integer", "min": 0, "max": 120, "required": true, "missing_codes": ["-99"]},
    "sex":   {"allowed": ["F", "M", "U"]},
    "mrn":   {"type": "text", "width": 8, "digits": true},
    "visit": {"type": "date"}
  },
  "date_order": [["birth_date", "visit"]],    first must not be later than second
  "references": [{"column": "site", "file": "sites.csv", "ref_column": "site_id"}]
}

Exit status: 0 all checks pass, 1 at least one failed, 2 usage or safety refusal.
A failure lists how many rows broke the rule and up to five line numbers, never a cell value.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    DEFAULT_MAX_BYTES, DEFAULT_MAX_ROWS, CliError, bounded_rows, checked_input_file, clean_label,
    emit_json, is_missing, parse_date, parse_number, same_code,
)

TYPES = {"integer", "float", "number", "text", "date"}
RULE_KEYS = {"type", "min", "max", "allowed", "required", "missing_codes", "width", "digits"}
TOP_KEYS = {"expected_rows", "key", "columns", "date_order", "references"}


def load_rules(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            rules = json.load(handle)
    except (OSError, ValueError):
        raise CliError("Refused: the rules file is missing or is not valid JSON.")
    if not isinstance(rules, dict) or set(rules) - TOP_KEYS:
        raise CliError("Refused: the rules file has unknown top-level keys: %s." % ", ".join(sorted(set(rules) - TOP_KEYS)) if isinstance(rules, dict) else "Refused: the rules file must be a JSON object.")
    for col, rule in (rules.get("columns") or {}).items():
        if not isinstance(rule, dict) or set(rule) - RULE_KEYS:
            raise CliError("Refused: column %s has unknown rule keys." % clean_label(col))
        if rule.get("type", "text") not in TYPES:
            raise CliError("Refused: column %s has an unknown type." % clean_label(col))
    return rules


def read_table(path, max_rows):
    delimiter = "\t" if path.lower().endswith(".tsv") else ","
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=delimiter)
        try:
            header = [h.strip() for h in next(reader)]
        except (StopIteration, UnicodeDecodeError, csv.Error):
            raise CliError("Refused: the file is empty or not readable UTF-8 delimited text.")
        rows = []
        try:
            for row in reader:
                if len(rows) >= max_rows:
                    raise CliError("Refused: more than --max-rows rows. Validate a prefix by raising --max-rows deliberately.")
                rows.append(row)
        except (UnicodeDecodeError, csv.Error):
            raise CliError("Refused: the file is not readable UTF-8 delimited text.")
    return header, rows


class Report:
    def __init__(self):
        self.checks = []

    def add(self, name, bad_lines, note=""):
        self.checks.append({"check": name, "status": "fail" if bad_lines else "pass", "rows_failing": len(bad_lines),
                            "first_lines": bad_lines[:5], "note": note})

    def failed(self):
        return any(c["status"] == "fail" for c in self.checks)


def cell(row, idx):
    return row[idx] if idx < len(row) else ""


def check_columns(header, rows, rules, report):
    index = {n: i for i, n in enumerate(header)}
    for col, rule in (rules.get("columns") or {}).items():
        label = clean_label(col)
        if col not in index:
            report.add("%s: column present" % label, [0], "the column is not in the header")
            continue
        i = index[col]
        codes = [str(c) for c in rule.get("missing_codes", [])]
        kind = rule.get("type", "text")
        bad_missing, bad_type, bad_range, bad_allowed, bad_width = [], [], [], [], []
        lo, hi = rule.get("min"), rule.get("max")
        allowed = rule.get("allowed")
        for ln, row in enumerate(rows, start=2):
            raw = cell(row, i)
            if is_missing(raw) or any(same_code(raw, c) for c in codes):
                if rule.get("required"):
                    bad_missing.append(ln)
                continue
            s = raw.strip()
            if kind in ("integer", "float", "number"):
                num = parse_number(s)
                if num is None or (kind == "integer" and not isinstance(num, int)):
                    bad_type.append(ln)
                    continue
                if (lo is not None and num < lo) or (hi is not None and num > hi):
                    bad_range.append(ln)
            elif kind == "date" and parse_date(s) is None:
                bad_type.append(ln)
            if allowed is not None and s not in [str(a) for a in allowed]:
                bad_allowed.append(ln)
            if rule.get("width") is not None and len(s) != rule["width"]:
                bad_width.append(ln)
            elif rule.get("digits") and not s.isdigit():
                bad_width.append(ln)
        if rule.get("required"):
            report.add("%s: required value present" % label, bad_missing)
        if kind != "text":
            report.add("%s: parses as %s" % (label, kind), bad_type)
        if lo is not None or hi is not None:
            report.add("%s: within [%s, %s]" % (label, lo, hi), bad_range)
        if allowed is not None:
            report.add("%s: only allowed values" % label, bad_allowed)
        if rule.get("width") is not None or rule.get("digits"):
            report.add("%s: identifier width and digits" % label, bad_width, "catches lost leading zeros")


def check_key(header, rows, rules, report):
    key = rules.get("key")
    if not key:
        return
    if any(k not in header for k in key):
        report.add("key columns present", [0], "a key column is not in the header")
        return
    idx = [header.index(k) for k in key]
    seen, dup, miss = set(), [], []
    for ln, row in enumerate(rows, start=2):
        vals = tuple(cell(row, i).strip() for i in idx)
        if any(is_missing(v) for v in vals):
            miss.append(ln)
        elif vals in seen:
            dup.append(ln)
        else:
            seen.add(vals)
    label = "+".join(clean_label(k) for k in key)
    report.add("key %s: never missing" % label, miss)
    report.add("key %s: unique" % label, dup, "later repeats of an earlier key")


def check_dates(header, rows, rules, report):
    for first, second in rules.get("date_order", []):
        if first not in header or second not in header:
            report.add("date order %s <= %s" % (clean_label(first), clean_label(second)), [0], "a column is not in the header")
            continue
        a, b = header.index(first), header.index(second)
        bad = []
        for ln, row in enumerate(rows, start=2):
            d1, d2 = parse_date(cell(row, a)), parse_date(cell(row, b))
            if d1 and d2 and d1 > d2:
                bad.append(ln)
        report.add("date order %s <= %s" % (clean_label(first), clean_label(second)), bad)


def check_references(header, rows, rules, report, root, max_bytes, max_rows):
    for ref in rules.get("references", []):
        col, rfile, rcol = ref.get("column"), ref.get("file"), ref.get("ref_column")
        label = "%s found in %s" % (clean_label(str(col)), clean_label(str(rfile)))
        if col not in header:
            report.add(label, [0], "the column is not in the header")
            continue
        rpath = checked_input_file(rfile, root, max_bytes, {".csv", ".tsv"})
        rheader, rrows = read_table(rpath, max_rows)
        if rcol not in rheader:
            report.add(label, [0], "the reference column is not in the reference header")
            continue
        j = rheader.index(rcol)
        valid = {cell(r, j).strip() for r in rrows}
        i = header.index(col)
        bad = [ln for ln, row in enumerate(rows, start=2)
               if not is_missing(cell(row, i)) and cell(row, i).strip() not in valid]
        report.add(label, bad, "values with no partner in the reference table (referential integrity)")


def main(argv=None):
    p = argparse.ArgumentParser(description="Validate a CSV or TSV file against a rules file.")
    p.add_argument("input")
    p.add_argument("--rules", required=True)
    p.add_argument("--root", default=".")
    p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    p.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    args = p.parse_args(argv)
    try:
        path = checked_input_file(args.input, args.root, args.max_bytes, {".csv", ".tsv"})
        rules_path = checked_input_file(args.rules, args.root, 1024 * 1024, {".json"})
        rules = load_rules(rules_path)
        max_rows = bounded_rows(args.max_rows)
        header, rows = read_table(path, max_rows)
        report = Report()
        if rules.get("expected_rows") is not None:
            report.add("row count equals %s" % rules["expected_rows"], [] if len(rows) == rules["expected_rows"] else [0],
                       "found %d rows" % len(rows))
        check_columns(header, rows, rules, report)
        check_key(header, rows, rules, report)
        check_dates(header, rows, rules, report)
        check_references(header, rows, rules, report, args.root, args.max_bytes, max_rows)
    except CliError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    emit_json({"file": clean_label(os.path.basename(path)), "rows": len(rows), "checks": report.checks,
               "result": "fail" if report.failed() else "pass"})
    return 1 if report.failed() else 0


if __name__ == "__main__":
    sys.exit(main())

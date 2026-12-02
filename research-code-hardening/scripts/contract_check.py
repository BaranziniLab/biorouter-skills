#!/usr/bin/env python3
"""Check a CSV or TSV table against a small JSON contract, with only the standard library.

    python3 contract_check.py TABLE CONTRACT.json [--quiet]

TABLE is read as comma-separated, or tab-separated when its name ends in .tsv or .tab.
The contract is a JSON object:

    {
      "min_rows": 1,                    optional, default 1
      "max_rows": 100000,               optional
      "extra_columns": "error",         "error" (default) or "allow"
      "columns": {
        "sample_id": {"type": "string", "unique": true},
        "p_value":   {"type": "float", "min": 0, "max": 1, "allow_missing": true},
        "count":     {"type": "int", "min": 0},
        "group":     {"type": "string", "allowed": ["case", "control"]}
      }
    }

Types are "string", "int" (12 and 12.0 pass, 12.4 does not), "float" (finite numbers; the
missing marker is separate) and "bool" (true, false, 0, 1). A column is required and may
not be missing unless "allow_missing" is true. Missing markers are an empty cell, NA, N/A, NaN,
nan, NULL and null. Every failing rule is reported in one pass with up to three offending
rows each, so the person fixing the file sees the whole list.

A leading byte-order mark (Excel's "CSV UTF-8") is ignored. Line numbers count records, so a
quoted cell that holds a line break moves later lines off by the breaks it holds.

Exit status: 0 when the table meets the contract, 1 when it does not, 2 when the table or the
contract cannot be read. Written for Biorouter.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

MISSING = {"", "NA", "N/A", "NaN", "nan", "NULL", "null"}
SHOWN = 3


def parse(kind: str, text: str):
    """The value of `text` as `kind`, or raises ValueError."""
    if kind == "string":
        return text
    if kind == "int":
        f = float(text)
        if not math.isfinite(f) or not f.is_integer():
            raise ValueError("not an integer")
        return int(f)
    if kind == "float":
        f = float(text)
        if not math.isfinite(f):
            raise ValueError("not a finite number")
        return f
    if kind == "bool":
        if text.lower() in {"true", "1"}:
            return True
        if text.lower() in {"false", "0"}:
            return False
        raise ValueError("not true, false, 0 or 1")
    raise ValueError(f"unknown type {kind}")


def check(rows: list[dict[str, str]], header: list[str], contract: dict) -> list[str]:
    problems: list[str] = []
    n = len(rows)
    lo, hi = contract.get("min_rows", 1), contract.get("max_rows")
    if n < lo:
        problems.append(f"table has {n} data row(s); the contract needs at least {lo}")
    if hi is not None and n > hi:
        problems.append(f"table has {n} data rows; the contract allows at most {hi}")
    spec = contract.get("columns", {})
    for name in spec:
        if name not in header:
            problems.append(f"column {name!r} is missing")
    extra = [h for h in header if h not in spec]
    if extra and contract.get("extra_columns", "error") == "error":
        problems.append(f"unexpected column(s): {', '.join(map(repr, extra))}")
    if len(set(header)) != len(header):
        problems.append("the header repeats a column name")
    ragged = [i for i, row in enumerate(rows, start=2) if row.get(None)]
    if ragged:
        shown = ", ".join(map(str, ragged[:SHOWN])) + (f" and {len(ragged) - SHOWN} more" if len(ragged) > SHOWN else "")
        problems.append(f"{len(ragged)} row(s) have more cells than the header (line {shown})")
    for name, rule in spec.items():
        if name not in header:
            continue
        kind = rule.get("type", "string")
        bad: dict[str, list[str]] = {}
        seen: dict[object, int] = {}

        def note(why: str, line: int) -> None:
            bad.setdefault(why, []).append(str(line))

        for i, row in enumerate(rows, start=2):  # line 1 is the header
            raw = (row.get(name) or "").strip()
            if raw in MISSING:
                if not rule.get("allow_missing", False):
                    note("is missing", i)
                continue
            try:
                v = parse(kind, raw)
            except ValueError as e:
                note(f"is not {kind} ({e})", i)
                continue
            if "min" in rule and v < rule["min"]:
                note(f"is below {rule['min']}", i)
            if "max" in rule and v > rule["max"]:
                note(f"is above {rule['max']}", i)
            if "allowed" in rule and v not in rule["allowed"]:
                note(f"is not one of {rule['allowed']}", i)
            if rule.get("unique"):
                if v in seen:
                    note(f"repeats the value on line {seen[v]}", i)
                else:
                    seen[v] = i
        for why, lines in bad.items():
            shown = ", ".join(lines[:SHOWN]) + (f" and {len(lines) - SHOWN} more" if len(lines) > SHOWN else "")
            problems.append(f"column {name!r}: {len(lines)} value(s) {why} (line {shown})")
    return problems


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    quiet = "--quiet" in argv
    if len(args) != 2:
        print(__doc__)
        return 2
    table, cpath = Path(args[0]), Path(args[1])
    try:
        contract = json.loads(cpath.read_text(encoding="utf-8"))
        delim = "\t" if table.suffix.lower() in {".tsv", ".tab"} else ","
        with table.open(newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh, delimiter=delim)
            header = list(reader.fieldnames or [])
            rows = list(reader)
    except (OSError, ValueError, UnicodeDecodeError, csv.Error) as e:
        print(f"contract_check: cannot read the table or the contract: {e}", file=sys.stderr)
        return 2
    if not isinstance(contract, dict) or not isinstance(contract.get("columns", {}), dict):
        print("contract_check: the contract must be a JSON object with a 'columns' object", file=sys.stderr)
        return 2
    for cname, crule in contract.get("columns", {}).items():
        if not isinstance(crule, dict):
            print(f"contract_check: the rule for column {cname!r} must be a JSON object", file=sys.stderr)
            return 2
        if crule.get("type", "string") not in {"string", "int", "float", "bool"}:
            print(f"contract_check: column {cname!r} has an unknown type {crule.get('type')!r}", file=sys.stderr)
            return 2
        if "allowed" in crule and not isinstance(crule["allowed"], list):
            print(f"contract_check: 'allowed' for column {cname!r} must be a list", file=sys.stderr)
            return 2
    problems = check(rows, header, contract)
    if problems:
        print(f"{table}: {len(problems)} problem(s)")
        for p in problems:
            print(f"  - {p}")
        return 1
    if not quiet:
        print(f"{table}: meets the contract ({len(rows)} data row(s), {len(header)} column(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

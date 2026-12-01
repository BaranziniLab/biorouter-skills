# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Shared input, output and refusal helpers for the bench-assay-analysis scripts.

Contract for every script in this skill:

* Input is a local CSV file named on the command line. A URL, a network scheme or
  a path that is not an ordinary file is refused. Nothing is downloaded.
* A missing, blank, non-numeric or non-finite value is an error that names the
  row. It is never skipped, replaced by a default or filled in. Constants such as
  a cell volume or an enzyme concentration come only from the command line.
* Output goes to stdout (``--format table|json``). Findings go in the result and
  to stderr. No script writes a file, so no file name is ever built from data.
* Exit status: 0 nothing flagged, 1 at least one finding, 2 unusable input.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))  # so `python3 -I` finds sibling modules

import csv
import json
import math
import os
import re
import sys
from typing import Any, Iterable, Sequence

EXIT_OK, EXIT_FINDINGS, EXIT_BAD_INPUT = 0, 1, 2
MAX_BYTES = 20_000_000
MAX_ROWS = 200_000


class InputError(Exception):
    """The input cannot be used as given. The message says which row or column."""


def fail(message: str) -> "None":
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(EXIT_BAD_INPUT)


def check_local_file(path: str) -> str:
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", path) or path.startswith(("s3:", "gs:", "file:")):
        raise InputError(f"{path!r} is not a local file path; nothing is fetched from the network")
    if not os.path.isfile(path):
        raise InputError(f"{path!r} is not an ordinary file")
    if os.path.getsize(path) > MAX_BYTES:
        raise InputError(f"{path!r} is larger than {MAX_BYTES} bytes")
    return path


def read_rows(path: str, required: Sequence[str], optional: Sequence[str] = ()) -> list[dict[str, str]]:
    """Read a CSV into a list of dicts. Only the named columns are kept, so an
    identifier column in the file is not carried into any result."""
    check_local_file(path)
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        header = [h.strip() for h in (reader.fieldnames or [])]
        missing = [c for c in required if c not in header]
        if missing:
            raise InputError(f"{path}: missing column(s) {missing}; found {header}")
        keep = list(required) + [c for c in optional if c in header]
        rows = []
        for i, raw in enumerate(reader, start=2):
            if len(rows) >= MAX_ROWS:
                raise InputError(f"{path}: more than {MAX_ROWS} rows")
            row = {k.strip(): (v or "").strip() for k, v in raw.items() if k is not None}
            rows.append({c: row.get(c, "") for c in keep} | {"_line": str(i)})
    if not rows:
        raise InputError(f"{path}: no data rows")
    return rows


def number(row: dict[str, str], col: str) -> float:
    text = row.get(col, "")
    try:
        x = float(text)
    except ValueError:
        raise InputError(f"line {row['_line']}: column {col!r} is {text!r}, not a number") from None
    if not math.isfinite(x):
        raise InputError(f"line {row['_line']}: column {col!r} is not finite")
    return x


def positive(row: dict[str, str], col: str) -> float:
    x = number(row, col)
    if x <= 0:
        raise InputError(f"line {row['_line']}: column {col!r} must be greater than 0, got {x}")
    return x


def nonnegative(row: dict[str, str], col: str) -> float:
    x = number(row, col)
    if x < 0:
        raise InputError(f"line {row['_line']}: column {col!r} must not be negative, got {x}")
    return x


def need(value: Any, flag: str, why: str) -> Any:
    """A constant the analysis depends on must be given. No default is invented."""
    if value is None:
        raise InputError(f"{flag} is required: {why}")
    return value


def finite(x: float) -> float | None:
    return float(x) if x is not None and math.isfinite(x) else None


def round_sig(x: Any, sig: int = 6) -> Any:
    if isinstance(x, float):
        if not math.isfinite(x):
            return None
        return float(f"{x:.{sig}g}")
    if isinstance(x, dict):
        return {k: round_sig(v, sig) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [round_sig(v, sig) for v in x]
    return x


def safe_cell(text: str) -> str:
    """Neutralise a leading formula character so a copied table cannot run in a spreadsheet."""
    return "'" + text if text[:1] in ("=", "+", "-", "@") and not re.match(r"^-?\d", text) else text


def emit(result: dict[str, Any], fmt: str = "json") -> int:
    findings = result.get("findings", [])
    if fmt == "json":
        result = round_sig(result, 12)
        print(json.dumps(result, indent=2, sort_keys=False, default=str))
    else:
        _print_table(round_sig(result, 6))
    for f in findings:
        print(f"finding: {f}", file=sys.stderr)
    return EXIT_FINDINGS if findings else EXIT_OK


def _print_table(result: dict[str, Any], indent: int = 0) -> None:
    pad = "  " * indent
    for key, val in result.items():
        if isinstance(val, dict):
            print(f"{pad}{key}:")
            _print_table(val, indent + 1)
        elif isinstance(val, list) and val and isinstance(val[0], dict):
            print(f"{pad}{key}:")
            cols = list(dict.fromkeys(k for r in val for k in r.keys()))
            print(pad + "  " + "\t".join(cols))
            for r in val:
                print(pad + "  " + "\t".join(safe_cell(str(r.get(c))) for c in cols))
        else:
            print(f"{pad}{key}: {val}")


def add_format_arg(parser) -> None:
    parser.add_argument("--format", choices=("json", "table"), default="json")


def run(main_fn) -> None:
    try:
        raise SystemExit(main_fn())
    except InputError as exc:
        fail(str(exc))

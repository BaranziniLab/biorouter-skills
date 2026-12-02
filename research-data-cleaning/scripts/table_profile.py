#!/usr/bin/env python3
"""Bounded aggregate profile of a local CSV or TSV file.

Prints counts, types and numeric extremes per column and a list of issues. It never
prints a row or a cell value (declared sentinel codes and numeric extremes are the
only values shown). Standard library only; no network. Run it on a de-identified
copy of any clinical table (see the phi-deidentification skill).

  python3 table_profile.py data.csv --root . [--key id] [--sentinels 'age=-99|999;sex=9']
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    DEFAULT_MAX_BYTES, DEFAULT_MAX_ROWS, DISTINCT_CAP, MAX_COLUMNS, CliError, ColumnAcc,
    bounded_rows, checked_input_file, clean_label, emit_json, parse_sentinel_arg, is_missing,
)

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
DUP_CAP = 1_000_000


def profile(path, delimiter, max_rows, sentinels, key_cols):
    issues = []
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=delimiter)
        try:
            header = next(reader)
        except StopIteration:
            raise CliError("Refused: the file is empty.")
        except (UnicodeDecodeError, csv.Error):
            raise CliError("Refused: the file is not readable UTF-8 delimited text.")
        if len(header) > MAX_COLUMNS:
            raise CliError("Refused: more than %d columns." % MAX_COLUMNS)
        names = [h.strip() for h in header]
        seen, dup_names = set(), set()
        for n in names:
            if n in seen:
                dup_names.add(n)
            seen.add(n)
        if dup_names:
            issues.append(("high", "Duplicate column names: %s." % ", ".join(sorted(clean_label(n) for n in dup_names))))
        blanks = sum(1 for n in names if not n)
        if blanks:
            issues.append(("medium", "%d columns have a blank name." % blanks))
        for col in list(sentinels) + list(key_cols):
            if col not in names:
                raise CliError("Refused: column %s is not in the header." % clean_label(col))
        accs = [ColumnAcc(n, sentinels.get(n, ())) for n in names]
        key_idx = [names.index(k) for k in key_cols]
        rows = ragged = 0
        row_hashes, dup_rows, hash_ok = set(), 0, True
        key_seen, dup_keys, missing_keys, key_ok = set(), 0, 0, True
        truncated = False
        try:
            for row in reader:
                if rows >= max_rows:
                    truncated = True
                    break
                rows += 1
                if len(row) != len(names):
                    ragged += 1
                    row = (row + [""] * len(names))[: len(names)]
                for acc, cell in zip(accs, row):
                    acc.add(cell)
                if hash_ok:
                    digest = hashlib.blake2b("\x1f".join(row).encode("utf-8", "replace"), digest_size=12).digest()
                    if digest in row_hashes:
                        dup_rows += 1
                    elif len(row_hashes) < DUP_CAP:
                        row_hashes.add(digest)
                    else:
                        hash_ok = False
                if key_idx:
                    cells = [row[i].strip() for i in key_idx]
                    if any(is_missing(c) for c in cells):
                        missing_keys += 1
                    else:
                        k = hashlib.blake2b("\x1f".join(cells).encode("utf-8", "replace"), digest_size=12).digest()
                        if k in key_seen:
                            dup_keys += 1
                        elif len(key_seen) < DUP_CAP:
                            key_seen.add(k)
                        else:
                            key_ok = False
        except (UnicodeDecodeError, csv.Error):
            raise CliError("Refused: the file is not readable UTF-8 delimited text.")
    if ragged:
        issues.append(("high", "%d rows have a different number of fields from the header." % ragged))
    if dup_rows:
        issues.append(("medium", "%d fully duplicated rows." % dup_rows))
    if key_idx:
        if dup_keys:
            issues.append(("high", "%d rows repeat an earlier key (%s). Decide the grain before joining." % (dup_keys, "+".join(clean_label(k) for k in key_cols))))
        if missing_keys:
            issues.append(("high", "%d rows have a missing key." % missing_keys))
    if truncated:
        issues.append(("medium", "Only the first %d rows were read. Treat every figure as a prefix, not the whole file." % max_rows))
    for acc in accs:
        issues.extend(acc.issues())
    issues.sort(key=lambda x: SEVERITY_ORDER[x[0]])
    return {
        "rows_read": rows,
        "complete": not truncated,
        "columns": len(names),
        "duplicate_rows": dup_rows if hash_ok else None,
        "key": None if not key_idx else {
            "columns": [clean_label(k) for k in key_cols],
            "repeated_after_first": dup_keys if key_ok else None,
            "missing": missing_keys,
        },
        "ragged_rows": ragged,
        "column_profiles": [a.report() for a in accs],
        "issues": [{"severity": s, "finding": t} for s, t in issues],
        "distinct_cap": DISTINCT_CAP,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="Aggregate profile of a local CSV or TSV file. Prints no row values.")
    p.add_argument("input")
    p.add_argument("--root", default=".")
    p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    p.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    p.add_argument("--key", default="", help="comma-separated key columns to check for repeats and missing values")
    p.add_argument("--sentinels", default="", help="per-column missing codes, e.g. 'age=-99|999;sex=9'")
    args = p.parse_args(argv)
    try:
        path = checked_input_file(args.input, args.root, args.max_bytes, {".csv", ".tsv"})
        delimiter = "\t" if path.lower().endswith(".tsv") else ","
        result = profile(path, delimiter, bounded_rows(args.max_rows), parse_sentinel_arg(args.sentinels),
                         [k.strip() for k in args.key.split(",") if k.strip()])
    except CliError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    result["file"] = clean_label(os.path.basename(path))
    emit_json(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())

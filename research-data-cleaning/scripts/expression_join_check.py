#!/usr/bin/env python3
"""Check an expression matrix against its sample sheet before joining them. Counts only.

The classic failure is a join by position or by an ID that was changed on one side:
R's make.names turns `12-A` into `X12.A`, Excel turns the gene SEPT2 into a date, and an
Ensembl ID gains a version suffix. This script reads the matrix header (or first column)
and the sample sheet's ID column, reports set and order agreement, and counts what would
match after each known repair. It writes nothing and applies no repair.

  python3 expression_join_check.py --matrix counts.csv --meta samples.csv --meta-id sample_id --root .
  (add --samples-in rows when the matrix has samples as rows and genes as columns)

Exit status: 0 the sample IDs agree exactly, 1 they do not, 2 usage or safety refusal.
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    DEFAULT_MAX_BYTES, DEFAULT_MAX_ROWS, MAX_COLUMNS, CliError, bounded_rows, checked_input_file, emit_json,
)

MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
DATE_LIKE_SYMBOL = re.compile(r"^(\d{1,2}-(%s)|(%s)-\d{1,2}|\d{4}-\d{2}-\d{2}(T.*)?)$" % (MONTHS, MONTHS), re.I)
VERSIONED_ENSEMBL = re.compile(r"^ENS[A-Z]*[GTP]\d{6,}\.\d+$")


def make_names(text):
    """R's make.names for a plain string: invalid characters become dots, a bad start gets an X."""
    s = re.sub(r"[^A-Za-z0-9._]", ".", text)
    if not s or not (s[0].isalpha() or s[0] == ".") or re.match(r"^\.\d", s):
        s = "X" + s
    return s


def read_ids_matrix(path, samples_in, max_rows):
    delimiter = "\t" if path.lower().endswith(".tsv") else ","
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=delimiter)
        try:
            header = next(reader)
        except (StopIteration, UnicodeDecodeError, csv.Error):
            raise CliError("Refused: the matrix is empty or not readable UTF-8 delimited text.")
        if len(header) > MAX_COLUMNS and samples_in == "columns":
            raise CliError("Refused: more than %d columns." % MAX_COLUMNS)
        first_col, n = [], 0
        try:
            for row in reader:
                n += 1
                if n > max_rows:
                    raise CliError("Refused: more than --max-rows rows.")
                first_col.append(row[0].strip() if row else "")
        except (UnicodeDecodeError, csv.Error):
            raise CliError("Refused: the matrix is not readable UTF-8 delimited text.")
    if samples_in == "columns":
        return [h.strip() for h in header[1:]], first_col
    return first_col, [h.strip() for h in header[1:]]


def read_meta_ids(path, column, max_rows):
    delimiter = "\t" if path.lower().endswith(".tsv") else ","
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=delimiter)
        try:
            header = [h.strip() for h in next(reader)]
        except (StopIteration, UnicodeDecodeError, csv.Error):
            raise CliError("Refused: the sample sheet is empty or not readable UTF-8 delimited text.")
        if column not in header:
            raise CliError("Refused: the sample ID column is not in the sample sheet header.")
        i = header.index(column)
        ids = []
        try:
            for row in reader:
                if len(ids) >= max_rows:
                    raise CliError("Refused: more than --max-rows rows.")
                ids.append(row[i].strip() if i < len(row) else "")
        except (UnicodeDecodeError, csv.Error):
            raise CliError("Refused: the sample sheet is not readable UTF-8 delimited text.")
    return ids


def analyse(matrix_samples, features, meta_ids):
    m_set, s_set = set(matrix_samples), set(meta_ids)
    only_matrix = [x for x in matrix_samples if x not in s_set]
    only_meta = [x for x in meta_ids if x not in m_set]
    matrix_only = set(only_matrix)
    folded = {x.strip().casefold() for x in only_matrix}
    repairs = {
        "sheet_ids_match_after_make_names": sum(1 for x in only_meta if make_names(x) in matrix_only),
        "match_after_trim_and_case_fold": sum(1 for x in only_meta if x.strip().casefold() in folded),
    }
    common_in_order = [x for x in matrix_samples if x in s_set]
    meta_in_order = [x for x in meta_ids if x in m_set]
    result = {
        "matrix_samples": len(matrix_samples), "sheet_rows": len(meta_ids),
        "matrix_ids_repeated": sum(1 for v in Counter(matrix_samples).values() if v > 1),
        "sheet_ids_repeated": sum(1 for v in Counter(meta_ids).values() if v > 1),
        "ids_in_both": len(common_in_order), "ids_only_in_matrix": len(only_matrix), "ids_only_in_sheet": len(only_meta),
        "same_order_for_shared_ids": common_in_order == meta_in_order,
        "repairs_not_applied": repairs,
        "feature_rows": len(features),
        "feature_ids_that_look_like_dates": sum(1 for f in features if DATE_LIKE_SYMBOL.match(f)),
        "feature_ids_with_ensembl_version_suffix": sum(1 for f in features if VERSIONED_ENSEMBL.match(f)),
        "feature_ids_repeated": sum(1 for v in Counter(features).values() if v > 1),
        "problems": [],
    }
    p = result["problems"]
    if only_matrix or only_meta:
        p.append("Sample IDs differ between the matrix and the sheet. Join by ID after a stated repair, never by position.")
    elif not result["same_order_for_shared_ids"]:
        p.append("The IDs agree but the order differs. Reorder the sheet to the matrix by ID before any model that assumes alignment.")
    if result["matrix_ids_repeated"] or result["sheet_ids_repeated"]:
        p.append("Repeated sample IDs. Decide whether they are technical replicates before joining.")
    if result["feature_ids_that_look_like_dates"]:
        p.append("Feature IDs that read as dates suggest a spreadsheet changed gene symbols (for example SEPT2 or MARCH1). Recover the symbols from the source, not by guessing.")
    if result["feature_ids_with_ensembl_version_suffix"]:
        p.append("Ensembl IDs carry version suffixes. Strip them only if the annotation you join to has none, and say so.")
    if result["feature_ids_repeated"]:
        p.append("Repeated feature IDs. Collapse them with a stated rule before joining to annotation.")
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description="Check an expression matrix against its sample sheet. Counts only.")
    p.add_argument("--matrix", required=True)
    p.add_argument("--meta", required=True)
    p.add_argument("--meta-id", required=True)
    p.add_argument("--samples-in", choices=("columns", "rows"), default="columns")
    p.add_argument("--root", default=".")
    p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    p.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    args = p.parse_args(argv)
    try:
        max_rows = bounded_rows(args.max_rows)
        mpath = checked_input_file(args.matrix, args.root, args.max_bytes, {".csv", ".tsv"})
        spath = checked_input_file(args.meta, args.root, args.max_bytes, {".csv", ".tsv"})
        samples, features = read_ids_matrix(mpath, args.samples_in, max_rows)
        meta = read_meta_ids(spath, args.meta_id, max_rows)
    except CliError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    result = analyse(samples, features, meta)
    result["result"] = "fail" if result["problems"] else "pass"
    emit_json(result)
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())

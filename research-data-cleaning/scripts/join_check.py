#!/usr/bin/env python3
"""Check the cardinality of a join and explain unmatched keys before anything is joined.

Reads only the key columns of two CSV or TSV files and reports counts. It writes no
joined file and applies no fix: every normalisation it finds is a proposal with a count.

  python3 join_check.py --left visits.csv --right sites.csv --left-key site --right-key site_id \
      --expect many-to-one --root .

Expectations are named from the left table: one-to-one, many-to-one (many left rows may share
one right row, the usual lookup join), one-to-many. An expectation fixes the side that must be
unique and allows the other to be unique too: many-to-one passes when the right keys are unique,
one-to-many when the left keys are, one-to-one needs both. Exit status: 0 as expected, 1 the
expectation failed or a left row has no partner (unless --allow-unmatched), 2 usage or safety refusal.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    DEFAULT_MAX_BYTES, DEFAULT_MAX_ROWS, CliError, bounded_rows, checked_input_file, clean_label,
    emit_json, is_missing,
)

EXPECT = ("one-to-one", "many-to-one", "one-to-many", "many-to-many")


def read_keys(path, key_cols, max_rows):
    delimiter = "\t" if path.lower().endswith(".tsv") else ","
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=delimiter)
        try:
            header = [h.strip() for h in next(reader)]
        except (StopIteration, UnicodeDecodeError, csv.Error):
            raise CliError("Refused: a file is empty or not readable UTF-8 delimited text.")
        for k in key_cols:
            if k not in header:
                raise CliError("Refused: key column %s is not in the header." % clean_label(k))
        idx = [header.index(k) for k in key_cols]
        keys, missing, n = [], 0, 0
        try:
            for row in reader:
                n += 1
                if n > max_rows:
                    raise CliError("Refused: more than --max-rows rows.")
                vals = tuple((row[i] if i < len(row) else "") for i in idx)
                if any(is_missing(v) for v in vals):
                    missing += 1
                    keys.append(None)
                else:
                    keys.append(vals)
        except (UnicodeDecodeError, csv.Error):
            raise CliError("Refused: a file is not readable UTF-8 delimited text.")
    return keys, missing


def fold(key):
    return tuple(v.strip().casefold() for v in key)


def zero_fold(key):
    return tuple(v.strip().casefold().lstrip("0") or "0" for v in key)


def analyse(left, right, expect):
    lcount = Counter(k for k in left if k is not None)
    rcount = Counter(k for k in right if k is not None)
    result = {
        "left_rows": len(left), "right_rows": len(right),
        "left_distinct_keys": len(lcount), "right_distinct_keys": len(rcount),
        "left_rows_with_missing_key": sum(1 for k in left if k is None),
        "right_rows_with_missing_key": sum(1 for k in right if k is None),
        "left_keys_repeated": sum(1 for v in lcount.values() if v > 1),
        "right_keys_repeated": sum(1 for v in rcount.values() if v > 1),
    }
    matched_left_rows = sum(v for k, v in lcount.items() if k in rcount)
    unmatched_left = {k: v for k, v in lcount.items() if k not in rcount}
    unmatched_right = [k for k in rcount if k not in lcount]
    result["left_rows_matched"] = matched_left_rows
    result["left_rows_unmatched"] = sum(unmatched_left.values()) + result["left_rows_with_missing_key"]
    result["right_keys_unmatched"] = len(unmatched_right)
    inner = sum(v * rcount[k] for k, v in lcount.items() if k in rcount)
    left_join = inner + result["left_rows_unmatched"]
    result["rows_after_inner_join"] = inner
    result["rows_after_left_join"] = left_join
    result["left_join_row_change"] = left_join - len(left)
    # Cardinality: left side unique means "one" on the left, and so on.
    left_one = result["left_keys_repeated"] == 0
    right_one = result["right_keys_repeated"] == 0
    observed = ("one" if left_one else "many") + "-to-" + ("one" if right_one else "many")
    result["observed_cardinality"] = observed
    result["expected_cardinality"] = expect
    # Proposals for unmatched keys, counted but never applied.
    right_fold = {fold(k) for k in rcount}
    right_zero = {zero_fold(k) for k in rcount}
    case_ws = zeros = 0
    for k, v in unmatched_left.items():
        if fold(k) in right_fold:
            case_ws += v
        elif zero_fold(k) in right_zero:
            zeros += v
    result["proposals_not_applied"] = {
        "rows_that_match_after_trim_and_case_fold": case_ws,
        "rows_that_match_after_restoring_leading_zeros": zeros,
        "rows_with_no_partner_either_way": result["left_rows_unmatched"] - result["left_rows_with_missing_key"] - case_ws - zeros,
    }
    problems = []
    # An expectation names the side that must be unique. A side that happens to be unique where
    # "many" was allowed is fine (a lookup whose left keys are all distinct is still many-to-one).
    needs_left_unique = expect in ("one-to-one", "one-to-many")
    needs_right_unique = expect in ("one-to-one", "many-to-one")
    broken = []
    if needs_left_unique and not left_one:
        broken.append("left")
    if needs_right_unique and not right_one:
        broken.append("right")
    if broken:
        problems.append("The join is %s, not the expected %s: a key is repeated on the %s side, which should be unique, so rows multiply."
                        % (observed, expect, " and ".join(broken)))
    if result["left_rows_with_missing_key"] or result["right_rows_with_missing_key"]:
        problems.append("Rows with a missing key never match; decide whether they are excluded or repaired.")
    result["problems"] = problems
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description="Check join cardinality and unmatched keys. Counts only.")
    p.add_argument("--left", required=True)
    p.add_argument("--right", required=True)
    p.add_argument("--left-key", required=True)
    p.add_argument("--right-key", required=True)
    p.add_argument("--expect", choices=EXPECT, required=True)
    p.add_argument("--allow-unmatched", action="store_true",
                   help="accept left rows with no partner after each one has been explained; without it they fail the check")
    p.add_argument("--root", default=".")
    p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    p.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    args = p.parse_args(argv)
    try:
        lk = [k.strip() for k in args.left_key.split(",") if k.strip()]
        rk = [k.strip() for k in args.right_key.split(",") if k.strip()]
        if not lk or len(lk) != len(rk):
            raise CliError("Refused: --left-key and --right-key must name the same number of columns.")
        max_rows = bounded_rows(args.max_rows)
        lpath = checked_input_file(args.left, args.root, args.max_bytes, {".csv", ".tsv"})
        rpath = checked_input_file(args.right, args.root, args.max_bytes, {".csv", ".tsv"})
        left, _ = read_keys(lpath, lk, max_rows)
        right, _ = read_keys(rpath, rk, max_rows)
    except CliError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    result = analyse(left, right, args.expect)
    if result["left_rows_unmatched"] and not args.allow_unmatched:
        result["problems"].append("%d left rows have no partner. Explain each class of unmatched key, then re-run with --allow-unmatched to record that they were accepted." % result["left_rows_unmatched"])
    result["unmatched_accepted"] = bool(result["left_rows_unmatched"] and args.allow_unmatched)
    result["result"] = "fail" if result["problems"] else "pass"
    emit_json(result)
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())

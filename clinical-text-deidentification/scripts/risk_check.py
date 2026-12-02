# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the clinical-text-deidentification skill for Biorouter.
"""
Counts how many rows of a released table share each combination of quasi-identifier
columns (k-anonymity), and how many cells of a counts table are small. Run it on the
table that is about to be released, after de-identification, to see how easily a row
could be singled out by what remains.

  python3 -I risk_check.py TABLE.csv --columns '#2,#3,#5' [--k 5] [--delimiter ,]
  python3 -I risk_check.py TABLE.csv --count-column '#4' [--small 11]

Columns are named by position (#1 is the first). Prints counts only: the number of
rows, the number of groups, the smallest group, how many groups and rows fall below k,
and for a counts column how many cells are under the threshold. It never prints a
column name or a value. It makes no network calls and writes nothing.

This is a coarse screen of the columns the person names. It cannot see a combination of
columns the person leaves out, free text in any column, or what an outside data set
adds, and a pass is not a finding that a table is de-identified.
"""

from __future__ import annotations

import socket
import sys


def _network_disabled(*_a, **_k):
    raise OSError("network access is disabled in risk_check.py")


for _n in ("create_connection", "getaddrinfo", "gethostbyname", "gethostbyname_ex", "gethostbyaddr", "socketpair"):
    setattr(socket, _n, _network_disabled)
for _n in ("connect", "connect_ex", "sendto", "sendmsg", "bind"):
    setattr(socket.socket, _n, _network_disabled)

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import csv  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
from collections import Counter  # noqa: E402

MAX_BYTES = 200 * 1024 * 1024
MAX_ROWS = 5_000_000


def _cols(spec: str) -> list[int]:
    picked = []
    for part in spec.split(","):
        m = re.fullmatch(r"\s*#(\d+)\s*", part)
        if not m or int(m.group(1)) < 1:
            raise ValueError
        picked.append(int(m.group(1)) - 1)
    if not picked or len(set(picked)) != len(picked):
        raise ValueError
    return picked


def main(argv=None) -> int:  # the whole command
    ap = argparse.ArgumentParser(prog="risk_check.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("table")
    ap.add_argument("--columns", help="quasi-identifier columns by position, such as '#2,#3,#5'")
    ap.add_argument("--count-column", help="a column of counts by position, such as '#4'")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--small", type=int, default=11, help="cells below this are small (default 11)")
    ap.add_argument("--delimiter", default=",")
    ap.add_argument("--no-header", action="store_true")
    args = ap.parse_args(argv)
    try:
        if bool(args.columns) == bool(args.count_column):
            print(json.dumps({"event": "refused", "reason": "give --columns or --count-column, not both"}))
            return 2
        if args.k < 2:
            print(json.dumps({"event": "refused", "reason": "k must be 2 or more"}))
            return 2
        path = os.path.abspath(args.table)
        if os.path.islink(path) or not os.path.isfile(path) or os.path.getsize(path) > MAX_BYTES:
            print(json.dumps({"event": "refused", "reason": "the table is missing, a link or too large"}))
            return 2
        delim = "\t" if args.delimiter in ("tab", "\\t") else args.delimiter
        if len(delim) != 1:
            print(json.dumps({"event": "refused", "reason": "the delimiter is one character"}))
            return 2
        want = _cols(args.columns or args.count_column)
        groups: Counter = Counter()
        small = tiny = non_numeric = rows = 0
        with open(path, newline="", encoding="utf-8") as f:
            rd = csv.reader(f, delimiter=delim)
            if not args.no_header:
                next(rd, None)
            for row in rd:
                rows += 1
                if rows > MAX_ROWS:
                    print(json.dumps({"event": "refused", "reason": "too many rows; nothing is cut"}))
                    return 2
                if max(want) >= len(row):
                    print(json.dumps({"event": "refused", "reason": "a named column is missing from a row"}))
                    return 2
                if args.columns:
                    groups[tuple(row[i].strip().casefold() for i in want)] += 1
                else:
                    try:
                        v = float(row[want[0]].replace(",", ""))
                    except ValueError:
                        non_numeric += 1
                        continue
                    if 0 < v < args.small:
                        small += 1
                    if 0 < v < 5:
                        tiny += 1
        if args.columns:
            low = [n for n in groups.values() if n < args.k]
            print(json.dumps({"event": "k_anonymity", "rows": rows, "groups": len(groups),
                              "smallest_group": min(groups.values()) if groups else 0,
                              "groups_below_k": len(low), "rows_in_groups_below_k": sum(low), "k": args.k,
                              "unique_rows": sum(1 for n in groups.values() if n == 1),
                              "note": "A coarse screen of the named columns only. A pass is not a finding that the table is de-identified."}))
        else:
            print(json.dumps({"event": "small_cells", "rows": rows, "cells_below_threshold": small,
                              "threshold": args.small, "cells_below_5": tiny, "non_numeric_cells": non_numeric,
                              "note": "Counts only. Suppress or combine small cells before release; a pass is not a finding that the table is de-identified."}))
        return 0
    except ValueError:
        print(json.dumps({"event": "refused", "reason": "columns are written like '#2,#3'"}))
        return 2
    except Exception as err:  # broad on purpose: a message can carry a value
        print(json.dumps({"event": "error", "error": type(err).__name__}))
        return 5


if __name__ == "__main__":
    sys.exit(main())

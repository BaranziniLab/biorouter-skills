#!/usr/bin/env python3
"""Describe the structure of a data file without printing any row.

Prints, for each column: an inferred type, the number of missing values, the
number of distinct values and, for a short categorical column, the levels whose
count meets the threshold. It never prints a data row, a minimum, a maximum, a
quantile or a free-text value. Run it before opening a file in a chat whose
model is not private.

Usage:
  python3 -I profile_columns.py data.csv [--threshold 11] [--delimiter ,]

Standard library only.
"""
import argparse
import csv
import re
import sys
from collections import Counter
from datetime import datetime

MISSING = {"", "na", "n/a", "nan", "null", "none", "."}
ID_NAME = re.compile(
    r"(^|[^a-z])(name|first|last|surname|mrn|ssn|dob|birth|address|street|zip|postal|phone|tel|email|"
    r"lat|lon|lng|latitude|longitude|patient_?id|person_?id|npi|account|license|vin|ip)([^a-z]|$)", re.I)


def kind(values):
    ints = floats = dates = 0
    for v in values:
        try:
            int(v)
            ints += 1
            continue
        except ValueError:
            pass
        try:
            float(v)
            floats += 1
            continue
        except ValueError:
            pass
        for f in ("%Y-%m-%d", "%m/%d/%Y", "%Y-%m-%dT%H:%M:%S"):
            try:
                datetime.strptime(v, f)
                dates += 1
                break
            except ValueError:
                pass
    n = len(values)
    if n == 0:
        return "empty"
    if ints == n:
        return "integer"
    if ints + floats == n:
        return "number"
    if dates == n:
        return "date"
    return "text"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--threshold", type=int, default=11)
    ap.add_argument("--delimiter", default=",")
    ap.add_argument("--max-levels", type=int, default=25)
    a = ap.parse_args()
    t = a.threshold
    try:
        fh = open(a.path, newline="", encoding="utf-8-sig")
    except OSError as exc:
        sys.exit("error: cannot open the file: %s" % exc.strerror)
    with fh:
        rd = csv.reader(fh, delimiter=a.delimiter)
        head = next(rd, None)
        if not head:
            sys.exit("error: empty file")
        cols = [[] for _ in head]
        nrows = 0
        for row in rd:
            nrows += 1
            for i in range(len(head)):
                cols[i].append(row[i].strip() if i < len(row) else "")
    print("rows: %d; columns: %d" % (nrows, len(head)))
    print("threshold for showing a count: %d" % t)
    print()
    for name, vals in zip(head, cols):
        present = [v for v in vals if v.lower() not in MISSING]
        miss = len(vals) - len(present)
        distinct = Counter(present)
        k = kind(present)
        listed = k in ("text", "integer") and 0 < len(distinct) <= a.max_levels and not ID_NAME.search(name)
        pool = []
        rest = []
        pool_total = 0
        if listed:
            # Cells are the levels and, when present, the missing values. Every cell below the
            # threshold goes into one pool. The pool must hold at least two cells and reach the
            # threshold, otherwise "rows" minus the shown counts would give a hidden count exactly,
            # so the smallest shown cells are folded in until it does.
            cells = [(c, lv) for lv, c in distinct.items()]
            if miss > 0:
                cells.append((miss, None))
            cells.sort(key=lambda x: (x[0], str(x[1])))
            pool = [x for x in cells if x[0] < t]
            rest = [x for x in cells if x[0] >= t]
            while pool and (len(pool) < 2 or sum(x[0] for x in pool) < t) and rest:
                pool.append(rest.pop(0))
            pool_total = sum(x[0] for x in pool)
            if miss == 0:
                miss_txt = "0"
            elif any(x[1] is None for x in pool):
                miss_txt = "counted in the combined line below"
            else:
                miss_txt = str(miss)
        else:
            miss_txt = "0" if miss == 0 else (str(miss) if miss >= t else "<%d" % t)
        flag = "  [name looks like an identifier or location: do not stratify or print it]" if ID_NAME.search(name) else ""
        print("- %s: %s; missing %s; %d distinct%s" % (name, k, miss_txt, len(distinct), flag))
        if listed:
            shown = sorted(((lv, c) for c, lv in rest if lv is not None), key=lambda x: (-x[1], x[0]))
            for lv, c in shown:
                print("    %s: %d" % (lv, c))
            if pool:
                print("    other levels and missing, combined: %s" % (str(pool_total) if pool_total >= t else "<%d" % t))
        elif k in ("number", "date"):
            print("    values, range and quantiles withheld")


if __name__ == "__main__":
    main()

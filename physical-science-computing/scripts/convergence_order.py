#!/usr/bin/env python3
"""Estimate the observed order of convergence from a refinement study.

Input is a CSV file with two columns, step size (or cell size, or 1/N) and the
computed value, one row per refinement, finest last. Steps must shrink by a
constant ratio for the three-level estimate; use --exact when the true value is
known and the ratio is not constant.

The tool only reads the file you name, runs no model and needs only the Python
standard library. It reports numbers; it does not decide whether a study passed.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys

MAX_ROWS = 64
MAX_BYTES = 1_000_000


def read_rows(path: str) -> list[tuple[float, float]]:
    with open(path, "r", encoding="utf-8", newline="") as handle:
        text = handle.read(MAX_BYTES + 1)
    if len(text) > MAX_BYTES:
        raise SystemExit("input is larger than 1 MB")
    rows = []
    for line in csv.reader(text.splitlines()):
        if not line or line[0].strip().startswith("#"):
            continue
        try:
            h, v = float(line[0]), float(line[1])
        except (ValueError, IndexError):
            continue  # a header line
        if not (math.isfinite(h) and math.isfinite(v)) or h <= 0:
            raise SystemExit("every step size must be positive and finite, every value finite")
        rows.append((h, v))
    if not 3 <= len(rows) <= MAX_ROWS:
        raise SystemExit(f"need between 3 and {MAX_ROWS} data rows, found {len(rows)}")
    hs = [r[0] for r in rows]
    if any(a <= b for a, b in zip(hs, hs[1:])):
        raise SystemExit("step sizes must strictly decrease, coarsest first")
    return rows


def analyse(rows, exact=None, ratio_tol=0.02):
    out = {"levels": len(rows), "triples": []}
    for (h1, v1), (h2, v2), (h3, v3) in zip(rows, rows[1:], rows[2:]):
        r12, r23 = h1 / h2, h2 / h3
        entry = {"h": [h1, h2, h3], "ratio": [r12, r23]}
        if abs(r12 - r23) / r12 > ratio_tol:
            entry["note"] = "refinement ratio is not constant; three-level order skipped"
        else:
            d12, d23 = v1 - v2, v2 - v3
            if d12 == 0 or d23 == 0 or d12 * d23 < 0:
                entry["note"] = "differences are zero or change sign; the study is not in the asymptotic range"
            else:
                r = math.sqrt(r12 * r23)
                p = math.log(d12 / d23) / math.log(r)
                entry["observed_order"] = p
                entry["richardson_value"] = v3 - d23 / (r**p - 1.0)
        out["triples"].append(entry)
    if exact is not None:
        errs = [abs(v - exact) for _, v in rows]
        out["errors"] = errs
        pairs = []
        for (h1, _), (h2, _), e1, e2 in zip(rows, rows[1:], errs, errs[1:]):
            if e1 > 0 and e2 > 0:
                pairs.append(math.log(e1 / e2) / math.log(h1 / h2))
        out["order_from_exact"] = pairs
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("csv_file", help="CSV with columns: step_size,value (coarsest first)")
    ap.add_argument("--exact", type=float, default=None, help="true value, if known")
    args = ap.parse_args(argv)
    json.dump(analyse(read_rows(args.csv_file), args.exact), sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()

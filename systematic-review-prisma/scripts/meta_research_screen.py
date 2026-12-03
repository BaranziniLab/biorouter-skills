#!/usr/bin/env python3
"""Two descriptive screens for a set of reported p-values: a caliper test and a p-curve shape count.

These describe a body of studies. They are never a verdict on one paper or one author.
A flag here means "ask for the protocol and the full set of analyses", nothing more.

Input: a table with a column p (exact reported p-values between 0 and 1).

    python3 meta_research_screen.py pvalues.csv [--caliper 0.05]
"""
import argparse
import math
import sys

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _safe import read_table


def binom_upper(k, n, p=0.5):
    """P(X >= k) for X ~ Binomial(n, p), exact."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def caliper(pvalues, width, edge=0.05):
    """Count p-values just under and just over the threshold; a surplus just under is a signal."""
    below = sum(1 for p in pvalues if edge - width * edge <= p < edge)
    above = sum(1 for p in pvalues if edge <= p < edge + width * edge)
    n = below + above
    return {"just_below": below, "just_above": above, "n": n,
            "one_sided_p": None if n == 0 else round(binom_upper(below, n), 4)}


def p_curve(pvalues):
    """Among significant p < .05, count those below .025. Evidential value predicts more below than above."""
    sig = [p for p in pvalues if 0 < p < 0.05]
    low = sum(1 for p in sig if p < 0.025)
    n = len(sig)
    return {"significant": n, "below_025": low, "between_025_and_05": n - low,
            "right_skew_p": None if n == 0 else round(binom_upper(low, n), 4),
            "left_skew_p": None if n == 0 else round(binom_upper(n - low, n), 4)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("table")
    ap.add_argument("--caliper", type=float, default=0.05, help="relative caliper width around .05")
    args = ap.parse_args(argv)
    values, bad = [], 0
    for row in read_table(args.table):
        try:
            p = float((row.get("p") or "").strip())
        except ValueError:
            bad += 1
            continue
        if 0 < p < 1:
            values.append(p)
        else:
            bad += 1
    print(f"{len(values)} usable p-values, {bad} rows skipped")
    c, pc = caliper(values, args.caliper), p_curve(values)
    print("caliper:", c)
    print("p-curve:", pc)
    if len(values) < 20:
        print("note: fewer than 20 p-values; treat both screens as uninformative")
    print("these are descriptive screens of a set; do not apply them to a single paper")
    return 0


if __name__ == "__main__":
    sys.exit(main())

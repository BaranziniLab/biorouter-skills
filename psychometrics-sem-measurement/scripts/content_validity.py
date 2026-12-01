#!/usr/bin/env python3
"""Content validity indices from an expert rating table.

Input: a CSV with one row per item and one column per expert holding a relevance
rating on the 4-point scale (1 not relevant, 2 somewhat relevant, 3 quite relevant,
4 highly relevant). A header row names the columns; the first column is the item id.

    python3 scripts/content_validity.py ratings.csv

Output (printed as a table, nothing written): for each item the item-level content
validity index I-CVI (share of experts rating 3 or 4), the modified kappa that
adjusts it for chance agreement, and Lawshe's content validity ratio when the experts
were asked an essential / not essential question instead (give --essential-column-values
to read 1 as essential). Then the scale-level S-CVI/Ave (mean of the I-CVIs).

Usage notes:
* I-CVI of 0.78 or more with six or more experts, and S-CVI/Ave of 0.90 or more, are the
  usual flags (Polit and Beck). With five or fewer experts every item needs all of them.
* The function is stdlib only and reads only the file it is given.
"""
import argparse
import csv
import math
import sys
from math import comb


def i_cvi(ratings):
    return sum(1 for r in ratings if r >= 3) / len(ratings)


def modified_kappa(n, a):
    """Kappa* of Polit, Beck and Owen: I-CVI corrected for the chance probability that
    a of n experts agree an item is relevant when each is a coin flip."""
    pc = comb(n, a) * 0.5 ** n
    icvi = a / n
    return (icvi - pc) / (1 - pc)


def lawshe_cvr(n, ne):
    return (ne - n / 2) / (n / 2)


def read(path):
    with open(path, newline="") as fh:
        rows = list(csv.reader(fh))
    header, body = rows[0], rows[1:]
    out = []
    for r in body:
        if not any(c.strip() for c in r):
            continue
        vals = []
        for c in r[1:]:
            c = c.strip()
            if c == "":
                continue  # an expert who skipped the item does not count for it
            vals.append(float(c))
        out.append((r[0], vals))
    return header, out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("csv")
    p.add_argument("--essential", action="store_true",
                   help="read the ratings as essential (1) or not (0) and report Lawshe's CVR")
    a = p.parse_args(argv)
    header, items = read(a.csv)
    if not items:
        print("no items found", file=sys.stderr)
        return 2
    print("item\texperts\t" + ("essential\tCVR" if a.essential else "I-CVI\tkappa*\tflag"))
    icvis = []
    for name, vals in items:
        n = len(vals)
        if a.essential:
            ne = sum(1 for v in vals if v == 1)
            print(f"{name}\t{n}\t{ne}\t{lawshe_cvr(n, ne):.2f}")
            continue
        agree = sum(1 for v in vals if v >= 3)
        ic = agree / n
        icvis.append(ic)
        k = modified_kappa(n, agree)
        need = 1.0 if n <= 5 else 0.78
        flag = "keep" if ic >= need else "revise or drop"
        print(f"{name}\t{n}\t{ic:.2f}\t{k:.2f}\t{flag}")
    if not a.essential:
        print(f"S-CVI/Ave\t\t{sum(icvis) / len(icvis):.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

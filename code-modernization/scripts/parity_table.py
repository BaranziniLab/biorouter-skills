#!/usr/bin/env python3
"""Build a parity table from two implementations of the same analysis.

    python3 parity_table.py A.csv B.csv [--label-a Stata] [--label-b R]
        [--equivalent notes.csv] [--out parity.md] [--rtol-coef 1e-6] [--rtol-se 1e-4]
        [--rtol-p 1e-3] [--rtol-fit 1e-6] [--atol 1e-10] [--equivalent-rtol 0.01]

Each input is a CSV with the columns `quantity,value`. The quantity name starts with
its kind, then a colon:

    n:obs              a sample size or count     must match exactly
    coef:treatment     a coefficient              relative tolerance --rtol-coef
    se:treatment       a standard error           relative tolerance --rtol-se
    p:treatment        a p-value                  relative tolerance --rtol-p, and flagged
                                                  when the two values lie on either side of
                                                  0.01, 0.05 or 0.10
    fit:r2             a fit statistic            relative tolerance --rtol-fit

A value of `.`, `NA`, `NaN` or an empty cell is missing. For `se:`, `p:` and `fit:` two
missing values agree (a quantity neither tool defines); for `n:` and `coef:` a value missing on
both sides is a DISCREPANT, because a count or coefficient that neither run produced means the
comparison did not happen. One missing value against a number is always a discrepancy.

Each quantity gets a class:

    EXACT        identical (the same text, or the same number)
    NUMERICAL    different, and within the stated tolerance
    EQUIVALENT   different by a convention a person has named in --equivalent
                 (a CSV with `quantity,reason`; the reason is required) and still within
                 --equivalent-rtol, so an excuse cannot hide a real difference
    DISCREPANT   outside the tolerance and not explained
    ONE-SIDED    present in only one file

A relative tolerance above 0.01 (including --equivalent-rtol), or an absolute tolerance
above 1e-6, is refused: that is a different result, not rounding. A p-value pair that lies on
either side of 0.01, 0.05 or 0.10 is always DISCREPANT, whatever the tolerance or any named
convention: it changes the verdict. Two files that share no quantity, or hold no `n:` row,
are refused with exit status 2, because a comparison that compared nothing is not parity. A
count or coefficient missing on both sides is a DISCREPANT, not an EXACT. The table is written to standard output (and to --out). Exit status: 0 when no quantity is
DISCREPANT or ONE-SIDED, 1 otherwise, 2 for unreadable or invalid input. Written for
Biorouter, with only the Python 3 standard library.
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

MISSING = {"", ".", "NA", "N/A", "NaN", "nan", "NULL", "null"}
KINDS = ("n", "coef", "se", "p", "fit")
THRESHOLDS = (0.01, 0.05, 0.10)


def read(path: str) -> dict[str, str]:
    out: dict[str, str] = {}
    with open(path, newline="", encoding="utf-8") as fh:
        r = csv.DictReader(fh)
        if not r.fieldnames or "quantity" not in r.fieldnames or "value" not in r.fieldnames:
            raise ValueError(f"{path}: needs the columns quantity,value")
        for i, row in enumerate(r, start=2):
            q = (row["quantity"] or "").strip()
            if not q:
                continue
            if q.split(":", 1)[0] not in KINDS or ":" not in q:
                raise ValueError(f"{path} line {i}: quantity {q!r} must start with one of {', '.join(k + ':' for k in KINDS)}")
            if q in out:
                raise ValueError(f"{path} line {i}: quantity {q!r} appears twice")
            out[q] = (row["value"] or "").strip()
    return out


def number(text: str) -> float | None:
    """The value, or None for a missing one; raises ValueError for text that is neither."""
    if text in MISSING:
        return None
    v = float(text)
    return None if math.isnan(v) else v


def rel(a: float, b: float) -> float:
    d = abs(a - b)
    s = max(abs(a), abs(b))
    return 0.0 if d == 0 else (d / s if s else math.inf)


def classify(q: str, ta: str, tb: str, tol: dict[str, float], atol: float, equiv: dict[str, str], eq_rtol: float):
    kind = q.split(":", 1)[0]
    try:
        a, b = number(ta), number(tb)
    except ValueError:
        return "DISCREPANT", "", "", "value is not a number", ""
    if a is None and b is None:
        if kind in ("n", "coef"):
            return "DISCREPANT", "", "", "missing on both sides", "a count or coefficient neither run produced is not a match"
        return "EXACT", "", "", "both missing", ""
    if a is None or b is None:
        return "DISCREPANT", "", "", "missing on one side", ""
    diff, r = abs(a - b), rel(a, b)
    if kind == "n":
        return ("EXACT", diff, r, "exact", "") if a == b else ("DISCREPANT", diff, r, "exact", "a count must match exactly")
    flag = ""
    if kind == "p":
        flag = "straddles " + "/".join(str(t) for t in THRESHOLDS if (a - t) * (b - t) < 0) if any((a - t) * (b - t) < 0 for t in THRESHOLDS) else ""
    limit = tol[kind]
    desc = f"rel {limit:g}, abs {atol:g}"
    if a == b:
        return "EXACT", diff, r, desc, flag
    if flag and a != b:
        return "DISCREPANT", diff, r, desc, flag + "; the two values lead to different conclusions"
    if diff <= atol or r <= limit:
        return "NUMERICAL", diff, r, desc, flag
    if q in equiv and r <= eq_rtol and not flag:
        return "EQUIVALENT", diff, r, f"named convention, rel {eq_rtol:g}", (equiv[q] + ("; " + flag if flag else ""))
    return "DISCREPANT", diff, r, desc, flag


def fmt(v) -> str:
    return "" if v == "" else f"{v:.3g}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--label-a", default="A")
    ap.add_argument("--label-b", default="B")
    ap.add_argument("--equivalent")
    ap.add_argument("--out")
    ap.add_argument("--rtol-coef", type=float, default=1e-6)
    ap.add_argument("--rtol-se", type=float, default=1e-4)
    ap.add_argument("--rtol-p", type=float, default=1e-3)
    ap.add_argument("--rtol-fit", type=float, default=1e-6)
    ap.add_argument("--atol", type=float, default=1e-10)
    ap.add_argument("--equivalent-rtol", type=float, default=0.01)
    a = ap.parse_args()
    tol = {"coef": a.rtol_coef, "se": a.rtol_se, "p": a.rtol_p, "fit": a.rtol_fit}
    if any(v > 0.01 for v in (*tol.values(), a.equivalent_rtol)) or a.atol > 1e-6:
        print("parity_table: a relative tolerance above 0.01 (--equivalent-rtol included) or an absolute one above 1e-6 is refused; that is a different result, not rounding", file=sys.stderr)
        return 2
    try:
        da, db = read(a.a), read(a.b)
        equiv: dict[str, str] = {}
        if a.equivalent:
            with open(a.equivalent, newline="", encoding="utf-8") as fh:
                for i, row in enumerate(csv.DictReader(fh), start=2):
                    q, why = (row.get("quantity") or "").strip(), (row.get("reason") or "").strip()
                    if not q or not why:
                        raise ValueError(f"{a.equivalent} line {i}: both quantity and reason are required")
                    equiv[q] = why
    except (OSError, ValueError, UnicodeDecodeError, csv.Error) as e:
        print(f"parity_table: {e}", file=sys.stderr)
        return 2

    if not (set(da) & set(db)):
        print("parity_table: the two files share no quantity, so nothing was compared; check the export", file=sys.stderr)
        return 2
    if not any(q.startswith("n:") for q in set(da) | set(db)):
        print("parity_table: neither file has an n: row; a parity run needs at least one sample size or count to show the same data was analysed", file=sys.stderr)
        return 2
    rows, counts = [], {}
    order = {k: i for i, k in enumerate(KINDS)}
    for q in sorted(set(da) | set(db), key=lambda s: (order[s.split(":", 1)[0]], s)):
        if q not in da or q not in db:
            cls, diff, r, tolerance, note = "ONE-SIDED", "", "", "", f"only in {a.label_a if q in da else a.label_b}"
        else:
            cls, diff, r, tolerance, note = classify(q, da[q], db[q], tol, a.atol, equiv, a.equivalent_rtol)
        counts[cls] = counts.get(cls, 0) + 1
        rows.append(f"| {q} | {da.get(q, '')} | {db.get(q, '')} | {fmt(diff)} | {fmt(r)} | {tolerance} | {cls} | {note} |")
    text = "\n".join([
        f"| Quantity | {a.label_a} | {a.label_b} | Abs diff | Rel diff | Tolerance | Class | Note |",
        "|---|---|---|---|---|---|---|---|",
        *rows, "",
        "Summary: " + ", ".join(f"{k} {counts[k]}" for k in ("EXACT", "NUMERICAL", "EQUIVALENT", "DISCREPANT", "ONE-SIDED") if k in counts),
    ])
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    return 1 if counts.get("DISCREPANT") or counts.get("ONE-SIDED") else 0


if __name__ == "__main__":
    sys.exit(main())

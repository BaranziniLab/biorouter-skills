#!/usr/bin/env python3
"""Stratified disparity table from aggregate counts, with small-cell suppression.

Input is a CSV of counts, one row per group (or per cell of two group
variables): the group column(s), an events column and an n column. The script
never reads person-level rows. It refuses a file that looks person-level.

What it does:
  1. Sums repeated rows, builds the margins (every group's total, each level of
     the second variable, the grand total).
  2. Primary suppression: a cell is suppressed when n, events or non-events is
     below the threshold (zero counts included unless --report-zero).
  3. Complementary suppression across BOTH dimensions and every margin: a line
     (a row, a column, the totals) that would leave exactly one suppressed cell
     gets a second one, repeated until no line can be solved by subtraction.
  4. Derived values (rate, interval, difference, ratio, index) are computed
     only from cells that stay shown, so a suppressed count cannot be recovered
     from a rate and its denominator.

Usage:
  python3 -I equity_table.py counts.csv --group race [--group2 sex]
      [--events events] [--n n] [--threshold 11] [--reference LEVEL]
      [--ordered] [--report-zero] [--out table.csv]

Standard library only. Output is the table on standard output (and --out).
Group labels are never altered; counts that are suppressed are never printed.
"""
import argparse
import csv
import math
import sys

Z = 1.959963984540054
STAR = "*"


def fail(msg):
    sys.stderr.write("error: " + msg + "\n")
    sys.exit(2)


def wilson(x, n):
    p = x / n
    d = 1 + Z * Z / n
    centre = (p + Z * Z / (2 * n)) / d
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return p, max(0.0, centre - half), min(1.0, centre + half)


def newcombe_diff(x1, n1, x2, n2):
    p1, l1, u1 = wilson(x1, n1)
    p2, l2, u2 = wilson(x2, n2)
    d = p1 - p2
    lo = d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    hi = d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    return d, lo, hi


def log_ratio(x1, n1, x2, n2):
    if x1 == 0 or x2 == 0:
        return None
    rr = (x1 / n1) / (x2 / n2)
    se = math.sqrt(1 / x1 - 1 / n1 + 1 / x2 - 1 / n2)
    return rr, math.exp(math.log(rr) - Z * se), math.exp(math.log(rr) + Z * se)


def read_counts(path, g1, g2, ecol, ncol):
    try:
        fh = open(path, newline="", encoding="utf-8-sig")
    except OSError as exc:
        fail("cannot open the input file: %s" % exc.strerror)
    with fh:
        rd = csv.DictReader(fh)
        need = [g1, ecol, ncol] + ([g2] if g2 else [])
        missing = [c for c in need if c not in (rd.fieldnames or [])]
        if missing:
            fail("missing column(s): %s (found: %s)" % (", ".join(missing), ", ".join(rd.fieldnames or [])))
        cells = {}
        sizes = []
        for i, row in enumerate(rd, start=2):
            try:
                n = int(row[ncol])
                e = int(row[ecol])
            except (TypeError, ValueError):
                fail("line %d: n and events must be whole numbers" % i)
            if n < 0 or e < 0 or e > n:
                fail("line %d: need 0 <= events <= n" % i)
            key = (row[g1].strip(),) + ((row[g2].strip(),) if g2 else ())
            a = cells.setdefault(key, [0, 0])
            a[0] += n
            a[1] += e
            sizes.append(n)
    if not cells:
        fail("no data rows")
    sizes.sort()
    if len(sizes) >= 10 and sizes[len(sizes) // 2] <= 1:
        fail("this file looks person-level (most rows have n of 1). Aggregate it first with a "
             "script that prints counts only, then run this tool on the counts.")
    return cells


def build(cells, k):
    levels = [sorted({key[i] for key in cells}) for i in range(k)]
    full = {}
    if k == 1:
        for a in levels[0]:
            full[(a,)] = list(cells.get((a,), [0, 0]))
    else:
        for a in levels[0]:
            for b in levels[1]:
                full[(a, b)] = list(cells.get((a, b), [0, 0]))
    out = dict(full)
    if k == 1:
        out[(STAR,)] = [sum(v[0] for v in full.values()), sum(v[1] for v in full.values())]
    else:
        for a in levels[0]:
            out[(a, STAR)] = [sum(full[(a, b)][0] for b in levels[1]), sum(full[(a, b)][1] for b in levels[1])]
        for b in levels[1]:
            out[(STAR, b)] = [sum(full[(a, b)][0] for a in levels[0]), sum(full[(a, b)][1] for a in levels[0])]
        out[(STAR, STAR)] = [sum(v[0] for v in full.values()), sum(v[1] for v in full.values())]
    return levels, out


def lines_of(levels, k):
    """Every sum relationship: the cells of a line add up to its margin."""
    if k == 1:
        return [[(a,) for a in levels[0]] + [(STAR,)]]
    out = []
    for a in levels[0]:
        out.append([(a, b) for b in levels[1]] + [(a, STAR)])
    for b in levels[1]:
        out.append([(a, b) for a in levels[0]] + [(STAR, b)])
    out.append([(a, STAR) for a in levels[0]] + [(STAR, STAR)])
    out.append([(STAR, b) for b in levels[1]] + [(STAR, STAR)])
    return out


def is_small(n, e, t, report_zero):
    for c in (n, e, n - e):
        if c < t and not (report_zero and c == 0):
            return True
    return False


def suppress(table, levels, k, t, report_zero):
    status = {}
    for key, (n, e) in table.items():
        if is_small(n, e, t, report_zero):
            status[key] = "suppressed (small)"
    lines = lines_of(levels, k)
    changed = True
    while changed:
        changed = False
        for line in lines:
            hidden = [c for c in line if c in status]
            if len(hidden) == 1:
                shown = [c for c in line if c not in status]
                if not shown:
                    continue
                pick = min(shown, key=lambda c: (table[c][0], c))
                status[pick] = "suppressed (complementary)"
                changed = True
    return status


def recoverable_lines(status, levels, k):
    """Lines with exactly one suppressed cell: a cell solvable by subtraction."""
    return [line for line in lines_of(levels, k) if sum(1 for c in line if c in status) == 1]


def fmt(x, nd=2):
    return "" if x is None else ("%.*f" % (nd, x))


def ordered_indices(levels0, table, status, tag):
    """Slope and relative index of inequality and the concentration index.

    Groups are taken in file order, most disadvantaged first (the order of the
    first appearance in the counts file is kept by the caller).
    """
    rows = [(a, table[(a,) + tag][0], table[(a,) + tag][1]) for a in levels0]
    if any(((a,) + tag) in status for a in levels0):
        return None
    if any(r[1] == 0 for r in rows):
        return None
    tot = sum(r[1] for r in rows)
    mu = sum(r[2] for r in rows) / tot
    cum, pts = 0.0, []
    for a, n, e in rows:
        p = n / tot
        pts.append((cum + p / 2, e / n, p))
        cum += p
    sw = sum(w for _, _, w in pts)
    mx = sum(x * w for x, _, w in pts) / sw
    my = sum(y * w for _, y, w in pts) / sw
    sxx = sum(w * (x - mx) ** 2 for x, _, w in pts)
    if sxx == 0:
        return None
    slope = sum(w * (x - mx) * (y - my) for x, y, w in pts) / sxx
    icpt = my - slope * mx
    f0, f1 = icpt, icpt + slope
    rii = f1 / f0 if f0 > 0 and f1 > 0 else None
    conc = 2.0 / mu * sum(w * y * x for x, y, w in pts) - 1.0 if mu > 0 else None
    return slope, rii, conc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("counts")
    ap.add_argument("--group", required=True, help="column holding the comparison groups")
    ap.add_argument("--group2", help="second stratifying column (stratified reporting)")
    ap.add_argument("--events", default="events")
    ap.add_argument("--n", default="n")
    ap.add_argument("--threshold", type=int, default=11,
                    help="smallest count that may be shown (default 11; use the data source's rule if stricter)")
    ap.add_argument("--reference", help="reference level of --group (default: the largest group, or the last shown group with --ordered)")
    ap.add_argument("--ordered", action="store_true",
                    help="--group levels are ordered, most disadvantaged first: add SII, RII and concentration index")
    ap.add_argument("--report-zero", action="store_true", help="allow zero counts to be shown")
    ap.add_argument("--out", help="also write the table to this CSV file")
    args = ap.parse_args()
    if args.threshold < 2:
        fail("the threshold must be at least 2")
    k = 2 if args.group2 else 1
    cells = read_counts(args.counts, args.group, args.group2, args.events, args.n)
    first_seen = []
    with open(args.counts, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            v = row[args.group].strip()
            if v not in first_seen:
                first_seen.append(v)
    levels, table = build(cells, k)
    if args.ordered:
        levels[0] = [a for a in first_seen if a in levels[0]]
    status = suppress(table, levels, k, args.threshold, args.report_zero)
    if recoverable_lines(status, levels, k):
        fail("internal check failed: a suppressed cell is still recoverable by subtraction")
    ref = args.reference
    if ref is None:
        shown0 = [a for a in levels[0] if ((a,) + ((STAR,) if k == 2 else ())) not in status]
        if not shown0:
            fail("every group is suppressed; coarsen the categories before comparing")
        if args.ordered:
            ref = shown0[-1]  # the least disadvantaged shown group
        else:
            ref = max(shown0, key=lambda a: table[(a,) + ((STAR,) if k == 2 else ())][0])
    elif ref not in levels[0]:
        fail("the reference level is not a level of --group")

    header = [args.group] + ([args.group2] if k == 2 else []) + [
        "n", "events", "rate_per_100", "ci_low", "ci_high",
        "rate_diff_per_100", "diff_low", "diff_high", "rate_ratio", "ratio_low", "ratio_high",
        "reference", "status"]
    order = []
    tails = levels[1] + [STAR] if k == 2 else [None]
    for tail in tails:
        for a in levels[0] + [STAR]:
            key = (a,) if k == 1 else (a, tail)
            if k == 1 and a == STAR:
                key = (STAR,)
            order.append(key)
    seen, rows = set(), []
    for key in order:
        if key in seen or key not in table:
            continue
        seen.add(key)
        label = "All" if key[0] == STAR else key[0]
        row = [label] + (["All" if key[1] == STAR else key[1]] if k == 2 else [])
        if key in status:
            row += ["", "", "", "", "", "", "", "", "", "", "", "", status[key]]
        elif table[key][0] == 0:
            row += ["0", "0", "", "", "", "", "", "", "", "", "", "no observations", "shown"]
        else:
            n, e = table[key]
            p, lo, hi = wilson(e, n)
            refkey = (ref,) + key[1:]
            d = rr = None
            note = ""
            if key[0] == STAR:
                note = "overall"
            elif key[0] == ref:
                note = "reference"
            elif refkey in status:
                note = "reference suppressed"
            elif table[refkey][0] == 0:
                note = "reference has no observations"
            else:
                rn, re_ = table[refkey]
                d = newcombe_diff(e, n, re_, rn)
                rr = log_ratio(e, n, re_, rn)
            row += [str(n), str(e), fmt(p * 100), fmt(lo * 100), fmt(hi * 100)]
            row += [fmt(d[0] * 100), fmt(d[1] * 100), fmt(d[2] * 100)] if d else ["", "", ""]
            row += [fmt(rr[0]), fmt(rr[1]), fmt(rr[2])] if rr else ["", "", ""]
            row += [note, "shown"]
        rows.append(row)
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    if args.out:
        with open(args.out, "w", newline="", encoding="utf-8") as fh:
            ww = csv.writer(fh, lineterminator="\n")
            ww.writerow(header)
            ww.writerows(rows)
    hidden = sum(1 for c in table if c in status)
    sys.stderr.write("threshold %d; %d of %d cells suppressed (including margins); reference level: %s\n"
                     % (args.threshold, hidden, len(table), ref))
    if args.ordered:
        for tag in ([(STAR,)] if k == 2 else [()]):
            idx = ordered_indices(levels[0], table, status, tag if k == 2 else ())
            if idx is None:
                sys.stderr.write("indices not computed: a group is suppressed or too few groups; coarsen the ordered categories\n")
            else:
                slope, rii, conc = idx
                sys.stderr.write("SII (rate difference, least vs most disadvantaged, per 100): %s; "
                                 "RII (least over most disadvantaged; below 1 means higher among the disadvantaged): %s; "
                                 "concentration index: %s\n"
                                 % (fmt(slope * 100), fmt(rii), fmt(conc, 3)))


if __name__ == "__main__":
    main()

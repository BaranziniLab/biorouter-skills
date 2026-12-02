#!/usr/bin/env python3
"""Inequality measures for a non-negative outcome, printing aggregates only.

Reads a person-level or household-level CSV locally and prints: the weighted
Gini coefficient with a seeded bootstrap interval, Theil T, percentile ratios
and top and bottom shares (each only when enough people stand behind it), and
an optional within/between decomposition of Theil T by group. It never prints a
row, a minimum or a maximum.

Disclosure rules built in (the threshold is a count of people, not weights):
  - a percentile ratio or top or bottom share is withheld unless each tail it
    uses holds at least the threshold number of people, counted as the fewest
    rows whose weights reach that tail's share of the total weight (so one
    heavily weighted person cannot stand in for a whole tail);
  - groups smaller than the threshold are pooled before the decomposition, and
    the run stops if the pool itself is below the threshold, because a
    decomposition term for a tiny group describes one or two people.

Usage:
  python3 -I inequality_measures.py data.csv --value income
      [--weight w] [--group region] [--threshold 11] [--boot 200] [--seed 1]

Standard library only. Values must be non-negative.
"""
import argparse
import csv
import math
import random
import sys
from collections import defaultdict


def fail(msg):
    sys.stderr.write("error: " + msg + "\n")
    sys.exit(2)


def load(path, vcol, wcol, gcol):
    try:
        fh = open(path, newline="", encoding="utf-8-sig")
    except OSError as exc:
        fail("cannot open the file: %s" % exc.strerror)
    out = []
    with fh:
        rd = csv.DictReader(fh)
        need = [vcol] + ([wcol] if wcol else []) + ([gcol] if gcol else [])
        miss = [c for c in need if c not in (rd.fieldnames or [])]
        if miss:
            fail("missing column(s): %s" % ", ".join(miss))
        dropped = 0
        for i, row in enumerate(rd, start=2):
            try:
                y = float(row[vcol])
                w = float(row[wcol]) if wcol else 1.0
            except (TypeError, ValueError):
                dropped += 1
                continue
            if y < 0 or w <= 0 or math.isnan(y) or math.isnan(w):
                fail("line %d: the value must be non-negative and the weight positive" % i)
            out.append((y, w, row[gcol].strip() if gcol else None))
    if dropped:
        sys.stderr.write("note: %d rows with a missing or non-numeric value or weight were left out\n" % dropped)
    if not out:
        fail("no usable rows")
    return out


def gini(pairs):
    pairs = sorted(pairs)
    W = sum(w for _, w in pairs)
    Y = sum(y * w for y, w in pairs)
    if Y == 0:
        return None
    cp = cl = area = 0.0
    for y, w in pairs:
        p = w / W
        l = y * w / Y
        area += p * (2 * cl + l)
        cp += p
        cl += l
    return 1 - area


def theil(pairs):
    W = sum(w for _, w in pairs)
    mu = sum(y * w for y, w in pairs) / W
    if mu == 0:
        return None
    return sum(w * (y / mu) * math.log(y / mu) for y, w in pairs if y > 0) / W


def wquantile(pairs, q):
    pairs = sorted(pairs)
    W = sum(w for _, w in pairs)
    c = 0.0
    for y, w in pairs:
        c += w
        if c / W >= q:
            return y
    return pairs[-1][0]


def share_top(pairs, frac):
    pairs = sorted(pairs, reverse=True)
    W = sum(w for _, w in pairs)
    Y = sum(y * w for y, w in pairs)
    need, got, acc = W * frac, 0.0, 0.0
    for y, w in pairs:
        take = min(w, need - got)
        if take <= 0:
            break
        acc += y * take
        got += take
    return acc / Y if Y else None


def tail_rows(pairs, frac, top):
    """Fewest rows (people) whose weights together reach frac of the total weight,
    taking rows from the top or the bottom. A single heavily weighted row can be
    the whole tail, so the guard counts these rows, not n * frac."""
    pairs = sorted(pairs, reverse=top)
    W = sum(w for _, w in pairs)
    c = 0.0
    for k, (_, w) in enumerate(pairs, start=1):
        c += w
        if c >= W * frac * (1 - 1e-12):
            return k
    return len(pairs)


def f(x, nd=3):
    return "withheld" if x is None else ("%.*f" % (nd, x))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--value", required=True)
    ap.add_argument("--weight")
    ap.add_argument("--group")
    ap.add_argument("--threshold", type=int, default=11)
    ap.add_argument("--boot", type=int, default=200)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    rows = load(a.path, a.value, a.weight, a.group)
    pairs = [(y, w) for y, w, _ in rows]
    n = len(pairs)
    T = a.threshold
    print("people: %s" % (str(n) if n >= T else "<%d" % T))
    if n < T:
        fail("fewer people than the threshold; nothing is reported")
    g = gini(pairs)
    print("weighted Gini: %s" % f(g))
    rng = random.Random(a.seed)
    boots = []
    for _ in range(a.boot):
        s = [pairs[rng.randrange(n)] for _ in range(n)]
        b = gini(s)
        if b is not None:
            boots.append(b)
    boots.sort()
    if len(boots) >= 20:
        lo = boots[int(0.025 * (len(boots) - 1))]
        hi = boots[int(0.975 * (len(boots) - 1))]
        print("  95%% bootstrap interval (seed %d, %d resamples): %s to %s" % (a.seed, a.boot, f(lo), f(hi)))
    print("Theil T: %s" % f(theil(pairs)))
    for lo_q, hi_q, label in ((0.10, 0.90, "90/10"), (0.20, 0.80, "80/20")):
        if min(tail_rows(pairs, lo_q, False), tail_rows(pairs, lo_q, True)) >= T:
            p_lo, p_hi = wquantile(pairs, lo_q), wquantile(pairs, hi_q)
            print("percentile ratio %s: %s" % (label, f(p_hi / p_lo, 2) if p_lo > 0 else "undefined (lower percentile is zero)"))
        else:
            print("percentile ratio %s: withheld (a tail holds fewer than %d people)" % (label, T))
    if min(tail_rows(pairs, 0.10, True), tail_rows(pairs, 0.50, False), tail_rows(pairs, 0.50, True)) >= T:
        print("share of the total held by the top 10%%: %s" % f(share_top(pairs, 0.10)))
        print("share of the total held by the bottom 50%%: %s" % f(1 - share_top(pairs, 0.50)))
    else:
        print("top and bottom shares: withheld (the top 10%% holds fewer than %d people)" % T)
    if a.group:
        groups = defaultdict(list)
        for y, w, gr in rows:
            groups[gr].append((y, w))
        big = {k: v for k, v in groups.items() if len(v) >= T}
        small = [x for k, v in groups.items() if len(v) < T for x in v]
        if small:
            if len(small) < T:
                fail("the groups below the threshold hold fewer than %d people together; merge them "
                     "into a larger category before decomposing" % T)
            big["pooled small groups"] = small
        W = sum(w for _, w in pairs)
        Y = sum(y * w for y, w in pairs)
        mu = Y / W
        within = between = 0.0
        print("decomposition of Theil T by %s (income-share weighted):" % a.group)
        for k in sorted(big):
            v = big[k]
            Wg = sum(w for _, w in v)
            Yg = sum(y * w for y, w in v)
            s = Yg / Y
            tg = theil(v)
            within += s * (tg or 0.0)
            btw = s * math.log((Yg / Wg) / mu) if Yg > 0 else 0.0
            between += btw
            print("  %s: people %d; mean ratio %s; Theil %s" % (k, len(v), f(Yg / Wg / mu, 2), f(tg)))
        print("  within groups: %s; between groups: %s; total: %s" % (f(within), f(between), f(within + between)))
        if small:
            print("  groups below the threshold were pooled into one group before this step")


if __name__ == "__main__":
    main()

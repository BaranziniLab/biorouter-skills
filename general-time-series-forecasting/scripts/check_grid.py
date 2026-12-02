#!/usr/bin/env python3
"""Check that a CSV time column is a sorted, unique, regular grid and report gaps.

    python3 check_grid.py data.csv --date-col date --freq MS [--value-col y]

--freq is one of: min, 15min, 30min, H, 6H, D, W, MS (month start), QS, YS.
Exit status 0 when the grid is regular, 1 when it is not, 2 on a usage error.
This reads the file with the standard library, never modifies it, and never
interpolates: a gap is reported, and what to do about it is the analyst's call.
"""
from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime, timedelta

FIXED = {
    "min": timedelta(minutes=1), "15min": timedelta(minutes=15), "30min": timedelta(minutes=30),
    "H": timedelta(hours=1), "6H": timedelta(hours=6), "D": timedelta(days=1), "W": timedelta(weeks=1),
}
MONTHS = {"MS": 1, "QS": 3, "YS": 12}


def parse_time(s: str) -> datetime:
    s = s.strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    raise ValueError(f"unrecognised timestamp {s!r}; use ISO 8601 without a timezone suffix, or convert first")


def month_length(year: int, month: int) -> int:
    nxt = datetime(year + month // 12, month % 12 + 1, 1)
    return (nxt - timedelta(days=1)).day


def step(t: datetime, freq: str, day: int | None = None) -> datetime:
    """Next grid point. For month-based grids the day of month is `day` (default: t's own),
    clamped to the length of the target month, so a month-end series steps 31 Jan, 29 Feb, 31 Mar."""
    if freq in FIXED:
        return t + FIXED[freq]
    k = MONTHS[freq]
    m0 = t.year * 12 + (t.month - 1) + k
    year, month = m0 // 12, m0 % 12 + 1
    d = min(day if day is not None else t.day, month_length(year, month))
    return t.replace(year=year, month=month, day=d)


def check(times: list[datetime], freq: str) -> dict:
    problems, missing = [], []
    if len(times) < 2:
        problems.append("fewer than two timestamps")
    dup = sorted({t for t in times if times.count(t) > 1}) if len(times) < 5000 else []
    if len(set(times)) != len(times):
        problems.append("duplicate timestamps" + (f": {[d.isoformat() for d in dup[:5]]}" if dup else ""))
    if times != sorted(times):
        problems.append("timestamps are not in ascending order")
    ordered = sorted(set(times))
    seen = set(ordered)
    if ordered and not problems_blocking(problems):
        t = ordered[0]
        anchor = ordered[0].day
        while t <= ordered[-1]:
            if t not in seen:
                missing.append(t)
            t = step(t, freq, anchor)
        off = [x for x in ordered if not on_grid(x, ordered[0], freq)]
        if off:
            problems.append(f"{len(off)} timestamp(s) are off the {freq} grid, first {off[0].isoformat()}")
    if missing:
        problems.append(f"{len(missing)} missing step(s), first {missing[0].isoformat()}")
    return {"n": len(times), "missing": [m.isoformat() for m in missing[:20]], "problems": problems}


def problems_blocking(problems):
    return any("fewer than two" in p for p in problems)


def on_grid(t: datetime, start: datetime, freq: str) -> bool:
    cur = start
    if freq in FIXED:
        return (t - start) % FIXED[freq] == timedelta(0)
    anchor = start.day
    while cur < t:
        cur = step(cur, freq, anchor)
    return cur == t


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--date-col", required=True)
    ap.add_argument("--freq", required=True, choices=sorted(list(FIXED) + list(MONTHS)))
    ap.add_argument("--value-col", help="also report missing or non-finite values in this column")
    args = ap.parse_args(argv)
    try:
        with open(args.csv, newline="", encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
        if not rows or args.date_col not in rows[0]:
            print(f"column {args.date_col!r} not found", file=sys.stderr)
            return 2
        times = [parse_time(r[args.date_col]) for r in rows]
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    try:
        res = check(times, args.freq)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.value_col:
        bad = 0
        for r in rows:
            try:
                v = float(r[args.value_col])
                bad += int(v != v or v in (float("inf"), float("-inf")))
            except (ValueError, KeyError):
                bad += 1
        if bad:
            res["problems"].append(f"{bad} missing or non-numeric value(s) in {args.value_col!r}")
    print(f"rows: {res['n']}")
    for p in res["problems"]:
        print(f"problem: {p}")
    if not res["problems"]:
        print("grid is regular")
    return 1 if res["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())

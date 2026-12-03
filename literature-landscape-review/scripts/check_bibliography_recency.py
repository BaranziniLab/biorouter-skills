#!/usr/bin/env python3
"""Check a bibliography's year coverage against an explicit search profile.

Usage:
  check_bibliography_recency.py FILE.bib --profile recency-led --start-year 2024 --end-year 2026

Profiles and the share of references that must fall in the window:
  recency-led        70 percent, and the person's own window (--start-year and --end-year) is required
  fast-moving        60 percent, window defaults to the current year and the two before it
  balanced           40 percent, same default window
  timeline-spanning   0 percent, a history is meant to reach back

A recency-led run with no explicit window is refused, because a window the agent chose for
itself cannot be checked against what the person asked for. Dates come from the arguments, not
from a clock the run cannot see: --current-year and --current-month are required.

Adapted for Biorouter from ai4s-skills templates/survey/check_bibliography_freshness.py
(MIT, ai4s-research; see LICENSE-UPSTREAM). Changes: the current date is an argument, not the
system clock; the output names the profile; the window default is stated; entries without a
year fail the run, as before. Standard library only.
"""
from __future__ import annotations

import argparse
import re
from collections import Counter
from pathlib import Path

PROFILE_MINIMUMS = {"recency-led": 70.0, "fast-moving": 60.0, "balanced": 40.0, "timeline-spanning": 0.0}
ENTRY_RE = re.compile(r"(?ms)^@(?P<kind>\w+)\s*\{(?P<body>.*?)(?=^@\w+\s*\{|\Z)")
YEAR_RE = re.compile(r"\byear\s*=\s*[{\"']?\s*((?:19|20)\d{2})", re.I)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("bibliography", type=Path)
    p.add_argument("--profile", choices=PROFILE_MINIMUMS, required=True)
    p.add_argument("--current-year", type=int, required=True)
    p.add_argument("--current-month", type=int, required=True)
    p.add_argument("--start-year", type=int)
    p.add_argument("--end-year", type=int)
    p.add_argument("--minimum-percent", type=float)
    return p.parse_args()


def main() -> int:
    args = parse_args()
    text = args.bibliography.read_text(encoding="utf-8")
    entries = [m.group("body") for m in ENTRY_RE.finditer(text) if m.group("kind").lower() not in {"comment", "preamble", "string"}]
    if not entries:
        raise SystemExit("FAIL: bibliography has no BibTeX entries")
    years: list[int] = []
    missing = 0
    for entry in entries:
        m = YEAR_RE.search(entry)
        if m:
            years.append(int(m.group(1)))
        else:
            missing += 1
    if missing:
        raise SystemExit(f"FAIL: {missing}/{len(entries)} entries have no four-digit year")
    future = sorted(y for y in years if y > args.current_year)
    if future:
        raise SystemExit(f"FAIL: bibliography contains future publication years: {future[:10]}")
    start, end = args.start_year, args.end_year
    if args.profile == "recency-led" and (start is None or end is None):
        raise SystemExit("FAIL: recency-led requires --start-year and --end-year from the request")
    if start is None:
        start = args.current_year - 2
    if end is None:
        end = args.current_year
    if start > end:
        raise SystemExit("FAIL: --start-year must not exceed --end-year")
    minimum = args.minimum_percent if args.minimum_percent is not None else PROFILE_MINIMUMS[args.profile]
    in_window = sum(start <= y <= end for y in years)
    percent = 100.0 * in_window / len(years)
    print(f"profile={args.profile} total={len(years)} window={start}-{end} in_window={in_window} percent={percent:.1f} minimum={minimum:.1f}")
    print("years=" + " ".join(f"{y}:{c}" for y, c in sorted(Counter(years).items())))
    failures = []
    if percent + 1e-9 < minimum:
        failures.append(f"window share {percent:.1f}% is below required {minimum:.1f}%")
    current_share = 100.0 * sum(y == args.current_year for y in years) / len(years)
    if args.current_month >= 4 and args.profile in {"recency-led", "fast-moving"} and end == args.current_year and current_share + 1e-9 < 5.0:
        failures.append(f"current-year share {current_share:.1f}% is below required 5.0%")
    if failures:
        for f in failures:
            print(f"FAIL: {f}")
        return 1
    print("PASS: bibliography recency profile satisfied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

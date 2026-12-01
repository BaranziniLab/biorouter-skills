#!/usr/bin/env python3
"""Restate a paper's risk figures as absolute numbers and natural frequencies.

Usage, from event counts the paper reports:
    python3 -I risk_formats.py --events-treated 12 --n-treated 100 \
        --events-control 20 --n-control 100 [--group 100] [--json]

Usage, from a baseline risk and one ratio the paper reports:
    python3 -I risk_formats.py --baseline-risk 0.20 --risk-ratio 0.6
    python3 -I risk_formats.py --baseline-risk 0.20 --odds-ratio 0.5

Every number it prints is derived from the figures you give it. Copy it into a
draft only when each input comes from the paper, and mark it as derived. A
hazard ratio is refused: it compares rates over time, not risks. Standard
library only; no network.
"""
import argparse
import json
import math
import sys


def proportion(value, name):
    if not 0 <= value <= 1:
        raise ValueError(f"{name} must be between 0 and 1 (a proportion, not a percentage)")
    return value


def fmt_freq(p, group):
    n = p * group
    if n <= 0:
        return f"0 in {group:,}"
    if n < 1:
        return f"fewer than 1 in {group:,}"
    if abs(n - round(n)) < 0.05:
        return f"{int(round(n))} in {group:,}"
    return f"about {round(n):,} in {group:,}"


def fmt_pct(p):
    """A percentage with enough decimals that a small risk does not read as 0.0%."""
    if p == 0:
        return "0%"
    for places in (1, 2, 3, 4):
        text = f"{p * 100:.{places}f}"
        if float(text) != 0:
            return text + "%"
    return "below 0.0001%"


def suggest_group(probabilities, group):
    """The smallest of 100, 1,000, 10,000, 100,000 or 1,000,000 that is at least
    the current group and keeps every non-zero count at or above one."""
    for size in (100, 1000, 10000, 100000, 1000000):
        if size >= group and all(p * size >= 1 for p in probabilities if p > 0):
            return size
    return None


def build(risk_treated, risk_control, group):
    ard = risk_control - risk_treated
    out = {
        "labelled": "derived from the paper's numbers",
        "risk_exposed_or_treated": round(risk_treated, 4),
        "risk_comparison": round(risk_control, 4),
        "natural_frequency_exposed_or_treated": fmt_freq(risk_treated, group),
        "natural_frequency_comparison": fmt_freq(risk_control, group),
        "absolute_difference": round(ard, 4),
        "absolute_difference_natural_frequency": fmt_freq(abs(ard), group),
        "direction": "lower in the exposed or treated group" if ard > 0 else ("higher in the exposed or treated group" if ard < 0 else "no difference"),
    }
    if risk_control > 0:
        out["risk_ratio"] = round(risk_treated / risk_control, 3)
        out["relative_change_percent"] = round((risk_treated / risk_control - 1) * 100, 1)
    else:
        out["risk_ratio"] = None
        out["relative_change_percent"] = None
    small = [p for p in (risk_treated, risk_control, abs(ard)) if 0 < p * group < 1]
    if small:
        bigger = suggest_group([risk_treated, risk_control, abs(ard)], group)
        hint = f"Use --group {bigger:,}." if bigger else "These risks are very small; state them as percentages."
        out["warnings"] = [f"At a group of {group:,} at least one count is below 1 and is shown as 'fewer than 1 in {group:,}', which is not 'no difference'. {hint}"]
    if ard != 0:
        out["number_needed_to_treat_or_harm"] = math.ceil(round(1 / abs(ard), 6))
        out["number_needed_note"] = "one divided by the absolute difference, rounded up; it depends on the time period and baseline, and is best left out of patient text unless the paper states it"
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--events-treated", type=int)
    ap.add_argument("--n-treated", type=int)
    ap.add_argument("--events-control", type=int)
    ap.add_argument("--n-control", type=int)
    ap.add_argument("--baseline-risk", type=float, help="the comparison group's risk as a proportion, e.g. 0.20")
    ap.add_argument("--risk-ratio", type=float)
    ap.add_argument("--odds-ratio", type=float)
    ap.add_argument("--hazard-ratio", type=float, help="refused: a hazard ratio is not a risk ratio")
    ap.add_argument("--group", type=int, default=100, help="size of the group for natural frequencies (default 100)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    try:
        if args.hazard_ratio is not None:
            raise ValueError("A hazard ratio compares rates over time and cannot be turned into an absolute risk without the paper's own risks at a stated time. Use the paper's event counts or risks instead.")
        if args.group < 1:
            raise ValueError("--group must be at least 1")
        counts = [args.events_treated, args.n_treated, args.events_control, args.n_control]
        ratios = [r for r in (args.risk_ratio, args.odds_ratio) if r is not None]
        if any(c is not None for c in counts):
            if any(c is None for c in counts):
                raise ValueError("Give all four counts: --events-treated, --n-treated, --events-control, --n-control")
            if args.baseline_risk is not None or ratios:
                raise ValueError("Use either the four counts or a baseline risk with one ratio, not both")
            if args.n_treated <= 0 or args.n_control <= 0:
                raise ValueError("Group sizes must be above zero")
            if not (0 <= args.events_treated <= args.n_treated and 0 <= args.events_control <= args.n_control):
                raise ValueError("Events cannot be below zero or above the group size")
            rt, rc = args.events_treated / args.n_treated, args.events_control / args.n_control
            inputs = "event counts from the paper"
        elif args.baseline_risk is not None:
            if len(ratios) != 1:
                raise ValueError("With --baseline-risk give exactly one of --risk-ratio or --odds-ratio")
            rc = proportion(args.baseline_risk, "--baseline-risk")
            if args.risk_ratio is not None:
                if args.risk_ratio < 0:
                    raise ValueError("--risk-ratio cannot be negative")
                rt = rc * args.risk_ratio
                if rt > 1:
                    raise ValueError("That baseline and ratio give a risk above 100 percent; check the inputs")
                inputs = "baseline risk and risk ratio from the paper"
            else:
                if args.odds_ratio <= 0:
                    raise ValueError("--odds-ratio must be above zero")
                if rc in (0, 1):
                    raise ValueError("An odds ratio cannot be applied to a baseline risk of 0 or 1")
                odds = rc / (1 - rc) * args.odds_ratio
                rt = odds / (1 + odds)
                inputs = "baseline risk and odds ratio from the paper"
        else:
            raise ValueError("Give four counts, or --baseline-risk with one ratio. Run with --help for examples.")
        result = build(rt, rc, args.group)
        result["inputs"] = inputs
        result["group_size"] = args.group
    except ValueError as exc:
        print(f"Cannot compute: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Inputs: {result['inputs']}. Every figure below is derived from the paper's numbers; mark it as derived in the text.")
        print(f"Exposed or treated group: {result['natural_frequency_exposed_or_treated']} people ({fmt_pct(result['risk_exposed_or_treated'])})")
        print(f"Comparison group: {result['natural_frequency_comparison']} people ({fmt_pct(result['risk_comparison'])})")
        print(f"Absolute difference: {result['absolute_difference_natural_frequency']}, {result['direction']}")
        for warning in result.get("warnings", []):
            print(f"Warning: {warning}")
        if result.get("relative_change_percent") is not None:
            print(f"Relative change: {result['relative_change_percent']:+.1f}% (risk ratio {result['risk_ratio']}); always give it beside the absolute figures")
        if "number_needed_to_treat_or_harm" in result:
            print(f"Number needed to treat or harm: {result['number_needed_to_treat_or_harm']} ({result['number_needed_note']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

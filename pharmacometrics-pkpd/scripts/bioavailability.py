#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
# Written for Biorouter. The absolute bioavailability definition follows the
# ToolUniverse pharmacokinetics guide (Apache-2.0); see ../LICENSE-UPSTREAM.
"""Absolute bioavailability from paired intravenous and extravascular exposure.

    F = (AUCinf,ev / Dose,ev) / (AUCinf,iv / Dose,iv)

The definition is one line. What goes wrong is everything around it: AUC taken
from different time windows, doses in different units, a half-life that changed
between the two periods, an F above 1 read as a result instead of a data error,
and an F from two different groups of people read as a within-person quantity.
This script computes F, and states which of those it can and cannot check.

    python3 bioavailability.py --auc-ev 35 --dose-ev 200 --auc-iv 43.4 --dose-iv 100
    python3 bioavailability.py -i paired.csv --format json

Table input has the columns ``id``, ``route`` (``iv`` or ``ev``/``po``/``oral``),
``dose`` and ``auc``, one row per subject and route (a crossover or a
two-period design). Every subject needs both routes. ``auc`` must be the same
kind of AUC on both rows (AUC0-inf from the same rule), in the same units.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))  # so `python3 -I` finds _common

import argparse
import math
from typing import Sequence

from _common import (
    InputError,
    Report,
    add_format_argument,
    main_wrapper,
    parse_float,
    read_table,
    require_columns,
    validate_numeric_args,
)

IV_NAMES = {"iv", "intravenous"}
EV_NAMES = {"ev", "po", "oral", "extravascular", "sc", "im"}


def absolute_f(auc_ev: float, dose_ev: float, auc_iv: float, dose_iv: float) -> float:
    """Dose-normalised exposure ratio, extravascular over intravenous."""
    for name, value in (("auc_ev", auc_ev), ("dose_ev", dose_ev), ("auc_iv", auc_iv), ("dose_iv", dose_iv)):
        if not math.isfinite(value) or value <= 0:
            raise InputError(f"{name} must be positive and finite, got {value!r}")
    return (auc_ev / dose_ev) / (auc_iv / dose_iv)


def paired_table(rows: list[dict[str, str]]) -> list[dict[str, float | str]]:
    require_columns(rows, ["id", "route", "dose", "auc"], "bioavailability table")
    per_subject: dict[str, dict[str, tuple[float, float]]] = {}
    for index, row in enumerate(rows, start=1):
        route = row["route"].strip().lower()
        if route in IV_NAMES:
            key = "iv"
        elif route in EV_NAMES:
            key = "ev"
        else:
            raise InputError(f"row {index}: route must be iv or ev/po/oral, got {row['route']!r}")
        dose = parse_float(row["dose"], f"dose (row {index})")
        auc = parse_float(row["auc"], f"auc (row {index})")
        subject = row["id"].strip()
        if not subject:
            raise InputError(f"row {index}: blank id")
        if key in per_subject.setdefault(subject, {}):
            raise InputError(f"subject {subject}: more than one {key} row; give one AUC per route")
        per_subject[subject][key] = (dose, auc)
    out: list[dict[str, float | str]] = []
    for subject, routes in per_subject.items():
        if set(routes) != {"iv", "ev"}:
            raise InputError(f"subject {subject}: needs both an iv row and an extravascular row")
        dose_iv, auc_iv = routes["iv"]
        dose_ev, auc_ev = routes["ev"]
        out.append(
            {
                "id": subject,
                "dose_iv": dose_iv,
                "auc_iv": auc_iv,
                "dose_ev": dose_ev,
                "auc_ev": auc_ev,
                "f": absolute_f(auc_ev, dose_ev, auc_iv, dose_iv),
            }
        )
    return out


def geometric_summary(values: list[float]) -> dict[str, float]:
    from scipy.stats import t as t_dist

    n = len(values)
    logs = [math.log(v) for v in values]
    mean = sum(logs) / n
    summary = {"n": float(n), "geometric_mean_f": math.exp(mean)}
    if n > 1:
        var = sum((x - mean) ** 2 for x in logs) / (n - 1)
        se = math.sqrt(var / n)
        crit = float(t_dist.ppf(0.95, n - 1))
        summary["geometric_cv_pct"] = 100.0 * math.sqrt(math.expm1(var))
        summary["ci90_low"] = math.exp(mean - crit * se)
        summary["ci90_high"] = math.exp(mean + crit * se)
    return summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Absolute bioavailability from IV and extravascular AUC and dose.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--auc-ev", type=float, help="AUCinf after the extravascular dose")
    parser.add_argument("--dose-ev", type=float, help="extravascular dose, in the same amount unit as --dose-iv")
    parser.add_argument("--auc-iv", type=float, help="AUCinf after the intravenous dose")
    parser.add_argument("--dose-iv", type=float, help="intravenous dose")
    parser.add_argument("-i", "--input", help="paired table with id, route, dose, auc")
    add_format_argument(parser)
    return parser


def run(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    validate_numeric_args(args)
    scalars = (args.auc_ev, args.dose_ev, args.auc_iv, args.dose_iv)
    have_scalars = any(v is not None for v in scalars)
    if have_scalars == bool(args.input):
        raise InputError("give either the four scalar values or -i TABLE, not both and not neither")

    report = Report()
    if have_scalars:
        if any(v is None for v in scalars):
            raise InputError("--auc-ev, --dose-ev, --auc-iv and --dose-iv are all required together")
        f = absolute_f(*scalars)
        report.scalar("absolute_bioavailability_f", f)
        values = [f]
    else:
        table = paired_table(read_table(args.input))
        report.table("per-subject absolute bioavailability", table)
        values = [float(row["f"]) for row in table]
        summary = geometric_summary(values)
        report.table("summary", [{"statistic": k, "value": v} for k, v in summary.items()])
        report.note(
            "Subjects are treated as their own control; the interval is a paired 90% t interval on log F and "
            "assumes clearance did not change between the two periods."
        )

    above = [v for v in values if v > 1.0]
    if above:
        report.finding(
            f"F above 1 in {len(above)} of {len(values)} value(s): over 100% absorbed is not physical. Check "
            "dose units, that both AUCs are AUC0-inf from the same rule, and whether clearance changed between periods"
        )
    low = [v for v in values if v < 0.05]
    if low:
        report.finding(f"F below 0.05 in {len(low)} value(s): check the extravascular AUC for a unit or dose-record error")
    report.note(
        "Not checked here: that both AUCs use the same time window and trapezoidal rule, that doses are in one "
        "unit, that sampling reached the terminal phase (see the percent of AUC extrapolated from nca.py), and "
        "that the two profiles come from the same people. Report all of these with F."
    )
    return report.emit(args.format)


if __name__ == "__main__":
    raise SystemExit(main_wrapper(run))

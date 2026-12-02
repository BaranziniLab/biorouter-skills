#!/usr/bin/env python3
"""Base-rate check: what a positive result means at the prevalence that applies.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF).

Two modes.

  predictive   Sensitivity, specificity and a prevalence you state give the
               share of positives that are true (positive predictive value) and
               the share of negatives that are true (negative predictive value),
               and the same at a few other prevalences. No file is read.
  observed     A CSV or TSV column that marks a positive gives the observed
               prevalence with a Wilson interval, overall and by one grouping
               column. Groups under 11 rows are hidden, with one more group
               hidden beside them, and a share of a group is hidden when its
               positives or negatives number 1 to 10.

Neither mode makes a clinical claim. The arithmetic shows why a test that looks
accurate in a balanced validation set can mislead where the condition is rare.
"""

from __future__ import annotations

import argparse
from collections import Counter
from statistics import NormalDist
from typing import Any

from _common import (
    AGGREGATE_DISCLOSURE_NOTICE,
    DEFAULT_MAX_FILE_BYTES,
    DEFAULT_MAX_ROWS,
    CliError,
    bounded_file_limit,
    checked_input_file,
    emit_json,
    run_cli,
    value_token,
)
from _screens import MIN_CELL, share_or_suppressed, suppress_cells, wilson_interval
from _tabular import is_missing, normalize_missing_tokens, resolve_column, scan_table

CONTEXT_PREVALENCES = (0.001, 0.01, 0.05, 0.2, 0.5)


def probability(value: float, name: str, *, open_ends: bool = False) -> float:
    low, high = (0.0, 1.0)
    inside = low < value < high if open_ends else low <= value <= high
    if not inside or value != value:
        raise CliError(f"{name} must be a number between 0 and 1" + (" (not 0 or 1)" if open_ends else ""))
    return value


def predictive_values(sensitivity: float, specificity: float, prevalence: float) -> dict[str, float | None]:
    true_pos = sensitivity * prevalence
    false_pos = (1 - specificity) * (1 - prevalence)
    true_neg = specificity * (1 - prevalence)
    false_neg = (1 - sensitivity) * prevalence
    positive = true_pos + false_pos
    negative = true_neg + false_neg
    return {
        "prevalence": prevalence,
        "positive_predictive_value": true_pos / positive if positive else None,
        "negative_predictive_value": true_neg / negative if negative else None,
        "false_discovery_share_of_positives": false_pos / positive if positive else None,
        "positives_per_10000_screened": round(positive * 10000, 2),
        "true_positives_per_10000_screened": round(true_pos * 10000, 2),
    }


def predictive_report(args: argparse.Namespace) -> dict[str, Any]:
    sensitivity = probability(args.sensitivity, "sensitivity")
    specificity = probability(args.specificity, "specificity")
    prevalence = probability(args.prevalence, "prevalence", open_ends=True)
    return {
        "profile_type": "base_rate_predictive_values",
        "inputs": {"sensitivity": sensitivity, "specificity": specificity, "stated_prevalence": prevalence},
        "at_stated_prevalence": predictive_values(sensitivity, specificity, prevalence),
        "at_other_prevalences": [predictive_values(sensitivity, specificity, p) for p in CONTEXT_PREVALENCES],
        "reading": (
            "Predictive values move with prevalence even when sensitivity and specificity do not. "
            "State the prevalence of the population a result will be used in, and say where the sensitivity "
            "and specificity were measured."
        ),
        "raw_values_emitted": False,
    }


def interval_entry(positives: int, total: int) -> dict[str, Any]:
    share = share_or_suppressed(positives, total)
    entry: dict[str, Any] = {"rows": total, "prevalence": share}
    if isinstance(share, float):
        low, high = wilson_interval(positives, total) or (None, None)
        entry["wilson_95_interval"] = [low, high]
    return entry


def share_comparison(totals: Counter[str], positives: Counter[str], overall: dict[str, int]) -> dict[str, Any]:
    """Each group's share of the positives beside its share of all rows, with a corrected interval.

    The group rate is compared with the overall rate through a Wilson interval at
    the confidence a Bonferroni correction over the number of groups gives. A group
    outside its interval is a prompt to look, labelled exploratory: the groups were
    chosen after seeing the data.
    """

    groups = len(totals)
    overall_rate = overall["positives"] / overall["rows"]
    z = NormalDist().inv_cdf(1 - 0.05 / (2 * max(groups, 1)))
    entries = []
    for group in sorted(totals):
        interval = wilson_interval(positives[group], totals[group], z)
        low, high = interval if interval else (None, None)
        verdict = "within_expected"
        if low is not None and low > overall_rate:
            verdict = "more_positives_than_the_overall_rate_after_correction"
        elif high is not None and high < overall_rate:
            verdict = "fewer_positives_than_the_overall_rate_after_correction"
        entries.append(
            {
                "group": group,
                "share_of_rows": totals[group] / overall["rows"],
                "share_of_positives": positives[group] / overall["positives"] if overall["positives"] else None,
                "corrected_interval": [low, high],
                "against_overall_rate": verdict,
            }
        )
    return {
        "groups_tested": groups,
        "multiplicity": f"Bonferroni over {groups} groups, family-wise 0.05, Wilson intervals",
        "status": "exploratory: the groups were not fixed before looking at the data",
        "groups": entries,
    }


def observed_report(args: argparse.Namespace) -> dict[str, Any]:
    if not args.input or not args.label_column or args.positive_value is None:
        raise CliError("observed mode needs the input file, --label-column and --positive-value")
    path = checked_input_file(
        args.input, root=args.root, suffixes={".csv", ".tsv"}, max_bytes=bounded_file_limit(args.max_bytes)
    )
    missing = normalize_missing_tokens(args.missing_token)
    ix: dict[str, int | None] = {}
    totals: Counter[str] = Counter()
    positives: Counter[str] = Counter()
    overall = {"rows": 0, "positives": 0, "unlabelled": 0}

    def on_header(names: list[str]) -> None:
        ix["label"] = resolve_column(names, args.label_column)
        ix["group"] = resolve_column(names, args.group_column)

    def on_row(_i: int, row: list[str]) -> None:
        raw = row[ix["label"]]
        if is_missing(raw, missing):
            overall["unlabelled"] += 1
            return
        positive = raw.strip().casefold() == args.positive_value.strip().casefold()
        overall["rows"] += 1
        overall["positives"] += int(positive)
        if ix["group"] is not None:
            group = value_token(row[ix["group"]].strip(), kind="group")
            totals[group] += 1
            positives[group] += int(positive)

    summary = scan_table(path, max_rows=args.max_rows, on_header=on_header, on_row=on_row)
    report: dict[str, Any] = {
        "profile_type": "base_rate_observed",
        "rows_scanned": summary.rows_scanned,
        "row_limit_reached": summary.truncated,
        "unlabelled_rows": overall["unlabelled"],
        "overall": interval_entry(overall["positives"], overall["rows"]),
        "positive_value_emitted": False,
        "raw_values_emitted": False,
    }
    if ix["group"] is not None:
        rows = suppress_cells(dict(totals))
        group_entries = []
        for group in sorted(totals):
            if rows[group] is None:
                group_entries.append({"group": group, "rows": None, "prevalence": "suppressed_small_group"})
            else:
                group_entries.append({"group": group, **interval_entry(positives[group], totals[group])})
        report["by_group"] = group_entries
        report["group_note"] = (
            "Group names are tokens keyed for this run. When any group has a hidden row count or a hidden share, "
            "the overall figures and the share comparison are withheld, so no hidden count can be derived from a total."
        )
        if any(entry["rows"] is None or not isinstance(entry["prevalence"], float) for entry in group_entries):
            report["overall"] = {"rows": overall["rows"], "prevalence": "withheld_while_a_group_is_hidden"}
        else:
            report["group_share_comparison"] = share_comparison(totals, positives, overall)
        report["limitations"] = [
        "Prevalence here is the share of labelled rows in the scanned rows, not of the population they came from.",
        "A row cap scans the start of the file; check how the rows are ordered.",
        AGGREGATE_DISCLOSURE_NOTICE,
    ]
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Base-rate check: predictive values at a stated prevalence, or observed prevalence from a table.")
    sub = parser.add_subparsers(dest="mode", required=True)
    predictive = sub.add_parser("predictive", help="PPV and NPV from sensitivity, specificity and prevalence")
    predictive.add_argument("--sensitivity", type=float, required=True)
    predictive.add_argument("--specificity", type=float, required=True)
    predictive.add_argument("--prevalence", type=float, required=True)
    observed = sub.add_parser("observed", help="observed prevalence of a labelled column")
    observed.add_argument("input", nargs="?")
    observed.add_argument("--root", default=".")
    observed.add_argument("--label-column")
    observed.add_argument("--positive-value", help="the label that counts as a positive (compared without case)")
    observed.add_argument("--group-column")
    observed.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_FILE_BYTES)
    observed.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    observed.add_argument("--missing-token", action="append")
    for each in (predictive, observed):
        each.add_argument("--output")
        each.add_argument("--force", action="store_true")
        if each is predictive:
            each.add_argument("--root", default=".")
    return parser


def _main() -> None:
    args = build_parser().parse_args()
    report = predictive_report(args) if args.mode == "predictive" else observed_report(args)
    emit_json({"schema_version": "1.1", "analysis": report}, output=args.output, root=args.root, force=args.force)


def main() -> int:
    return run_cli(_main)


if __name__ == "__main__":
    raise SystemExit(main())

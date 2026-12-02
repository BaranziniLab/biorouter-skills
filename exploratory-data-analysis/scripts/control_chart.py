#!/usr/bin/env python3
"""Individuals control chart of one numeric column of a local CSV or TSV, as signal counts.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF).

Use it to see whether a measured column drifts, jumps or stays pinned in the
order the rows were collected: an assay run, an instrument log, a batch
sequence. The chart is an individuals and moving-range chart: the centre is the
mean of the baseline rows, the spread is the mean moving range divided by
1.128, and the limits sit three such spreads from the centre. Four signal
rules are counted: a point beyond a limit, eight in a row on one side of the
centre, six in a row rising or falling, and two of three beyond two spreads on
one side. A signal is a prompt to look at the run, not proof of a fault and not
a reason to drop a row.

No value is printed except the centre and the limits, and those only when the
column passes the same floor as the profile's means (see _screens.numeric_summary_floor).
A signal's place is given as a tenth of the rows, never a row number.

The centre and limits are also withheld for a column whose name places it as an
identifier, quasi-identifier, date or free text, and for one that no rule places
(unclear) unless the person passes --confirm-measurement to say it is an
instrument reading (the same roles the quality screens treat as sensitive). Where they are shown they are rounded to
three significant figures, and the baseline is cut down to a multiple of ten
rows, so two runs that differ by a few baseline rows cannot be subtracted to
recover one row's value.
"""

from __future__ import annotations

import argparse
import math
from collections import Counter
from typing import Any

from _common import (
    AGGREGATE_DISCLOSURE_NOTICE,
    DEFAULT_MAX_FILE_BYTES,
    DEFAULT_MAX_ROWS,
    CliError,
    bounded_file_limit,
    bounded_integer,
    checked_input_file,
    display_identifier,
    emit_json,
    finite_number,
    run_cli,
)
from _screens import MIN_CELL, column_role, is_sensitive_role, iso_date_parts, numeric_summary_floor
from _tabular import is_missing, normalize_missing_tokens, resolve_column, scan_table

D2 = 1.128  # the constant for a moving range of two points
MIN_POINTS = 20


def order_key(text: str) -> tuple[int, Any] | None:
    stripped = text.strip()
    parts = iso_date_parts(stripped)
    if parts is not None:
        return 0, stripped
    number = finite_number(stripped)
    return (1, number) if number is not None else None


BASELINE_STEP = 10


def _three_figures(number: float) -> float:
    return float(f"{number:.3g}")


def chart(values: list[float], baseline: int, *, sensitive_role: str | None = None) -> dict[str, Any]:
    if baseline > BASELINE_STEP:
        baseline -= baseline % BASELINE_STEP
    base = values[:baseline]
    counts = Counter(base)
    floor = numeric_summary_floor(counts)
    result: dict[str, Any] = {"points": len(values), "baseline_points": len(base)}
    if len(base) < MIN_POINTS:
        result["status"] = f"fewer_than_{MIN_POINTS}_baseline_points"
        return result
    centre = math.fsum(base) / len(base)
    moving = [abs(b - a) for a, b in zip(base, base[1:])]
    sigma = (math.fsum(moving) / len(moving)) / D2
    if sigma == 0:
        result["status"] = "no_spread_in_the_baseline"
        return result
    result["status"] = "charted"
    if sensitive_role is not None:
        result["limits_withheld_reason"] = f"column_role_{sensitive_role}_is_treated_as_sensitive"
    elif floor is None:
        result["centre"] = _three_figures(centre)
        result["lower_limit"] = _three_figures(centre - 3 * sigma)
        result["upper_limit"] = _three_figures(centre + 3 * sigma)
    else:
        result["limits_withheld_reason"] = floor
    pairs = list(zip(base, base[1:]))
    spread_total = math.fsum((v - centre) ** 2 for v in base)
    lag1 = math.fsum((a - centre) * (b - centre) for a, b in pairs) / spread_total if spread_total else 0.0
    result["lag_one_autocorrelation_of_baseline"] = round(lag1, 3)
    if lag1 > 0.3:
        result["warning"] = (
            "The baseline rows are positively autocorrelated, so limits from the moving range are too narrow "
            "and signals are over-counted; read them as a prompt, not a count of faults."
        )
    result["false_alarm_note"] = (
        "Four rules read together raise the chance of a false signal in a stable series; "
        "expect some on a long run."
    )
    z = [(value - centre) / sigma for value in values]
    signals: dict[str, list[int]] = {
        "beyond_three_spreads": [i for i, score in enumerate(z) if abs(score) > 3],
        "eight_in_a_row_one_side": [],
        "six_in_a_row_rising_or_falling": [],
        "two_of_three_beyond_two_spreads": [],
    }
    side = 0
    run = 0
    for index, score in enumerate(z):
        current = 1 if score > 0 else -1 if score < 0 else 0
        run = run + 1 if current != 0 and current == side else (1 if current != 0 else 0)
        side = current
        if run >= 8:
            signals["eight_in_a_row_one_side"].append(index)
    direction = 0
    steps = 0
    for index in range(1, len(values)):
        step = 1 if values[index] > values[index - 1] else -1 if values[index] < values[index - 1] else 0
        steps = steps + 1 if step != 0 and step == direction else (1 if step != 0 else 0)
        direction = step
        if steps >= 5:  # five steps join six points
            signals["six_in_a_row_rising_or_falling"].append(index)
    for index in range(2, len(z)):
        window = z[index - 2 : index + 1]
        for sign in (1, -1):
            if sum(1 for score in window if sign * score > 2) >= 2:
                signals["two_of_three_beyond_two_spreads"].append(index)
                break
    result["signals"] = {}
    for name, positions in signals.items():
        entry: dict[str, Any] = {
            "points_flagged": len(positions) if len(positions) >= MIN_CELL or not positions else f"fewer_than_{MIN_CELL}",
        }
        if positions:
            entry["first_signal_in_tenth_of_rows"] = min(10, 1 + (10 * positions[0]) // len(values))
        result["signals"][name] = entry
    result["any_signal"] = any(signals.values())
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Individuals control chart of one numeric column, as signal counts. "
            f"{AGGREGATE_DISCLOSURE_NOTICE}"
        )
    )
    parser.add_argument("input", help="Local .csv or .tsv path inside --root")
    parser.add_argument("--root", default=".")
    parser.add_argument("--column", required=True, help="Numeric column to chart")
    parser.add_argument("--order-column", help="Column that gives the collection order (number or ISO date); default is the row order")
    parser.add_argument(
        "--baseline-points", type=int,
        help="Rows, in collection order, that set the centre and limits; default all. Rounded down to a multiple of ten",
    )
    parser.add_argument(
        "--confirm-measurement",
        action="store_true",
        help=(
            "Say the column is an instrument or assay reading, not a person's attribute. Needed to print the centre "
            "and limits of a column whose name places it nowhere (role unclear); it never lifts an identifier, "
            "quasi-identifier, date or free-text role"
        ),
    )
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_FILE_BYTES)
    parser.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    parser.add_argument("--missing-token", action="append")
    parser.add_argument("--reveal-identifiers", action="store_true")
    parser.add_argument("--output")
    parser.add_argument("--force", action="store_true")
    return parser


def _main() -> None:
    args = build_parser().parse_args()
    path = checked_input_file(
        args.input, root=args.root, suffixes={".csv", ".tsv"}, max_bytes=bounded_file_limit(args.max_bytes)
    )
    missing = normalize_missing_tokens(args.missing_token)
    header: list[str] = []
    state: dict[str, int | None] = {"value": None, "order": None}
    points: list[tuple[Any, int, float]] = []
    skipped = {"missing": 0, "not_numeric": 0, "no_order": 0}
    kinds: set[int] = set()

    def on_header(names: list[str]) -> None:
        header.extend(names)
        state["value"] = resolve_column(names, args.column)
        state["order"] = resolve_column(names, args.order_column)

    def on_row(row_index: int, row: list[str]) -> None:
        raw = row[state["value"]]
        if is_missing(raw, missing):
            skipped["missing"] += 1
            return
        number = finite_number(raw.strip())
        if number is None:
            skipped["not_numeric"] += 1
            return
        if state["order"] is None:
            points.append((row_index, row_index, number))
            return
        key = order_key(row[state["order"]])
        if key is None:
            skipped["no_order"] += 1
            return
        kinds.add(key[0])
        points.append((key[1], row_index, number))

    summary = scan_table(path, max_rows=args.max_rows, on_header=on_header, on_row=on_row)
    if len(kinds) > 1:
        raise CliError("the order column mixes dates and numbers")
    points.sort(key=lambda item: (item[0], item[1]))
    values = [point[2] for point in points]
    baseline = len(values) if args.baseline_points is None else bounded_integer(
        args.baseline_points, name="baseline points", minimum=2, maximum=max(len(values), 2)
    )
    role = column_role(
        args.column,
        inferred_kind="numeric",
        distinct_ratio=(len(set(values)) / len(values)) if values else None,
    )
    withheld_role = role if is_sensitive_role(role) and not (role == "unclear" and args.confirm_measurement) else None
    report = {
        "profile_type": "individuals_control_chart",
        "column_id": display_identifier(args.column, kind="column", reveal_identifiers=args.reveal_identifiers),
        "order": "row_order_assumed_to_be_collection_order" if args.order_column is None else "by_the_order_column",
        "rows_scanned": summary.rows_scanned,
        "row_limit_reached": summary.truncated,
        "rows_skipped": skipped,
        "column_role": "sensitive" if is_sensitive_role(role) else role,
        "chart": chart(values, baseline, sensitive_role=withheld_role),
        "raw_values_emitted": False,
        "limitations": [
            "Limits assume the baseline rows were in control; a baseline that already drifts widens the limits.",
            "Eight in a row, six rising and two of three are the usual Western Electric style rules; with many points some false signals are expected.",
            "A signal is a prompt to look at how the rows were collected, never a reason to drop a row.",
            AGGREGATE_DISCLOSURE_NOTICE,
        ],
    }
    emit_json({"schema_version": "1.1", "analysis": report}, output=args.output, root=args.root, force=args.force)


def main() -> int:
    return run_cli(_main)


if __name__ == "__main__":
    raise SystemExit(main())

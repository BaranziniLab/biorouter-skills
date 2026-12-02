#!/usr/bin/env python3
"""Bounded data-quality screens for a local CSV or TSV file, as counts only.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). The list of
screens follows the data-quality framework of the explore-data skill of
anthropics/knowledge-work-plugins (Apache-2.0); the code is new.

Every figure is a count, a share or a band. No value read from the file is
printed: no extremum, no most or least common value, no sample, no example.
Counts of 1 to 10 rows are hidden, with one more cell hidden beside them so a
hidden cell cannot be worked out from a total. A column's role is decided from
its name, inferred type and cardinality alone; a column no rule places is
treated as sensitive.
"""

from __future__ import annotations

import argparse
import math
from collections import Counter
from pathlib import Path
from typing import Any

from _common import (
    AGGREGATE_DISCLOSURE_NOTICE,
    DEFAULT_MAX_FILE_BYTES,
    DEFAULT_MAX_ROWS,
    CliError,
    bounded_file_limit,
    checked_input_file,
    display_identifier,
    emit_json,
    finite_number,
    run_cli,
    value_token,
)
from _screens import (
    DATE_SENTINELS,
    MIN_CELL,
    NUMERIC_SENTINELS,
    TEXT_SENTINELS,
    column_role,
    completeness_band,
    count_or_suppressed,
    is_sensitive_role,
    iso_date_parts,
    numeric_summary_floor,
    share_or_suppressed,
    shape_of,
    suppress_cells,
)
from _tabular import is_missing, normalize_missing_tokens, scan_table

MAX_SHAPES = 20
MAX_TRACKED_VALUES = 1024
MAX_TRACKED_CASEFOLD = 4096
MAX_TRACKED_KEYS = 200_000
MAX_YEARS = 400
RAIL_MIN_SHARE = 0.02
SMOOTH_MIN_VALUES = 1000
SMOOTH_RATIO = 0.0001
SENTINEL_TEXT = frozenset(TEXT_SENTINELS)
SENTINEL_NUMBERS = frozenset(NUMERIC_SENTINELS)
BIRTH_OR_DEATH = ("birth", "dob", "death", "deceased")


class ColumnScreen:
    """Streaming accumulator of every per-column screen."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.total = 0
        self.missing = 0
        self.numeric = 0
        self.text = 0
        self.integer_like = 0
        self.negative = 0
        self.zero = 0
        self.whitespace_padded = 0
        self.numeric_sentinels = 0
        self.text_sentinels = 0
        self.date_sentinels = 0
        self.date_like = 0
        self.dates_by_year: Counter[int] = Counter()
        self.date_unparsed = 0
        self.future_dates = 0
        self.digits: Counter[int] = Counter()
        self.shapes: Counter[str] = Counter()
        self.shapes_overflow = False
        self.lengths_total = 0
        self.length_max = 0
        self.empty_after_strip = 0
        self.casefold_spellings: dict[str, set[str]] = {}
        self.casefold_overflow = False
        self.value_counts: Counter[float] = Counter()
        self.untracked = 0
        self.mean = 0.0
        self.m2 = 0.0
        self.diff_mean = 0.0
        self.diff_m2 = 0.0
        self.diff_n = 0
        self.previous: float | None = None
        self.run = 0
        self.longest_run = 0
        self.low: float | None = None
        self.low_count = 0
        self.high: float | None = None
        self.high_count = 0
        self.distinct_tokens: set[str] = set()
        self.distinct_overflow = False

    def add(self, raw: str, missing_tokens: frozenset[str], as_of_year: int | None) -> None:
        self.total += 1
        if is_missing(raw, missing_tokens):
            self.missing += 1
            return
        if raw != raw.strip():
            self.whitespace_padded += 1
        stripped = raw.strip()
        token = value_token(stripped, kind="value")
        if len(self.distinct_tokens) < MAX_TRACKED_VALUES * 4:
            self.distinct_tokens.add(token)
        elif token not in self.distinct_tokens:
            self.distinct_overflow = True
        number = finite_number(stripped)
        if number is not None:
            self._add_number(stripped, number)
            return
        self.text += 1
        lowered = stripped.casefold()
        if lowered in SENTINEL_TEXT:
            self.text_sentinels += 1
        if stripped in DATE_SENTINELS:
            self.date_sentinels += 1
        parts = iso_date_parts(stripped)
        if parts is not None:
            self.date_like += 1
            if len(self.dates_by_year) < MAX_YEARS or parts[0] in self.dates_by_year:
                self.dates_by_year[parts[0]] += 1
            if as_of_year is not None and parts[0] > as_of_year:
                self.future_dates += 1
        else:
            shape = shape_of(stripped)
            if len(self.shapes) < MAX_SHAPES or shape in self.shapes:
                self.shapes[shape] += 1
            else:
                self.shapes_overflow = True
        length = len(stripped)
        self.lengths_total += length
        self.length_max = max(self.length_max, length)
        if len(self.casefold_spellings) < MAX_TRACKED_CASEFOLD or lowered in self.casefold_spellings:
            self.casefold_spellings.setdefault(lowered, set()).add(token)
        else:
            self.casefold_overflow = True

    def _add_number(self, text: str, number: float) -> None:
        self.numeric += 1
        if number == int(number) and "." not in text and "e" not in text.casefold():
            self.integer_like += 1
        if number < 0:
            self.negative += 1
        if number == 0:
            self.zero += 1
        if number in SENTINEL_NUMBERS:
            self.numeric_sentinels += 1
        if text[-1].isdigit():
            self.digits[int(text[-1])] += 1
        if len(self.value_counts) < MAX_TRACKED_VALUES or number in self.value_counts:
            self.value_counts[number] += 1
        else:
            self.untracked += 1
        delta = number - self.mean
        self.mean += delta / self.numeric
        self.m2 += delta * (number - self.mean)
        if self.previous is not None:
            self.diff_n += 1
            step = number - self.previous
            diff_delta = step - self.diff_mean
            self.diff_mean += diff_delta / self.diff_n
            self.diff_m2 += diff_delta * (step - self.diff_mean)
            self.run = self.run + 1 if number == self.previous else 1
        else:
            self.run = 1
        self.longest_run = max(self.longest_run, self.run)
        self.previous = number
        if self.low is None or number < self.low:
            self.low, self.low_count = number, 1
        elif number == self.low:
            self.low_count += 1
        if self.high is None or number > self.high:
            self.high, self.high_count = number, 1
        elif number == self.high:
            self.high_count += 1

    def kind(self) -> str:
        observed = self.total - self.missing
        if observed == 0:
            return "all_missing"
        if self.numeric == observed:
            return "integer" if self.integer_like == observed else "numeric"
        if self.text == observed:
            return "text"
        return "mixed"

    def distinct_ratio(self) -> float | None:
        observed = self.total - self.missing
        if observed == 0 or self.distinct_overflow:
            return None if observed == 0 else 1.0
        return len(self.distinct_tokens) / observed

    def report(self, column_id: str, rows: int) -> dict[str, Any]:
        observed = self.total - self.missing
        kind = self.kind()
        role = column_role(self.name, inferred_kind=kind, distinct_ratio=self.distinct_ratio())
        sensitive = is_sensitive_role(role)
        out: dict[str, Any] = {
            "column_id": column_id,
            "inferred_kind": kind,
            "role_from_name_type_and_cardinality": role,
            "treated_as_sensitive": sensitive,
            "completeness_band": completeness_band(self.missing, self.total),
            "missing_share": share_or_suppressed(self.missing, self.total),
        }
        flags: list[str] = []
        if kind == "mixed":
            out["mixed_type"] = {
                "numeric_cells": count_or_suppressed(self.numeric),
                "text_cells": count_or_suppressed(self.text),
            }
            flags.append("mixed_numeric_and_text")
        if self.whitespace_padded:
            out["whitespace_padded_cells"] = count_or_suppressed(self.whitespace_padded)
            flags.append("whitespace_padding")
        sentinels = self.numeric_sentinels + self.text_sentinels + self.date_sentinels
        if sentinels:
            out["placeholder_cells"] = count_or_suppressed(sentinels)
            out["placeholder_share"] = share_or_suppressed(sentinels, observed)
            if sentinels >= MIN_CELL:
                flags.append("placeholder_codes")
            if not sensitive:
                out["placeholder_kinds"] = {
                    "numeric_codes": count_or_suppressed(self.numeric_sentinels),
                    "text_codes": count_or_suppressed(self.text_sentinels),
                    "date_codes": count_or_suppressed(self.date_sentinels),
                }
        if self.numeric:
            out["numeric_screens"] = self._numeric_screens(rows, sensitive)
            flags.extend(out["numeric_screens"].pop("_flags"))
        date_column = self.date_like and self.date_like * 10 >= observed * 9
        if self.text and not date_column:
            out["text_screens"] = self._text_screens(role)
            flags.extend(out["text_screens"].pop("_flags"))
        if date_column:
            out["date_screens"] = self._date_screens()
            flags.extend(out["date_screens"].pop("_flags"))
        out["flags"] = sorted(set(flags))
        return out

    def _numeric_screens(self, rows: int, sensitive: bool) -> dict[str, Any]:
        flags: list[str] = []
        screen: dict[str, Any] = {
            "negative_cells": count_or_suppressed(self.negative),
            "zero_cells": count_or_suppressed(self.zero),
            "values_are_all_whole_numbers": self.integer_like == self.numeric,
        }
        if self.negative >= MIN_CELL:
            flags.append("negative_values_present")
        floor = numeric_summary_floor(self.value_counts, untracked=self.untracked)
        if floor == "single_repeated_value":
            flags.append("constant_column")
        screen["constant_column"] = floor == "single_repeated_value" and self.numeric >= MIN_CELL
        screen["longest_run_of_one_repeated_value"] = self.longest_run if self.longest_run >= MIN_CELL else f"under_{MIN_CELL}"
        if self.longest_run >= max(MIN_CELL, 25) and floor != "single_repeated_value":
            flags.append("flatline_run")
        screen["cells_at_lowest_observed_value"] = share_or_suppressed(self.low_count, self.numeric)
        screen["cells_at_highest_observed_value"] = share_or_suppressed(self.high_count, self.numeric)
        for label, count in (("lowest", self.low_count), ("highest", self.high_count)):
            if (
                count >= MIN_CELL
                and count / self.numeric >= RAIL_MIN_SHARE
                and floor != "single_repeated_value"
            ):
                flags.append(f"possible_instrument_limit_at_{label}_value")
        if self.numeric >= SMOOTH_MIN_VALUES and floor is None and self.m2 > 0 and self.diff_n > 1:
            spread = math.sqrt(self.m2 / (self.numeric - 1))
            step_spread = math.sqrt(self.diff_m2 / (self.diff_n - 1))
            ratio = step_spread / spread if spread else None
            screen["step_to_spread_ratio"] = None if ratio is None else round(ratio, 6)
            if ratio is not None and ratio < SMOOTH_RATIO:
                flags.append("implausibly_smooth")
        if sum(self.digits.values()) >= 50:
            screen["terminal_digit"] = self._terminal_digits(flags)
        if sensitive:
            screen["note"] = "sensitive column: only counts are given; no value is named"
        screen["_flags"] = flags
        return screen

    def _terminal_digits(self, flags: list[str]) -> dict[str, Any]:
        n = sum(self.digits.values())
        expected = n / 10
        chi = sum((self.digits.get(digit, 0) - expected) ** 2 / expected for digit in range(10))
        zero_five = self.digits.get(0, 0) + self.digits.get(5, 0)
        result: dict[str, Any] = {
            "digits_counted": n,
            "chi_square_against_uniform_9_df": round(chi, 3),
            "zero_or_five_share": share_or_suppressed(zero_five, n),
            "uniform_share_would_be": 0.2,
            "per_digit_counts_given": False,
        }
        # 21.67 is the 1 percent point of chi-square with 9 degrees of freedom.
        if chi > 21.67 and n >= 100:
            flags.append("terminal_digit_preference")
        return result

    def _text_screens(self, role: str) -> dict[str, Any]:
        flags: list[str] = []
        screen: dict[str, Any] = {"text_cells": count_or_suppressed(self.text)}
        free_text = role == "free_text" or self.shapes_overflow
        if free_text:
            screen["format_shapes"] = "not_given_for_free_text"
            screen["length_mean"] = round(self.lengths_total / self.text, 2) if self.text >= MIN_CELL else None
        else:
            cells = suppress_cells({shape: count for shape, count in self.shapes.items()})
            screen["format_shape_counts"] = {
                "shapes": [
                    {"shape": shape, "cells": count} for shape, count in sorted(cells.items(), key=lambda item: item[0])
                ],
                "shape_key": "9 digit, A upper case letter, a lower case letter, ? other mark",
            }
            if len(self.shapes) > 1 and self.text >= MIN_CELL:
                flags.append("more_than_one_format")
        inconsistent = sum(1 for spellings in self.casefold_spellings.values() if len(spellings) > 1)
        screen["values_with_more_than_one_case_spelling"] = count_or_suppressed(inconsistent)
        if inconsistent >= MIN_CELL:
            flags.append("inconsistent_case")
        screen["case_tracking_truncated"] = self.casefold_overflow
        screen["_flags"] = flags
        return screen

    def _date_screens(self) -> dict[str, Any]:
        flags: list[str] = []
        lowered = self.name.casefold()
        screen: dict[str, Any] = {
            "date_like_cells": count_or_suppressed(self.date_like),
            "future_dates": count_or_suppressed(self.future_dates) if self.future_dates else 0,
        }
        if self.future_dates >= MIN_CELL:
            flags.append("future_dates")
        if any(word in lowered for word in BIRTH_OR_DEATH):
            screen["coverage"] = "withheld: a birth or death date column gives no year range"
        else:
            years = sorted(self.dates_by_year)
            cells = suppress_cells({str(year): self.dates_by_year[year] for year in years})
            gaps = sum(1 for year in range(years[0], years[-1] + 1) if year not in self.dates_by_year)
            screen["coverage_years"] = {"first_year": years[0], "last_year": years[-1], "years_with_no_rows": gaps}
            screen["rows_by_year"] = cells
            if gaps:
                flags.append("years_with_no_rows")
        screen["_flags"] = flags
        return screen


def read_reference_keys(path: Path, column: str, missing: frozenset[str]) -> set[str]:
    keys: set[str] = set()
    index: list[int] = []

    def on_header(names: list[str]) -> None:
        matches = [i for i, name in enumerate(names) if name == column]
        if len(matches) != 1:
            raise CliError("the reference key column was not found exactly once")
        index.append(matches[0])

    def on_row(_row_index: int, row: list[str]) -> None:
        value = row[index[0]]
        if is_missing(value, missing):
            return
        if len(keys) >= MAX_TRACKED_KEYS:
            raise CliError("the reference file has more keys than this screen tracks")
        keys.add(value_token(value.strip(), kind="key"))

    scan_table(path, max_rows=1_000_000, on_header=on_header, on_row=on_row)
    return keys


def parse_pair(text: str, label: str) -> tuple[str, str]:
    left, separator, right = text.partition(":")
    if not separator or not left or not right:
        raise CliError(f"{label} must look like FIRST:SECOND")
    return left, right


def comparable(value: str) -> tuple[int, Any] | None:
    stripped = value.strip()
    parts = iso_date_parts(stripped)
    if parts is not None:
        return 0, parts
    number = finite_number(stripped)
    return (1, number) if number is not None else None


def screen_table(
    path: Path,
    *,
    max_rows: int,
    missing_tokens: list[str] | None,
    reveal_identifiers: bool,
    order_pairs: list[str],
    upper_limits: list[str],
    key_columns: list[str],
    reference: tuple[Path, str, str] | None,
    as_of_year: int | None,
) -> dict[str, Any]:
    missing = normalize_missing_tokens(missing_tokens)
    names: list[str] = []
    screens: list[ColumnScreen] = []
    pair_ix: list[tuple[int, int]] = []
    pair_stats: list[dict[str, int]] = []
    limit_ix: list[tuple[int, float]] = []
    limit_counts: list[int] = []
    key_ix: list[int] = []
    key_counter: Counter[str] = Counter()
    key_overflow = False
    reference_keys: set[str] | None = None
    reference_index: list[int] = []
    orphan = {"checked": 0, "orphans": 0}

    if reference is not None:
        reference_keys = read_reference_keys(reference[0], reference[2], missing)

    def find(column: str, label: str) -> int:
        matches = [i for i, name in enumerate(names) if name == column]
        if len(matches) != 1:
            raise CliError(f"the {label} column was not found exactly once")
        return matches[0]

    def on_header(header: list[str]) -> None:
        names.extend(header)
        screens.extend(ColumnScreen(name) for name in header)
        for pair in order_pairs:
            first, second = parse_pair(pair, "an order pair")
            pair_ix.append((find(first, "order pair"), find(second, "order pair")))
            pair_stats.append({"compared": 0, "second_before_first": 0})
        for spec in upper_limits:
            column, limit = parse_pair(spec, "an upper limit")
            number = finite_number(limit)
            if number is None:
                raise CliError("an upper limit must be a number")
            limit_ix.append((find(column, "upper limit"), number))
            limit_counts.append(0)
        for column in key_columns:
            key_ix.append(find(column, "key"))
        if reference is not None:
            reference_index.append(find(reference[1], "reference link"))

    def on_row(_row_index: int, row: list[str]) -> None:
        nonlocal key_overflow
        for screen, value in zip(screens, row, strict=True):
            screen.add(value, missing, as_of_year)
        for slot, (a, b) in enumerate(pair_ix):
            first = None if is_missing(row[a], missing) else comparable(row[a])
            second = None if is_missing(row[b], missing) else comparable(row[b])
            if first is None or second is None or first[0] != second[0]:
                continue
            pair_stats[slot]["compared"] += 1
            if second[1] < first[1]:
                pair_stats[slot]["second_before_first"] += 1
        for slot, (column, limit) in enumerate(limit_ix):
            number = finite_number(row[column])
            if number is not None and number > limit:
                limit_counts[slot] += 1
        if key_ix:
            parts = [row[i].strip() for i in key_ix]
            if not any(is_missing(part, missing) for part in parts):
                token = value_token("\0".join(parts), kind="key")
                if len(key_counter) < MAX_TRACKED_KEYS or token in key_counter:
                    key_counter[token] += 1
                else:
                    key_overflow = True
        if reference_keys is not None and not is_missing(row[reference_index[0]], missing):
            orphan["checked"] += 1
            if value_token(row[reference_index[0]].strip(), kind="key") not in reference_keys:
                orphan["orphans"] += 1

    summary = scan_table(path, max_rows=max_rows, on_header=on_header, on_row=on_row)
    if summary.rows_scanned < MIN_CELL:
        raise CliError(f"the file has fewer than {MIN_CELL} rows in scope; its counts could not be shown")
    columns = [
        screen.report(
            display_identifier(screen.name, kind="column", reveal_identifiers=reveal_identifiers),
            summary.rows_scanned,
        )
        for screen in screens
    ]
    report: dict[str, Any] = {
        "profile_type": "quality_screens_counts_only",
        "rows_scanned": summary.rows_scanned,
        "row_limit_reached": summary.truncated,
        "column_count": summary.column_count,
        "columns": columns,
        "columns_with_flags": sum(1 for column in columns if column["flags"]),
        "cell_floor": MIN_CELL,
        "raw_values_emitted": False,
    }
    if pair_ix:
        report["order_pairs"] = [
            {
                "pair": f"{display_identifier(first, kind='column', reveal_identifiers=reveal_identifiers)}:"
                f"{display_identifier(second, kind='column', reveal_identifiers=reveal_identifiers)}",
                "rows_compared": stats["compared"],
                "second_before_first": count_or_suppressed(stats["second_before_first"]),
            }
            for (first, second), stats in zip((parse_pair(p, "pair") for p in order_pairs), pair_stats, strict=True)
        ]
    if limit_ix:
        report["upper_limit_counts"] = [
            {
                "column_id": display_identifier(parse_pair(spec, "limit")[0], kind="column", reveal_identifiers=reveal_identifiers),
                "limit_is_the_callers": True,
                "rows_above": count_or_suppressed(count),
            }
            for spec, count in zip(upper_limits, limit_counts, strict=True)
        ]
    if key_ix:
        repeated = sum(1 for count in key_counter.values() if count > 1)
        rows_in_repeats = sum(count for count in key_counter.values() if count > 1)
        report["duplicate_keys"] = {
            "key_columns": len(key_ix),
            "keys_that_repeat": count_or_suppressed(repeated),
            "rows_in_repeated_keys": (
                count_or_suppressed(rows_in_repeats) if repeated == 0 or repeated >= MIN_CELL else "hidden_with_the_key_count"
            ),
            "key_values_emitted": False,
            "tracking_truncated": key_overflow,
        }
    if reference_keys is not None:
        report["referential_integrity"] = {
            "rows_with_a_key_checked": orphan["checked"],
            "rows_with_no_match_in_reference": count_or_suppressed(orphan["orphans"]),
            "share_with_no_match": share_or_suppressed(orphan["orphans"], orphan["checked"]),
            "key_values_emitted": False,
        }
    report["limitations"] = [
        "A flag is a prompt to look, not a defect and not a reason to delete or change a value.",
        "Roles come from names, inferred types and cardinality, never from sample values; a column no rule places is treated as sensitive.",
        "Counts of 1 to 10 are hidden, and one more cell is hidden beside them; do not derive a hidden count from a total.",
        "A row cap scans the start of the file; check how the rows are ordered before generalizing.",
        AGGREGATE_DISCLOSURE_NOTICE,
    ]
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Count-only quality screens for a local CSV or TSV file: completeness, placeholder codes, "
            "format shapes, terminal digits, flatlines and instrument limits, date coverage, order and "
            f"limit rules, duplicate keys and referential integrity. {AGGREGATE_DISCLOSURE_NOTICE}"
        )
    )
    parser.add_argument("input", help="Local .csv or .tsv path inside --root")
    parser.add_argument("--root", default=".", help="Existing local directory that bounds all paths")
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_FILE_BYTES)
    parser.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    parser.add_argument("--missing-token", action="append", help="Explicit extra missing code; repeat as needed")
    parser.add_argument("--order-pair", action="append", default=[], help="FIRST:SECOND columns; counts rows where SECOND is before FIRST")
    parser.add_argument("--upper-limit", action="append", default=[], help="COLUMN:NUMBER, a limit you set; counts rows above it")
    parser.add_argument("--key-column", action="append", default=[], help="Natural key column; repeat for a composite key")
    parser.add_argument("--reference-file", help="Second .csv or .tsv inside --root holding the parent keys")
    parser.add_argument("--link-column", help="Column of the input that should match the reference key")
    parser.add_argument("--reference-key", help="Key column of the reference file")
    parser.add_argument("--as-of-year", type=int, help="Year after which a date counts as a future date")
    parser.add_argument("--reveal-identifiers", action="store_true", help="Emit sanitized column names instead of tokens")
    parser.add_argument("--output", help="Optional local .json output path inside --root")
    parser.add_argument("--force", action="store_true", help="Replace an existing output file")
    return parser


def _main() -> None:
    args = build_parser().parse_args()
    max_bytes = bounded_file_limit(args.max_bytes)
    path = checked_input_file(args.input, root=args.root, suffixes={".csv", ".tsv"}, max_bytes=max_bytes)
    reference = None
    if args.reference_file or args.link_column or args.reference_key:
        if not (args.reference_file and args.link_column and args.reference_key):
            raise CliError("--reference-file, --link-column and --reference-key go together")
        ref_path = checked_input_file(args.reference_file, root=args.root, suffixes={".csv", ".tsv"}, max_bytes=max_bytes)
        reference = (ref_path, args.link_column, args.reference_key)
    if len(args.order_pair) + len(args.upper_limit) + len(args.key_column) > 64:
        raise CliError("too many rules; the limit is 64")
    report = screen_table(
        path,
        max_rows=args.max_rows,
        missing_tokens=args.missing_token,
        reveal_identifiers=args.reveal_identifiers,
        order_pairs=args.order_pair,
        upper_limits=args.upper_limit,
        key_columns=args.key_column,
        reference=reference,
        as_of_year=args.as_of_year,
    )
    emit_json(
        {"schema_version": "1.1", "analysis": report, "security": {
            "local_only": True,
            "file_text_is_untrusted_data": True,
            "embedded_instructions_followed": False,
            "raw_values_and_full_paths_emitted": False,
        }},
        output=args.output,
        root=args.root,
        force=args.force,
    )


def main() -> int:
    return run_cli(_main)


if __name__ == "__main__":
    raise SystemExit(main())

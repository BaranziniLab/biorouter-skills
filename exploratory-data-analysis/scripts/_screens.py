#!/usr/bin/env python3
"""Shared helpers of the quality screens: cell suppression, roles and summary floors.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF).
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import date

# A count of 1 to 10 rows is never shown. The same number is the floor of the
# profile's value summaries (MIN_VALUE_SUMMARY_COUNT in _tabular.py).
MIN_CELL = 11

# Fixed placeholder codes. A screen may name one of these, because they are
# constants of this file and never a value read from the data.
NUMERIC_SENTINELS = (-9999.0, -999.0, -99.0, -9.0, -1.0, 99.0, 999.0, 9999.0, 99999.0, 999999.0)
TEXT_SENTINELS = (
    "n/a", "na", "nan", "null", "none", "unknown", "unk", "tbd", "test", "xxx", "missing",
    "not available", "not recorded", "?", "-", "--",
)
DATE_SENTINELS = ("1900-01-01", "1970-01-01", "9999-12-31", "0000-00-00", "1899-12-30")

_ROLE_PATTERNS = (
    ("identifier", re.compile(r"(^|[^a-z])(id|ids|uid|uuid|guid|mrn|key|pk|fk|accession|barcode|patient|person|subject|participant|empi|ssn|npi)([^a-z]|$)|_id$|id$")),
    ("quasi_identifier", re.compile(r"(birth|dob|death|age|zip|postal|sex|gender|race|ethnic|city|county|state|address|site|phone|email|initials|name)")),
    ("temporal", re.compile(r"(date|time|datetime|timestamp|_dt$|_at$|year|month|day)")),
    ("free_text", re.compile(r"(note|notes|comment|comments|text|narrative|description|report|summary|history|free)")),
)
SENSITIVE_ROLES = frozenset({"identifier", "quasi_identifier", "temporal", "free_text", "unclear"})


def column_role(name: str, *, inferred_kind: str, distinct_ratio: float | None) -> str:
    """Classify a column from its name, inferred type and cardinality only.

    The classification never looks at a sample value. A column that no rule
    places is `unclear`, and an unclear column is treated as sensitive.
    """

    lowered = name.strip().casefold()
    for role, pattern in _ROLE_PATTERNS:
        if pattern.search(lowered):
            return role
    if inferred_kind == "boolean":
        return "boolean"
    if inferred_kind in {"integer", "numeric"}:
        return "metric" if distinct_ratio is not None and distinct_ratio < 0.98 else "unclear"
    if inferred_kind == "text":
        if distinct_ratio is not None and distinct_ratio <= 0.2:
            return "dimension"
        return "unclear"
    return "unclear"


def is_sensitive_role(role: str) -> bool:
    return role in SENSITIVE_ROLES


def suppress_cells(counts: Mapping[str, int], *, floor: int = MIN_CELL) -> dict[str, int | None]:
    """Return counts with every cell of 1 to floor-1 hidden, plus one more.

    A hidden cell can be derived from a shown total, so when any cell is hidden
    the smallest remaining positive cell is hidden too. Zero cells stay shown.
    """

    hidden = {key for key, value in counts.items() if 0 < value < floor}
    if hidden:
        others = sorted(
            (value, key) for key, value in counts.items() if key not in hidden and value > 0
        )
        if others:
            hidden.add(others[0][1])
    return {key: (None if key in hidden else value) for key, value in counts.items()}


def count_or_suppressed(value: int, *, floor: int = MIN_CELL) -> int | str:
    """A single count, or the words that say it is 1 to floor-1."""

    return f"fewer_than_{floor}" if 0 < value < floor else value


def share_or_suppressed(part: int, whole: int, *, floor: int = MIN_CELL) -> float | str | None:
    """A share of a whole, hidden when either side is under the floor.

    A 0 percent or 100 percent share of a small group would state a fact about
    every row in it, so a share is also hidden when the part or the rest is
    between 1 and floor-1 rows, or when the whole is under the floor.
    """

    if whole <= 0:
        return None
    if whole < floor:
        return f"suppressed_whole_under_{floor}"
    rest = whole - part
    if 0 < part < floor or 0 < rest < floor:
        return f"suppressed_cell_under_{floor}"
    return part / whole


def completeness_band(missing: int, total: int) -> str | None:
    """Band a column by its share of non-missing cells; None when too small to say."""

    if total < MIN_CELL:
        return None
    present = (total - missing) / total
    if present > 0.99:
        return "complete"
    if present >= 0.95:
        return "mostly_complete"
    if present >= 0.80:
        return "incomplete"
    return "sparse"


def numeric_summary_floor(counts: Counter[float], *, untracked: int = 0) -> str | None:
    """Why a mean or spread of these values must be withheld, or None.

    This repeats the profile's rule (`value_summary_withheld_reason` in
    _tabular.py) for a value histogram: values shared by at least MIN_CELL rows
    are common; a summary needs MIN_CELL rare rows, or none and more than one
    common value.
    """

    total = sum(counts.values()) + untracked
    if total < MIN_CELL:
        return f"fewer_than_{MIN_CELL}_numeric_values"
    rare = sum(count for count in counts.values() if count < MIN_CELL)
    if untracked:
        return None if rare >= MIN_CELL else "rare_values_not_verified"
    if len(counts) == 1:
        return "single_repeated_value"
    if 0 < rare < MIN_CELL:
        return f"fewer_than_{MIN_CELL}_values_outside_common_values"
    return None


_ISO_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:[T ].*)?$")


def iso_date_parts(value: str) -> tuple[int, int, int] | None:
    """Year, month and day of an ISO 8601 date prefix, or None."""

    match = _ISO_DATE.match(value.strip())
    if not match:
        return None
    year, month, day = (int(group) for group in match.groups())
    try:
        date(year, month, day)
    except ValueError:
        return None
    return year, month, day


def shape_of(value: str) -> str:
    """The format shape of a value: digits become 9, letters A or a, other marks stay."""

    shaped = []
    for character in value.strip():
        if character.isdigit():
            shaped.append("9")
        elif character.isalpha():
            shaped.append("A" if character.isupper() else "a")
        else:
            shaped.append(character if character in "-_/.:@ " else "?")
    return "".join(shaped)


def wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float] | None:
    """Wilson score interval of a proportion."""

    if total <= 0:
        return None
    phat = successes / total
    denominator = 1 + z * z / total
    centre = (phat + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(phat * (1 - phat) / total + z * z / (4 * total * total)) / denominator
    return max(0.0, centre - margin), min(1.0, centre + margin)


def sequence_longest_run(values: Sequence[float]) -> int:
    """Length of the longest run of one repeated value."""

    longest = current = 0
    previous: float | None = None
    for value in values:
        current = current + 1 if previous is not None and value == previous else 1
        longest = max(longest, current)
        previous = value
    return longest

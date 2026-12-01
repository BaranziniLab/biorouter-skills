# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the pdf-pii-redaction skill for Biorouter.
"""
Finds personal identifiers in the text of one PDF page and returns where they
are: spans of the text, never a printed value.

The patterns are phi-deidentification's (phi_patterns.py), applied in the order
its Scrubber applies them, so one pattern sees the placeholders the earlier ones
left. A map from the working text back to the page text says which characters
each replacement covered. On top of them this module adds a few rules for
letters and forms (names after a salutation or a signature label, record
numbers of seven or eight digits), the person's own list of terms, and the
search for every value found on one page on every other page of the file.

Nothing here prints, reads files, starts programs or uses the network.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import phi_patterns as P


@dataclass(frozen=True)
class Span:
    """Characters [start, end) of a page text that hold an identifier of `kind`.

    `value` is the text of the span. It stays in memory: the propagation search and
    the leak check use it, and no report, manifest or message ever holds it."""

    kind: str
    start: int
    end: int
    value: str


# A placeholder an earlier pattern wrote ("[ID]", "[90_OR_OLDER]"), which no later pattern
# replaces again (the same test as phi-deidentification's Scrubber).
PLACEHOLDER = re.compile(r"\[[A-Z0-9_]+\]")

# Kinds whose whole match is removed, label and number together ("92 years old",
# "Age: 93", a whole date), rather than only the part the pattern replaces.
WHOLE_MATCH_KINDS = frozenset({"date", "age", "birth_year"})

# Names after a salutation or a signature or routing label, which letters, referrals
# and forms carry and phi-deidentification's table patterns do not look for.
_NAME_WORD = r"[A-Z][a-zA-Z'\u2019-]+"
_NAME = _NAME_WORD + r"(?:[ \t]+[A-Z]\.)?(?:[ \t]+" + _NAME_WORD + r"){0,2}"
EXTRA_PATTERNS: list[tuple[str, re.Pattern, str]] = [
    # "Dear Jane Roe," and "Dear Jane,": the name before the comma or the line end.
    ("name", re.compile(r"\b(?:Dear|DEAR)\s+(?P<v>" + _NAME + r")(?=\s*[,:\n\r]|\s*$)"), "v"),
    # A name after a label with a colon: "Signed: Jane Roe", "Attending: Ann Lee",
    # "Referring physician: Ann Lee", "cc: Ann Lee", "To: Ann Lee".
    ("name", re.compile(r"(?i:\b(?:signed|signature|electronically\s+signed\s+by|signed\s+by|attending"
                        r"|physician|provider|referring(?:\s+(?:physician|provider|doctor|clinician))?"
                        r"|dictated\s+by|transcribed\s+by|author|attn|to|from|cc|recipient|sender"
                        r"|witness|interpreter|guardian|caregiver|emergency\s+contact)\b)\s*:\s*"
                        r"(?:(?:Dr|Mr|Mrs|Ms|Mx|Prof)\.?\s+)?(?P<v>" + _NAME + r")"), "v"),
    # A title and a name with a middle initial ("Mr. John Q. Public"), which the table
    # pattern stops short of.
    ("name", re.compile(r"\b(?:Mr|Mrs|Ms|Mx|Miss|Dr|Prof)\.?[ \t]+(?P<v>" + _NAME + r")"), "v"),
    # A record number of seven or eight digits written alone: the table patterns take nine
    # or more, and a medical record number is often shorter. Decimals and grouped
    # numbers ("1,234,567", "1234567.5") are left alone.
    ("number", re.compile(r"(?<![\w.,/-])(?P<v>\d{7,8})(?![\w,]|\.\d)"), "v"),
]

# Words that start with a capital letter in ordinary text and are never searched for
# alone, even when a name pattern took them in ("Patient: Jane Roe Admitted ...").
NOT_NAME_TOKENS = frozenset("""
the this that these those and but for with from into onto over under after before during
date name names patient patients page pages admitted discharged seen signed signature
dear sir madam doctor nurse clinic hospital department center centre health medical
report reports summary history plan note notes letter referral consent form forms
monday tuesday wednesday thursday friday saturday sunday january february march april
may june july august september october november december today tomorrow yesterday
mr mrs ms mx dr prof miss
mrn dob ssn id tel fax phone email address account acct age sex gender male female room bed
unit ward floor suite apt
""".split())


def _scrubber_patterns(reference_year: int) -> list[tuple[str, object, object]]:
    """phi-deidentification's patterns in its Scrubber's order: the dates in any script
    before the first date pattern, and the birth year after "born" or "DOB" before the
    telephone patterns. (No locale pack: these are the US and international patterns.)"""
    patterns = [(kind, rx, P._capped_year(repl, reference_year) if repl in (P._year_of, P._year_and_month) else repl)
                for kind, rx, repl in P.PATTERNS]
    at = next(i for i, (kind, _, _) in enumerate(patterns) if kind == "phone")
    first_date = next(i for i, (kind, _, _) in enumerate(patterns) if kind == "date")
    dates = P.DatesInAnyScript(reference_year)
    return (patterns[:first_date] + [("date", dates, dates.replacement)] + patterns[first_date:at]
            + [P.birth_year_pattern(reference_year)] + patterns[at:])


class _Hit:
    """A date found by find_dates, shaped like a regular expression match."""

    def __init__(self, h: P.DateHit):
        self._h = h

    def span(self) -> tuple[int, int]:
        return self._h.start, self._h.end

    def group(self, _index: int = 0) -> str:
        return self._h.text

    @property
    def year(self) -> int | None:  # what DatesInAnyScript.replacement reads
        return self._h.year


def _matches(rx, work: str, reference_year: int):
    if isinstance(rx, P.DatesInAnyScript):
        return [_Hit(h) for h in P.find_dates(work, reference_year)]
    return list(rx.finditer(work))


def _common_ends(a: str, b: str) -> tuple[int, int]:
    """Lengths of the common prefix and the common suffix of a and b, not overlapping."""
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    s = 0
    while s < min(len(a), len(b)) - p and a[len(a) - 1 - s] == b[len(b) - 1 - s]:
        s += 1
    return p, s


def _whole_cut(m) -> tuple[int, int]:
    """The value of a date or an age with nothing kept: the named value when the pattern
    has one, else everything after its label, else the whole match ("admitted 14/3"
    loses 14/3, "Age: 93" loses 93, "92 years old" goes whole)."""
    groups = m.groupdict() if hasattr(m, "groupdict") else {}
    if groups.get("v") is not None:
        return m.span("v")
    a, b = m.span()
    if groups.get("label") is not None:
        a = m.end("label")
        while a < b and not m.string[a].isalnum():
            a += 1
    return a, b


def _original_span(index: list[int], a: int, b: int) -> tuple[int, int] | None:
    covered = [i for i in index[a:b] if i >= 0]
    return (min(covered), max(covered) + 1) if covered else None


def _one_line(sp: Span, text: str) -> Span:
    """A name ends at a line break ("Dr. Ann Lee", not the first word of the next line) and
    before a trailing label word the name pattern took in ("Jane Roe" of "Jane Roe MRN")."""
    if sp.kind != "name":
        return sp
    end = sp.start + (m.start() if (m := re.search(r"[\r\n]", sp.value)) else len(sp.value))
    while True:
        while end > sp.start and text[end - 1].isspace():
            end -= 1
        last = re.search(r"[^\s,]+$", text[sp.start:end])
        if not last or last.start() == 0 or last.group(0).casefold() not in NOT_NAME_TOKENS:
            break
        end = sp.start + last.start()
        while end > sp.start and text[end - 1] in " \t,":
            end -= 1
    return Span(sp.kind, sp.start, end, text[sp.start:end])


def pattern_spans(text: str, reference_year: int) -> list[Span]:
    """Every span of `text` that phi-deidentification's patterns would replace, as
    characters of `text` itself."""
    spans: list[Span] = []
    if not text or not text.strip():
        return spans
    work = text
    index = list(range(len(text)))  # index[i]: the character of `text` that work[i] came from, or -1
    patterns = _scrubber_patterns(reference_year)
    for _ in range(3):  # as the Scrubber does: a replacement never creates a new match, but check
        before = work
        for kind, rx, repl in patterns:
            pieces: list[str] = []
            new_index: list[int] = []
            last = 0
            changed = False
            for m in _matches(rx, work, reference_year):
                a, b = m.span()
                if a < last:
                    continue
                old = m.group(0)
                if PLACEHOLDER.fullmatch(old):
                    continue
                new = repl(m) if callable(repl) else repl
                if new is None or new == old:
                    continue
                p, s = _common_ends(old, new)
                cut = _whole_cut(m) if kind in WHOLE_MATCH_KINDS else (a + p, b - s)
                orig = _original_span(index, *cut)
                if orig:
                    spans.append(Span(kind, orig[0], orig[1], text[orig[0]:orig[1]]))
                pieces.append(work[last:a + p])
                new_index.extend(index[last:a + p])
                middle = new[p:len(new) - s]
                pieces.append(middle)
                new_index.extend([-1] * len(middle))
                last = b - s
                changed = True
            if changed:
                pieces.append(work[last:])
                new_index.extend(index[last:])
                work, index = "".join(pieces), new_index
        if work == before:
            break
    return [_one_line(sp, text) for sp in spans]


def extra_spans(text: str) -> list[Span]:
    out: list[Span] = []
    for kind, rx, group in EXTRA_PATTERNS:
        for m in rx.finditer(text):
            if m.group(group) is None:
                continue
            a, b = m.span(group)
            value = text[a:b]
            if kind == "name" and P._is_category_value(value):
                continue
            out.append(_one_line(Span(kind, a, b, value), text))
    return out


def term_pattern(terms: list[str]) -> re.Pattern | None:
    """One case-blind pattern for the person's terms, each matched as whole words with any
    run of spaces or line breaks between its words."""
    parts = []
    for term in sorted({t.strip() for t in terms if t.strip()}, key=len, reverse=True):
        words = term.split()
        parts.append(r"\s+".join(re.escape(w) for w in words))
    if not parts:
        return None
    return re.compile(r"(?i)(?<!\w)(?:" + "|".join(parts) + r")(?!\w)")


def term_spans(text: str, pattern: re.Pattern | None, kind: str = "listed_term") -> list[Span]:
    if pattern is None or not text:
        return []
    return [Span(kind, m.start(), m.end(), m.group(0)) for m in pattern.finditer(text)]


def _per_line(text: str, reference_year: int) -> list[Span]:
    out: list[Span] = []
    for m in re.finditer(r"[^\r\n]+", text):
        line, at = m.group(0), m.start()
        for sp in pattern_spans(line, reference_year) + extra_spans(line):
            out.append(Span(sp.kind, sp.start + at, sp.end + at, sp.value))
    return out


def find_spans(text: str, reference_year: int, terms: re.Pattern | None = None,
               lines_only: bool = False) -> list[Span]:
    """Pattern, extra-rule and listed-term spans of one page text.

    The patterns run on each line alone, so a label at the end of one line never takes a
    word of the next one and hides it from the patterns after it ("Patient: Jane Roe" over
    "Account 12345"). Unless `lines_only`, they also run on the whole page, which finds a
    value written on the line after its label; both sets of spans are kept. The leak check
    runs on lines only: on a page with boxes burnt into it, a label whose value was removed
    is followed by the next line's first word."""
    spans = _per_line(text, reference_year)
    if not lines_only:
        spans += pattern_spans(text, reference_year) + extra_spans(text)
    return spans + term_spans(text, terms)


# ---------------------------------------------------------------- the same value elsewhere

def _norm_words(s: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", s.casefold()))


def propagation_terms(spans: list[Span]) -> list[str]:
    """What to look for on every page once a value was found on one: each value of four or
    more letters or digits, and each word of a name that is not an ordinary word."""
    out: set[str] = set()
    for sp in spans:
        value = sp.value.strip()
        if len(re.sub(r"[\W_]", "", value)) >= 4:
            out.add(value)
        if sp.kind in ("name", "listed_term"):
            for w in re.findall(r"[A-Z][a-zA-Z'\u2019-]{2,}", value):
                if w.casefold() not in NOT_NAME_TOKENS and w.casefold() not in P.CATEGORY_WORDS:
                    out.add(w)
    return sorted(out, key=len, reverse=True)


def leak_values(spans: list[Span]) -> set[str]:
    """The normalised values the leak check looks for in the output: everything the search
    for the same value elsewhere looked for (each value of four or more letters or digits,
    each word of a name), since every one of them was burnt wherever it was found."""
    out = set()
    for term in propagation_terms(spans):
        n = _norm_words(term)
        if n:
            out.add(n)
    return out


def leaked_values(text: str, values: set[str]) -> int:
    """How many of `values` appear in `text` as whole words (normalised alike)."""
    hay = " " + _norm_words(text) + " "
    return sum(1 for v in values if " " + v + " " in hay)

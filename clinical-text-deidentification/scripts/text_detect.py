# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the clinical-text-deidentification skill for Biorouter.
"""
Finds personal identifiers in free clinical text and returns where they are: spans of
the text, never a printed value. There is no model layer; every layer is a pattern, a
rule or a word list, and each one is listed in LAYERS.

Layers, in the order they run on every window of the text:

  patterns   phi-deidentification's identifier patterns and date finder (phi_patterns.py),
             applied in the order its Scrubber applies them
  labelled   names, employers and schools after a label, a title, a salutation, a
             relationship word or "named"; record numbers of seven or eight digits
  addresses  street addresses, post office boxes and the larger US cities
  gazetteer  English given and family names from names_en.py, found without a label
  terms      the person's own list of names and numbers

then one pass over the whole text that finds every other occurrence of each value the
layers found (the same name on a later line, a surname alone).

A layer that raises, finds nothing in its own built-in test text, or leaves part of the
text unread stops the run (LayerFailure); no layer is optional and none can be turned off.
Matching is offset preserving: the text is searched as it is, after a one-to-one mapping
of fullwidth and no-break characters and the removal of invisible format characters, and
every span is mapped back to characters of the original.

Nothing here prints, reads files, starts programs or uses the network.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

import names_en as N
import phi_patterns as P


class LayerFailure(Exception):
    """A layer could not run or failed its own test; the run writes nothing (exit 3)."""


@dataclass(frozen=True)
class Span:
    """Characters [start, end) of a text that hold an identifier of `kind`. `value` is the
    text of the span; it stays in memory and no report, manifest or message holds it."""

    kind: str
    start: int
    end: int
    value: str


# The kinds a person sees in a placeholder, one per kind phi_patterns reports or a layer adds.
TYPE_OF_KIND = {
    "name": "PERSON", "person": "PERSON", "date": "DATE", "age": "AGE", "birth_year": "AGE",
    "phone": "PHONE", "email": "EMAIL", "url": "URL", "ssn": "SSN", "zip": "ZIP", "address": "ADDRESS",
    "geo": "PLACE", "place": "PLACE", "ip": "IP", "org": "ORG", "listed_term": "TERM",
    "id": "ID", "account": "ID", "health_plan": "ID", "device": "ID", "vehicle": "ID", "social": "ID",
    "code": "ID", "biometric": "ID", "photo": "ID", "number": "ID",
}
TYPES = tuple(sorted(set(TYPE_OF_KIND.values())))
_PRIORITY = ("SSN", "ID", "PHONE", "EMAIL", "URL", "IP", "ZIP", "ADDRESS", "DATE", "AGE", "PERSON", "ORG",
             "PLACE", "TERM")


def type_of(kind: str) -> str:
    return TYPE_OF_KIND.get(kind, "ID")


# ---------------------------------------------------------------- the text as it is searched

def clean(text: str) -> tuple[str, list[int]]:
    """The text as the layers search it, and for each character of it the index of the
    character of `text` it came from. Invisible format characters (zero-width, bidi marks,
    soft hyphens, the byte order mark) are dropped, and a fullwidth or compatibility
    character that folds to one character, as does a no-break or other space, is replaced
    by it, so a name or a number split or disguised that way is still found. The result is
    never longer than the text, and every span maps back."""
    out: list[str] = []
    index: list[int] = []
    for i, ch in enumerate(text):
        cat = unicodedata.category(ch)
        if cat == "Cf":
            continue
        if cat == "Zs" and ch != " ":
            ch = " "
        elif ord(ch) > 127:
            folded = unicodedata.normalize("NFKC", ch)
            if len(folded) == 1:
                ch = folded
        out.append(ch)
        index.append(i)
    return "".join(out), index


def invisible_count(text: str) -> int:
    return sum(1 for ch in text if unicodedata.category(ch) == "Cf")


# ---------------------------------------------------------------- phi-deidentification's patterns

PLACEHOLDER = re.compile(r"\[[A-Z0-9_]+\]")
WHOLE_MATCH_KINDS = frozenset({"date", "age", "birth_year"})


def _scrubber_patterns(reference_year: int) -> list[tuple[str, object, object]]:
    """phi-deidentification's patterns in its Scrubber's order: the dates in any script
    before the first date pattern, and the birth year after "born" or "DOB" before the
    telephone patterns."""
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
    def year(self) -> int | None:
        return self._h.year


def _matches(rx, work: str, reference_year: int):
    if isinstance(rx, P.DatesInAnyScript):
        return [_Hit(h) for h in P.find_dates(work, reference_year)]
    return list(rx.finditer(work))


def _common_ends(a: str, b: str) -> tuple[int, int]:
    p = 0
    while p < min(len(a), len(b)) and a[p] == b[p]:
        p += 1
    s = 0
    while s < min(len(a), len(b)) - p and a[len(a) - 1 - s] == b[len(b) - 1 - s]:
        s += 1
    return p, s


def _whole_cut(m) -> tuple[int, int]:
    """The value of a date or an age with nothing kept: the named value when the pattern
    has one, else everything after its label, else the whole match."""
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
    """A name ends at a line break and before a trailing label word the name pattern took in
    ("Jane Roe" of "Jane Roe MRN")."""
    if sp.kind != "name":
        return sp
    s, e = trim_name(sp.value)
    if e <= s:
        return Span(sp.kind, sp.start, sp.start, "")
    return Span(sp.kind, sp.start + s, sp.start + e, text[sp.start + s:sp.start + e])


def pattern_spans(text: str, reference_year: int) -> list[Span]:
    """Every span of `text` that phi-deidentification's patterns would replace, as
    characters of `text` itself."""
    spans: list[Span] = []
    if not text or not text.strip():
        return spans
    work = text
    index = list(range(len(text)))
    patterns = _scrubber_patterns(reference_year)
    for _ in range(3):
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


# ---------------------------------------------------------------- names

_WORD = r"(?:[A-Z][A-Za-z'\u2019\-]*[a-z]|[A-Z][A-Z'\u2019\-]{2,})"
_PARTICLE = r"(?:(?:de|del|della|la|las|los|van|von|der|den|di|da|dos|bin|ibn|al|el|le|ter|ten)[ \t]+)"
_TOKEN = r"(?:[A-Z]\.|" + _PARTICLE + r"{0,2}" + _WORD + r")"
_NAME4 = _WORD + r"(?:[ \t]+" + _TOKEN + r"){0,3}"
_NAME3 = _WORD + r"(?:[ \t]+" + _TOKEN + r"){0,2}"
_WORDC = r"[A-Z][A-Za-z'\u2019\-]*[a-z]"  # no all-capital words: an acronym such as ABVD is not a name
_TOKENC = r"(?:[A-Z]\.|" + _PARTICLE + r"{0,2}" + _WORDC + r")"
_NAME3C = _WORDC + r"(?:[ \t]+" + _TOKENC + r"){0,2}"
_NAME4C = _WORDC + r"(?:[ \t]+" + _TOKENC + r"){0,3}"
_LAST_FIRST = _WORD + r",[ \t]+" + _WORD + r"(?:[ \t]+[A-Z]\.?)?"
_TITLE = r"(?:Mr|Mrs|Ms|Mx|Miss|Dr|Prof|Professor|Nurse|Rev|Pastor|Rabbi|Imam|Judge|Officer|Sgt|Capt)"
_OPT_TITLE = r"(?:" + _TITLE + r"\.?[ \t]+)?"

NAME_LABELS = (
    r"(?:patient(?:'s)?[ \t]+name|pt[ \t]+name|patient|pt|client|resident|subject|participant|name|full[ \t]+name"
    r"|legal[ \t]+name|preferred[ \t]+name|maiden[ \t]+name|alias|mother|father|parent|guardian|spouse|husband|wife"
    r"|partner|son|daughter|sibling|brother|sister|next[ \t]+of[ \t]+kin|nok|emergency[ \t]+contact|contact"
    r"|contact[ \t]+person|caregiver|guarantor|insured|subscriber|responsible[ \t]+party|informant|historian"
    r"|interpreter|witness|employer|nurse|rn|physician|doctor|md|pcp|attending|provider|surgeon|therapist"
    r"|pharmacist|social[ \t]+worker|case[ \t]+manager|referring(?:[ \t]+(?:physician|provider|doctor|clinician))?"
    r"|ordering(?:[ \t]+provider)?|author|dictated(?:[ \t]+by)?|transcribed(?:[ \t]+by)?|signed(?:[ \t]+by)?"
    r"|electronically[ \t]+signed(?:[ \t]+by)?|cosigned(?:[ \t]+by)?|reviewed[ \t]+by|seen[ \t]+by|signature"
    r"|attn|to|from|cc|bcc|recipient|sender|cc'd)"
)
_RELATIVES = (r"(?:wife|husband|spouse|partner|fianc[e\u00e9]e?|mother|father|mom|dad|parent|son|daughter|brother|sister"
              r"|sibling|aunt|uncle|cousin|niece|nephew|grandson|granddaughter|grandmother|grandfather|grandson"
              r"|stepson|stepdaughter|stepmother|stepfather|friend|neighbou?r|roommate|caregiver|caretaker|boyfriend"
              r"|girlfriend|ex-husband|ex-wife|landlord|boss|coworker|employer|pastor|teacher|sponsor|guardian)")

# (kind, pattern, group name or None for the whole match)
LABELLED: list[tuple[str, re.Pattern, str]] = [
    ("name", re.compile(r"\b(?:Dear|DEAR)[ \t]+" + _OPT_TITLE + r"(?P<v>" + _NAME3 + r")(?=[ \t]*[,:\n\r]|[ \t]*$)"), "v"),
    ("name", re.compile(r"(?i:\b" + NAME_LABELS + r"\b)[ \t]*[:\-][ \t]*" + _OPT_TITLE + r"(?P<v>" + _LAST_FIRST + r"|" + _NAME4 + r")"), "v"),
    ("name", re.compile(r"(?i:\b" + _TITLE + r")\.?[ \t]+(?P<v>" + _NAME3 + r")"), "v"),
    ("name", re.compile(r"(?i:\b(?:his|her|their|patient'?s|pt'?s|the[ \t]+patient'?s|my|our|your)[ \t]+" + _RELATIVES
                        + r")\b[ \t]*,?[ \t]*(?i:(?:named|called|is|was)[ \t]+)?" + _OPT_TITLE + r"(?P<v>" + _NAME3C + r")"), "v"),
    ("name", re.compile(r"(?i:\b(?:named|called|known[ \t]+as|aka|a\.k\.a\.))[ \t]+" + _OPT_TITLE + r"(?P<v>" + _NAME4C + r")"), "v"),
    ("name", re.compile(r"(?i:\b(?:patient|pt|client)[ \t]+)(?P<v>" + _NAME3C + r")"), "v"),
    ("name", re.compile(r"(?i:\b(?:seen|signed|dictated|reviewed|transcribed|cosigned|examined|interviewed|referred"
                        r"|evaluated|accompanied)[ \t]+by[ \t]+)" + _OPT_TITLE + r"(?P<v>" + _NAME3C + r")"), "v"),
    ("name", re.compile(r"(?i:\b(?:spoke|spoken|talked|met|called|visited)[ \t]+(?:with|to)[ \t]+)" + _OPT_TITLE
                        + r"(?P<v>" + _NAME3C + r")"), "v"),
    # Dates written with a two-digit year, which the table patterns leave alone.
    ("date", re.compile(r"(?<![\w./\-])(?P<v>(?:0?[1-9]|1[0-2])[/\-](?:0?[1-9]|[12]\d|3[01])[/\-]\d{2})(?![\w/\-])"), "v"),
    ("date", re.compile(r"(?<![\w./\-])(?P<v>(?:0?[1-9]|[12]\d|3[01])\.(?:0?[1-9]|1[0-2])\.(?:\d{2}|\d{4}))(?![\w.\-])"), "v"),
    ("org", re.compile(r"(?i:\b(?:employer|employed[ \t]+(?:by|at)|works?[ \t]+(?:for|at)|worked[ \t]+(?:for|at)"
                       r"|attends|attended|student[ \t]+at|teaches[ \t]+at|taught[ \t]+at|volunteers?[ \t]+at|school|workplace)\b)[ \t]*[:\-]?[ \t]*(?:(?i:the)[ \t]+)?"
                       r"(?P<v>" + _WORD + r"(?:[ \t]+(?:&|and|of|for|Inc\.?|LLC|Corp\.?|Co\.?|[A-Z][\w.&'\-]*)){0,5})"), "v"),
    # A record number of seven or eight digits written alone: the table patterns take nine or more.
    ("number", re.compile(r"(?<![\w.,/\-])(?P<v>\d{7,8})(?![\w,]|\.\d)"), "v"),
]

# Words after a label that are not a name ("Patient: Male", "Seen by: Clinic staff").
_NOT_NAME_WORDS = N.NOT_PART_OF_A_NAME | N.HEADING_WORDS


def _tokens(value: str) -> list[str]:
    return re.findall(r"[^\s,]+", value)


def trim_name(value: str) -> tuple[int, int]:
    """(start, end) within `value` of the part that is a name: it ends at a line break and
    drops leading or trailing words that are ordinary clinical words ("Jane Roe MRN",
    "Patient Education"). (0, 0) means no name is left."""
    m = re.search(r"[\r\n]", value)
    end = m.start() if m else len(value)
    start = 0
    while True:
        seg = value[start:end]
        first = re.match(r"[^\s,]+", seg)
        if first and first.group(0).casefold().rstrip(".:") in _NOT_NAME_WORDS and start + first.end() < end:
            start += first.end()
            while start < end and value[start] in " \t,":
                start += 1
            continue
        break
    while end > start:
        while end > start and value[end - 1] in " \t,.":
            end -= 1
        last = re.search(r"[^\s,]+$", value[start:end])
        if last and last.start() > 0 and last.group(0).casefold() in _NOT_NAME_WORDS:
            end = start + last.start()
            continue
        break
    seg = value[start:end]
    if not seg or seg.casefold() in _NOT_NAME_WORDS or P._is_category_value(seg):
        return 0, 0
    if len(_tokens(seg)) == 1 and seg.casefold() in _NOT_NAME_WORDS:
        return 0, 0
    return start, end


def labelled_spans(text: str) -> list[Span]:
    out: list[Span] = []
    for kind, rx, group in LABELLED:
        for hit in rx.finditer(text):
            if hit.group(group) is None:
                continue
            a, b = hit.span(group)
            value = text[a:b]
            if kind == "org":
                b = a + len(value.rstrip(" \t,"))
                if b > a and (re.search(r"(?<![\w])(?:Inc|Corp|Co|Ltd)$", text[a:b]) and text[b:b + 1] == "."):
                    b += 1
            if kind == "name":
                s, e = trim_name(value)
                if e <= s:
                    continue
                a, b = a + s, a + e
                if rx.pattern.startswith("(?i:\\b(?:patient|pt|client)[ \\t]+)") and \
                        text[a:b].split()[0].casefold() in N.HEADING_WORDS:
                    continue
            out.append(Span(kind, a, b, text[a:b]))
    return out


# ---------------------------------------------------------------- the word lists

_WORD_TOKEN = re.compile(r"(?<![\w'\u2019\-])(?:[A-Z][A-Za-z'\u2019\-]*[a-z]|[A-Z]{3,}|[A-Z]\.)(?![\w])")


def _class_of(tok: str) -> str:
    """F a given name, A one that is also an ordinary word, L a family name, I an initial,
    O anything else."""
    if re.fullmatch(r"[A-Z]\.", tok):
        return "I"
    c = tok.casefold()
    plain = re.sub(r"['\u2019\-]", "", c)
    if plain != c and plain in N.LAST:
        return "L"
    if c in N.NOT_PART_OF_A_NAME or c in N.HEADING_WORDS:
        return "O"
    if tok.isupper() and len(tok) > 2 and c in N.AMBIGUOUS_FIRST:
        return "A"
    if c in N.AMBIGUOUS_FIRST:
        return "A"
    if c in N.FIRST:
        return "F"
    if c in N.LAST:
        return "L"
    return "O"


def gazetteer_spans(text: str) -> list[Span]:
    """Runs of capitalised words, one space apart on one line, that hold a given name, or two
    name words (a family name beside a given name or another family name). A word that is also
    an ordinary word counts only beside another name word."""
    toks = [(m.start(), m.end(), _class_of(m.group(0))) for m in _WORD_TOKEN.finditer(text)]
    out: list[Span] = []
    i = 0
    while i < len(toks):
        j = i
        while j + 1 < len(toks) and re.fullmatch(r"[ \t]+", text[toks[j][1]:toks[j + 1][0]]):
            j += 1
        # toks[i..j] is one run of adjacent capitalised words
        k = i
        while k <= j:
            if toks[k][2] in ("O",):
                k += 1
                continue
            m_ = k
            while m_ + 1 <= j and toks[m_ + 1][2] != "O":
                m_ += 1
            group = toks[k:m_ + 1]
            classes = [c for _, _, c in group if c != "I"]
            name_words = len(classes)
            has_first = "F" in classes
            keep = has_first or name_words >= 2
            if keep and classes and not all(c == "A" for c in classes):
                a, b = group[0][0], group[-1][1]
                while a < b and group[0][2] == "I" and len(group) > 1:  # a leading initial alone is not a name
                    break
                out.append(Span("name", a, b, text[a:b]))
            k = m_ + 1
        i = j + 1
    return out


_CITY_RX = re.compile(r"(?<![\w])(?:" + "|".join(
    re.escape(c).replace(r"\ ", r"[ \t]+") for c in sorted(N.CITIES, key=len, reverse=True)) + r")(?![\w])",
    re.IGNORECASE)

_SUFFIX = (r"(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|Court|Ct|Way|Place|Pl|Highway|Hwy"
           r"|Terrace|Ter|Circle|Cir|Parkway|Pkwy|Square|Sq|Alley|Trail|Loop|Plaza)")
_STREET_WORD = r"(?:\d+(?:st|nd|rd|th)|[A-Z][A-Za-z.'\u2019\-]*)"
_ADDRESS_RX = [
    re.compile(r"(?<![\w.,/\-])\d{1,6}[ \t]+(?:[NSEW]\.?[ \t]+|North[ \t]+|South[ \t]+|East[ \t]+|West[ \t]+)?(?:"
               + _STREET_WORD + r"[ \t]+){1,4}" + _SUFFIX + r"\b\.?(?:[ \t,]+(?:Apt|Apartment|Unit|Suite|Ste|Room|Rm|#)\.?[ \t]*[\w\-]+)?"),
    re.compile(r"(?i:\bP\.?[ \t]?O\.?[ \t]+Box)[ \t]+\d+"),
]


def address_spans(text: str) -> list[Span]:
    out = [Span("address", w.start(), w.end(), w.group(0)) for rx in _ADDRESS_RX for w in rx.finditer(text)]
    for m in _CITY_RX.finditer(text):
        if m.group(0)[0].isupper():
            out.append(Span("place", m.start(), m.end(), m.group(0)))
    return out


def term_pattern(terms: list[str]) -> re.Pattern | None:
    """One case-blind pattern for the person's terms, each matched as whole words with any
    run of spaces or line breaks between its words."""
    parts = []
    for term in sorted({t.strip() for t in terms if t.strip()}, key=len, reverse=True):
        parts.append(r"\s+".join(re.escape(w) for w in term.split()))
    if not parts:
        return None
    return re.compile(r"(?i)(?<!\w)(?:" + "|".join(parts) + r")(?!\w)")


def term_spans(text: str, rx: re.Pattern | None) -> list[Span]:
    if rx is None or not text:
        return []
    return [Span("listed_term", w.start(), w.end(), w.group(0)) for w in rx.finditer(text)]


# ---------------------------------------------------------------- windows

WINDOW = 20000
OVERLAP = 500


def windows(work: str) -> list[tuple[int, str]]:
    """(offset, chunk) pairs that together cover every character of `work`. A window ends at
    a line break when it can; a line longer than a window is cut at a space with OVERLAP
    characters repeated, so a value across the cut is whole in one of them."""
    out: list[tuple[int, str]] = []
    n = len(work)
    pos = 0
    while pos < n:
        end = min(n, pos + WINDOW)
        if end < n:
            nl = work.rfind("\n", pos + WINDOW // 2, end)
            if nl != -1:
                end = nl + 1
            else:
                sp = work.rfind(" ", pos + WINDOW // 2, end)
                if sp != -1:
                    end = sp + 1
        out.append((pos, work[pos:end]))
        if end >= n:
            break
        nl_break = work[end - 1] == "\n"
        pos = end if nl_break else max(end - OVERLAP, pos + 1)
    return out


def _per_line(chunk: str, fn) -> list[Span]:
    out: list[Span] = []
    for m in re.finditer(r"[^\r\n]+", chunk):
        for sp in fn(m.group(0)):
            out.append(Span(sp.kind, sp.start + m.start(), sp.end + m.start(), sp.value))
    return out


# ---------------------------------------------------------------- the layers

def _layer_patterns(chunk: str, ctx) -> list[Span]:
    year = ctx["year"]
    return _per_line(chunk, lambda line: pattern_spans(line, year)) + pattern_spans(chunk, year)


def _layer_labelled(chunk: str, ctx) -> list[Span]:
    return _per_line(chunk, labelled_spans) + labelled_spans(chunk)


def _layer_addresses(chunk: str, ctx) -> list[Span]:
    return _per_line(chunk, address_spans)


def _layer_gazetteer(chunk: str, ctx) -> list[Span]:
    return gazetteer_spans(chunk)


def _layer_terms(chunk: str, ctx) -> list[Span]:
    return term_spans(chunk, ctx["terms"])


# name, function, built-in test text, the kinds the test text must yield
LAYERS = (
    ("patterns", _layer_patterns, "Seen 03/14/2021. MRN: 4829174. Call (415) 555-0123 or a@b.org.", {"date", "phone", "email"}),
    ("labelled", _layer_labelled, "Patient: Zxqv Plorbin. Her husband Hartnoll Vesk came with her.", {"name"}),
    ("addresses", _layer_addresses, "She lives at 1200 Oak Street in Oakland.", {"address", "place"}),
    ("gazetteer", _layer_gazetteer, "We spoke with Maria and Tyrone Garcia about the plan.", {"name"}),
    ("terms", _layer_terms, "The zxqvterm was mentioned.", {"listed_term"}),
)
_CANARY_TERMS = term_pattern(["zxqvterm"])


def selftest(year: int) -> dict[str, dict]:
    """Runs every layer on its own built-in text. A layer that raises or does not find what
    that text holds is failed. Returns the status of each layer."""
    status: dict[str, dict] = {}
    ctx = {"year": year, "terms": _CANARY_TERMS}
    for name, fn, sample, expect in LAYERS:
        try:
            kinds = {sp.kind for sp in fn(sample, ctx)}
        except Exception as err:  # broad on purpose: any failure of a layer stops the run
            raise LayerFailure(f"layer {name} raised {type(err).__name__} on its own test text") from None
        missing = expect - kinds
        if missing:
            raise LayerFailure(f"layer {name} did not find what its own test text holds ({', '.join(sorted(missing))})")
        status[name] = {"status": "ready"}
    return status


# ---------------------------------------------------------------- merging and the same value elsewhere

def merge(spans: list[Span], text: str) -> list[Span]:
    """Overlapping or touching-by-overlap spans become one span of the union; its type is the
    one of the longest span in the group, ties broken by _PRIORITY."""
    out: list[Span] = []
    group: list[Span] = []
    end = -1
    for sp in sorted((s for s in spans if s.end > s.start), key=_leftmost_longest):
        if group and sp.start < end:
            group.append(sp)
            end = max(end, sp.end)
            continue
        if group:
            out.append(_union(group, text))
        group, end = [sp], sp.end
    if group:
        out.append(_union(group, text))
    return out


def _leftmost_longest(span: Span) -> tuple[int, int]:
    return span.start, -span.end


def _longest_then_priority(span: Span) -> tuple[int, int]:
    t = type_of(span.kind)
    return span.end - span.start, -_PRIORITY.index(t) if t in _PRIORITY else 0


def _union(group: list[Span], text: str) -> Span:
    a = min(member.start for member in group)
    b = max(member.end for member in group)
    best = max(group, key=_longest_then_priority)
    return Span(best.kind, a, b, text[a:b])


_COMMON = (N.NOT_PART_OF_A_NAME | N.HEADING_WORDS | frozenset(w.casefold() for w in P.CATEGORY_WORDS)
           | frozenset(str(m).casefold() for m in P.MONTH_NAMES))


def propagation(spans: list[Span], text: str) -> list[Span]:
    """Every other occurrence in `text` of a value a span holds: a value of four or more
    letters or digits wherever it stands as whole words, and each word of a name of three or
    more letters that is not an ordinary word, in the case it was written or in capitals."""
    whole: dict[str, str] = {}
    words: set[str] = set()
    for sp in spans:
        value = " ".join(sp.value.split())
        t = type_of(sp.kind)
        if len(re.sub(r"\W", "", value)) >= 4:
            whole.setdefault(value.casefold(), sp.kind)
            whole.setdefault(value, sp.kind)
        if t in ("PERSON", "TERM", "ORG"):
            for w in re.findall(r"[^\W\d_][\w'\u2019\-]*", value):
                w = w.strip("'\u2019-")
                if len(w) >= 3 and w.casefold() not in _COMMON and not re.fullmatch(r"[A-Z]\.?", w):
                    words.add(w)
    out: list[Span] = []
    if whole:
        keys = sorted({v.casefold() for v in whole}, key=len, reverse=True)
        kind_of = {v.casefold(): k for v, k in whole.items()}
        rx = re.compile(r"(?i)(?<![\w])(?:" + "|".join(
            r"\s+".join(re.escape(p) for p in v.split()) for v in keys) + r")(?![\w])")
        out += [Span(kind_of.get(" ".join(w.group(0).split()).casefold(), "id"), w.start(), w.end(), w.group(0))
                for w in rx.finditer(text)]
    if words:
        alts = sorted({w for w in words} | {w.upper() for w in words} | {w.capitalize() for w in words}, key=len, reverse=True)
        rx = re.compile(r"(?<![\w])(?:" + "|".join(re.escape(w) for w in alts) + r")(?![\w])")
        out += [Span("person", w.start(), w.end(), w.group(0)) for w in rx.finditer(text)]
    return out


# ---------------------------------------------------------------- the whole text

def detect(text: str, reference_year: int, terms: re.Pattern | None = None) -> tuple[list[Span], dict[str, dict], dict]:
    """The spans of `text` (characters of `text` itself, sorted, not overlapping), the status
    of each layer, and a few counts. Raises LayerFailure when a layer cannot be trusted."""
    status = selftest(reference_year)
    work, index = clean(text)
    ctx = {"year": reference_year, "terms": terms}
    wins = windows(work)
    covered = 0
    last_end = 0
    for off, chunk in wins:
        if off > last_end:
            raise LayerFailure("a part of the text was not read")
        last_end = max(last_end, off + len(chunk))
        covered += len(chunk)
    if last_end != len(work):
        raise LayerFailure("a part of the text was not read")
    found: list[Span] = []
    counts = {name: 0 for name, *_ in LAYERS}
    for name, fn, _sample, _expect in LAYERS:
        for off, chunk in wins:
            try:
                got = fn(chunk, ctx)
            except Exception as err:  # broad on purpose: any failure of a layer stops the run
                raise LayerFailure(f"layer {name} raised {type(err).__name__}") from None
            counts[name] += len(got)
            found += [Span(s.kind, s.start + off, s.end + off, s.value) for s in got]
    for name in counts:
        status[name] = {"status": "ran", "spans": counts[name]}
    merged = merge(found, work)
    more = propagation(merged, work)
    status["same_value_elsewhere"] = {"status": "ran", "spans": len(more)}
    merged = merge(merged + more, work)
    out: list[Span] = []
    for sp in merged:
        orig = _original_span(index, sp.start, sp.end)
        if orig:
            out.append(Span(sp.kind, orig[0], orig[1], text[orig[0]:orig[1]]))
    out = merge(out, text)
    return out, status, {"chars": len(text), "windows": len(wins), "invisible": invisible_count(text)}

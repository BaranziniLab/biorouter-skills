#!/usr/bin/env python3
"""Check that an edited manuscript still carries what the original carried.

Usage:
    python3 check_edit_preserves.py ORIGINAL EDITED [--json] [--protect TERM ...]
                                    [--skip-references] [--hedge-extra WORD ...]

ORIGINAL and EDITED are text files (plain text, Markdown, LaTeX). Use "-" for
one of them to read standard input.

The check compares the two texts for items an edit should not change without
the author knowing:

  numbers      numeric tokens, with a trailing unit or percent sign
  comparators  relations such as p < 0.05 and phrases such as "at least 50"
  citations    LaTeX cite keys, Pandoc keys, numeric brackets, author-year
  references   \\ref and \\label keys, "Figure 2", "Table S3", {#fig:x}
  math         inline and display math, kept as written
  negations    not, no, never, without, cannot and similar words
  hedges       may, might, possibly, suggests, likely and similar words
  intensifiers strongly, markedly, clearly, robustly, significantly and similar
  protected    terms the caller named with --protect, counted exactly
  claim        claim-strength cues (see references/claim-strength.md), compared
               sentence by sentence, to flag an upgrade such as "is associated
               with" becoming "causes"

Items are compared as multisets, so moving a sentence is not a finding. Each
finding is reported as added, dropped, changed, upgraded or downgraded.

Exit status:
    0  nothing tracked differs
    1  at least one error-level finding (numbers, comparators, citations,
       references, math, protected terms, claim-strength upgrade)
    2  usage or file error
    3  only warning-level findings (negations, hedges, intensifiers, claim
       downgrades)

The check is a first pass. It cannot see a changed subject, a reversed
comparison written in words, a citation moved to a different sentence, or a
dropped limitation. Read the edit for those every time.

Standard library only.
"""

import argparse
import bisect
import difflib
import functools
import json
import re
import sys
from collections import Counter

ERROR = "error"
WARN = "warning"

CATEGORY_SEVERITY = {
    "numbers": ERROR,
    "comparators": ERROR,
    "citations": ERROR,
    "references": ERROR,
    "math": ERROR,
    "protected": ERROR,
    "negations": WARN,
    "hedges": WARN,
    "intensifiers": WARN,
}

# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def blank(match):
    """Replace a matched span by spaces, keeping newlines so line numbers hold."""
    return "".join(c if c == "\n" else " " for c in match.group(0))


@functools.lru_cache(maxsize=16)
def newline_offsets(text):
    return [m.start() for m in re.finditer("\n", text)]


def line_of(text, pos):
    return bisect.bisect_left(newline_offsets(text), pos) + 1


def collapse(s):
    return re.sub(r"\s+", " ", s).strip()


def normalise_dashes(s):
    return s.replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", "-")


class Item(object):
    """One extracted token: its normalised key, display text and line."""

    __slots__ = ("key", "shown", "line")

    def __init__(self, key, shown, line):
        self.key = key
        self.shown = shown
        self.line = line


def mask_and_collect(text, pattern, make_items, flags=0):
    """Find pattern in text, collect items from each match, blank the matches."""
    if isinstance(pattern, str):
        rx = re.compile(pattern, flags)
    elif flags:
        rx = re.compile(pattern.pattern, pattern.flags | flags)
    else:
        rx = pattern
    items = []
    for m in rx.finditer(text):
        items.extend(make_items(m, text))
    return items, rx.sub(blank, text)


# ---------------------------------------------------------------------------
# Math
# ---------------------------------------------------------------------------

DISPLAY_ENV = (
    r"\\begin\{(equation\*?|align\*?|gather\*?|multline\*?|eqnarray\*?|displaymath|math)\}"
    r".*?\\end\{\1\}"
)
MATH_PATTERNS = [
    DISPLAY_ENV,
    r"\$\$.+?\$\$",
    r"\\\[.+?\\\]",
    r"\\\(.+?\\\)",
    # Pandoc's rule: the opening $ has a non-space to its right, the closing $
    # a non-space to its left and no digit after it, so "$5 and $10" is money.
    r"(?<![\\$])\$(?![\s$])(?:\\.|(?!\n[ \t]*\n)[^$\\])+?(?<![\s\\])\$(?![\d$])",
    # The spaced form "$ x = 3 $", which TeX reads as math as well.
    r"(?<![\\$])\$[ \t]+(?:\\.|(?!\n[ \t]*\n)[^$\\])+?[ \t]\$(?![\d$])",
]


def extract_math(text):
    items = []
    for pat in MATH_PATTERNS:
        def make(m, t):
            body = m.group(0)
            return [Item(re.sub(r"\s+", "", body), collapse(body), line_of(t, m.start()))]
        found, text = mask_and_collect(text, pat, make, re.DOTALL)
        items.extend(found)
    return items, text


# ---------------------------------------------------------------------------
# Citations and reference labels
# ---------------------------------------------------------------------------

LATEX_CITE = re.compile(
    r"\\(?:[Cc]ite[a-zA-Z]*|[a-z]*cite[a-zA-Z]*|nocite|footcite[a-z]*)\*?"
    r"(?:\s*\[[^\]]*\]){0,2}\s*\{([^{}]*)\}"
)
LATEX_REF = re.compile(
    r"\\(ref|eqref|autoref|cref|Cref|vref|pageref|nameref|subref|label)\*?\s*\{([^{}]*)\}"
)
PANDOC_KEY = re.compile(r"(?<![\w.@])-?@(\{[^}\n]+\}|[A-Za-z0-9_][\w:.#$%&+?<>~/-]*)")
PANDOC_ANCHOR = re.compile(r"\{#([A-Za-z][\w:.-]*)[^}\n]*\}")
NUMERIC_BRACKET = re.compile(r"\[\s*(\d+(?:\s*[-\u2013\u2014,;]\s*\d+)*)\s*\]")
PAREN = re.compile(r"\(([^()\n]*?(?:19|20)\d{2}[a-z]?[^()\n]*)\)")
YEAR = re.compile(r"\b(?:19|20)\d{2}[a-z]?\b")
PLAIN_REF = re.compile(
    r"\b(Supplementary\s+(?:Figures?|Tables?|Notes?|Methods?|Videos?)|Extended\s+Data\s+(?:Figs?\.?|Figures?|Tables?)|"
    r"Figures?|Figs?\.|Fig\b|Tables?|Equations?|Eqs?\.|Eq\b|Sections?|Panels?|Appendix|Appendices|Boxes|Box)"
    r"\s*(?:\(\s*([A-Z]{0,2}\d+[A-Za-z]?(?:\.\d+)*)\s*\)|([A-Z]{0,2}\d+[A-Za-z]?(?:\.\d+)*))"
)


def expand_numeric_citation(body):
    """'1, 3-5' becomes ['1', '3', '4', '5']; huge ranges stay unexpanded."""
    out = []
    for part in re.split(r"[,;]", normalise_dashes(body)):
        part = part.strip()
        if not part:
            continue
        m = re.fullmatch(r"(\d+)\s*-\s*(\d+)", part)
        if m:
            lo, hi = int(m.group(1)), int(m.group(2))
            if lo <= hi and hi - lo <= 200:
                out.extend(str(n) for n in range(lo, hi + 1))
                continue
        out.append(re.sub(r"\s+", "", part))
    return out


def extract_citations_and_references(text):
    cites, refs = [], []

    def latex_cite(m, t):
        line = line_of(t, m.start())
        return [Item("cite:" + k.strip(), k.strip(), line) for k in m.group(1).split(",") if k.strip()]

    found, text = mask_and_collect(text, LATEX_CITE, latex_cite)
    cites.extend(found)

    def latex_ref(m, t):
        kind = "label" if m.group(1) == "label" else "ref"
        line = line_of(t, m.start())
        return [Item(kind + ":" + k.strip(), "\\" + m.group(1) + "{" + k.strip() + "}", line)
                for k in m.group(2).split(",") if k.strip()]

    found, text = mask_and_collect(text, LATEX_REF, latex_ref)
    refs.extend(found)

    def anchor(m, t):
        return [Item("anchor:" + m.group(1), "{#" + m.group(1) + "}", line_of(t, m.start()))]

    found, text = mask_and_collect(text, PANDOC_ANCHOR, anchor)
    refs.extend(found)

    def pandoc(m, t):
        raw = m.group(1)
        if raw.startswith("{"):
            key = raw[1:-1]
        else:
            key = raw.rstrip(".:;,")
        shown = "@" + key
        return [Item("cite:" + key, shown, line_of(t, m.start()))]

    found, text = mask_and_collect(text, PANDOC_KEY, pandoc)
    cites.extend(found)

    def numeric(m, t):
        line = line_of(t, m.start())
        return [Item("cite:[" + n + "]", "[" + n + "]", line) for n in expand_numeric_citation(m.group(1))]

    found, text = mask_and_collect(text, NUMERIC_BRACKET, numeric)
    cites.extend(found)

    def author_year(text_in):
        items = []
        out = []
        last = 0
        for m in PAREN.finditer(text_in):
            line = line_of(text_in, m.start())
            found_here = []
            for seg in m.group(1).split(";"):
                seg = collapse(seg)
                if YEAR.search(seg) and re.search(r"[A-Z][A-Za-z\u00C0-\u024F'\u2019-]+", seg):
                    found_here.append(Item("cite:(" + seg + ")", "(" + seg + ")", line))
            if found_here:
                items.extend(found_here)
                out.append(text_in[last:m.start()])
                out.append(blank(m))
                last = m.end()
        out.append(text_in[last:])
        return items, "".join(out)

    found, text = author_year(text)
    cites.extend(found)

    def plain(m, t):
        label = collapse(m.group(1)).lower().rstrip(".")
        label = {"fig": "figure", "figs": "figures", "eq": "equation", "eqs": "equations"}.get(label, label)
        number = (m.group(2) or m.group(3)).lower()
        shown = collapse(m.group(0))
        return [Item("ref:" + label + " " + number, shown, line_of(t, m.start()))]

    found, text = mask_and_collect(text, PLAIN_REF, plain, re.IGNORECASE)
    refs.extend(found)
    return cites, refs, text


# ---------------------------------------------------------------------------
# Numbers, comparators, quantifier phrases
# ---------------------------------------------------------------------------

NUM = (
    r"[-+\u2212]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d+)?"
    r"(?:\s?[x\u00d7]\s?10\^?[-+]?\d+)?"
    r"|[-+\u2212]?\.\d+"
)
UNIT = (
    r"(?:\s?(?:%|\u2030|\u00b0[CF]?|"
    r"(?:[kKmM\u00b5\u03bcnpf]?(?:g|L|l|mol|Hz|Da|bp|V|A|W|J|Pa|M|m|s))(?:/[A-Za-z]+)?|"
    r"kb|Mb|Gb|min|h|d|wk|yr|fold|-fold|days?|weeks?|months?|years?|hours?|minutes?|seconds?)(?![A-Za-z]))?"
)
NUMBER_TOKEN = re.compile(r"(?<![\w.])(" + NUM + r")" + UNIT)
COMPARATOR = re.compile(
    r"(?:(?<![\w])([A-Za-z][\w']*)\s*)?(<=|>=|[<>\u2264\u2265=\u2248\u2260])\s*(" + NUM + r")" + UNIT
)
QUANTIFIER = re.compile(
    r"\b(no more than|no fewer than|no less than|more than|less than|fewer than|greater than|"
    r"at least|at most|up to|over|under|above|below|nearly|almost|approximately|roughly|about|around)\s+"
    r"(" + NUM + r")" + UNIT,
    re.IGNORECASE,
)


def clean_number(s):
    s = normalise_dashes(s).replace(" ", "")
    s = re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)
    return s.lower()


def extract_numeric(text):
    comps, nums = [], []

    def quant(m, t):
        key = "q:" + m.group(1).lower() + " " + clean_number(m.group(0)[len(m.group(1)):])
        return [Item(key, collapse(m.group(0)), line_of(t, m.start()))]

    found, text = mask_and_collect(text, QUANTIFIER, quant)
    comps.extend(found)

    def comp(m, t):
        name = m.group(1) or ""
        rel = {"<=": "\u2264", ">=": "\u2265"}.get(m.group(2), m.group(2))
        body = clean_number(m.group(0)[m.start(3) - m.start(0):])
        key = "c:" + name.lower() + rel + body
        return [Item(key, collapse(m.group(0)), line_of(t, m.start()))]

    found, text = mask_and_collect(text, COMPARATOR, comp)
    comps.extend(found)

    def num(m, t):
        return [Item("n:" + clean_number(m.group(0)), collapse(m.group(0)), line_of(t, m.start()))]

    found, text = mask_and_collect(text, NUMBER_TOKEN, num)
    nums.extend(found)
    return nums, comps, text


# ---------------------------------------------------------------------------
# Negations and hedges
# ---------------------------------------------------------------------------

NEGATION_PATTERNS = [
    # Each label is a family, so "isn't" turning into "is not" is no change.
    ("not", r"\bnot\b"),
    ("not", r"\b\w+n[\u2019']t\b"),
    ("not", r"\bcannot\b"),
    ("no", r"\bno\b(?!\s+(?:more|fewer|less)\s+than)"),
    ("no", r"\bnone\b|\bnothing\b|\bnobody\b"),
    ("never", r"\bnever\b"),
    ("neither/nor", r"\bneither\b|\bnor\b"),
    ("without", r"\bwithout\b"),
    ("failure or lack", r"\bfail(?:s|ed|ing)?\s+to\b|\bunable\b|\babsence\s+of\b|\black(?:s|ed|ing)?\b(?:\s+of\b)?"),
    ("non-significant", r"\bnon-?significant\b|\binsignificant\b"),
    ("unchanged", r"\bunchanged\b"),
]

HEDGE_PATTERNS = [
    ("may", r"\bmay\b(?!\s+\d)"),
    ("might", r"\bmight\b"),
    ("could", r"\bcould\b"),
    ("possibly", r"\bpossibl[ey]\b"),
    ("potentially", r"\bpotentially\b"),
    ("perhaps", r"\bperhaps\b"),
    ("probably", r"\bprobabl[ey]\b"),
    ("likely", r"\b(?:un)?likel(?:y|ihood)\b"),
    ("suggest", r"\bsuggest(?:s|ed|ing)?\b"),
    ("appear", r"\bappear(?:s|ed|ing)?\b"),
    ("seem", r"\bseem(?:s|ed|ing)?\b"),
    ("tend", r"\btend(?:s|ed|ing)?\s+to\b"),
    ("putative", r"\bputative(?:ly)?\b"),
    ("presumably", r"\bpresumabl[ey]\b"),
    ("apparent", r"\bapparent(?:ly)?\b"),
    ("largely", r"\blargely\b"),
    ("partly", r"\bpartly\b|\bin\s+part\b"),
    ("somewhat", r"\bsomewhat\b"),
    ("preliminary", r"\bpreliminar(?:y|ily)\b"),
    ("tentative", r"\btentativ(?:e|ely)\b"),
    ("to some extent", r"\bto\s+some\s+extent\b"),
    ("consistent with", r"\bconsistent\s+with\b"),
    ("hypothesize", r"\bhypothesi[sz]e[sd]?\b"),
]


def extract_words(text, patterns, extra=()):
    items = []
    pats = list(patterns) + [(w.lower(), r"\b" + re.escape(w) + r"\b") for w in extra]
    for label, pat in pats:
        for m in re.finditer(pat, text, re.IGNORECASE):
            items.append(Item("w:" + label, collapse(m.group(0)).lower(), line_of(text, m.start())))
    return items


INTENSIFIER_PATTERNS = [
    ("strongly", r"\bstrong(?:ly)?\b"),
    ("markedly", r"\bmarked(?:ly)?\b"),
    ("dramatically", r"\bdramatic(?:ally)?\b"),
    ("clearly", r"\bclear(?:ly)?\b"),
    ("definitively", r"\bdefinitive(?:ly)?\b|\bconclusive(?:ly)?\b|\bunequivocal(?:ly)?\b"),
    ("robustly", r"\brobust(?:ly)?\b"),
    ("substantially", r"\bsubstantial(?:ly)?\b"),
    ("significantly", r"\bsignificant(?:ly)?\b"),
    ("remarkably", r"\bremarkabl[ey]\b"),
    ("convincingly", r"\bconvincing(?:ly)?\b"),
    ("undoubtedly", r"\bundoubted(?:ly)?\b|\bcertainly\b"),
    ("always", r"\balways\b|\buniversally\b"),
]

# ---------------------------------------------------------------------------
# Claim strength
# ---------------------------------------------------------------------------

LADDER = [
    (1, "tentative", r"\bconsistent\s+with\b|\bcompatible\s+with\b|\bsuggest(?:s|ed|ing|ive)?\b|\bhints?\s+at\b|\braises?\s+the\s+possibility\b"),
    (2, "association", r"\bassociat\w+\b|\bcorrelat\w+\b|\brelat(?:es?|ed|ing)\s+to\b|\blinked\s+to\b|\bco-?occur\w*\b|\brelationship\s+between\b"),
    (3, "prediction", r"\bpredict\w*\b|\bprognos\w+\b|\bindicat(?:es|ed|ing)\s+that\b"),
    (4, "contribution", r"\bcontribut\w+\s+to\b|\bplays?\s+(?:a|an)\s+(?:\w+\s+)?role\b|\bplayed\s+(?:a|an)\s+(?:\w+\s+)?role\b|\binvolved\s+in\b|\bimplicated\s+in\b|\binfluenc\w+\b"),
    (5, "effect", r"\baffect(?:s|ed|ing)?\b|\blead(?:s|ing)?\s+to\b|\bled\s+to\b|\bresult(?:s|ed|ing)?\s+in\b|\bdrives?\b|\bdrove\b|\binduc(?:es?|ed|ing)\b|\bpromot(?:es?|ed|ing)\b|\bmediat(?:es?|ed|ing)\b|\bregulat(?:es?|ed|ing)\b|\bhas\s+an?\s+(?:\w+\s+)?effect\b|\b(?:raise|improve|worsen|boost|impair|prevent|suppress|enhance|alleviate)(?:s|d)?\b|\blowers\b|\blowered\b|\b(?:may|might|could|can|will|would|to)\s+lower\b|\b(?:increases|decreases|reduces)\b|\bprotects?\s+against\b"),
    (6, "causation", r"\bcaus(?:es?|ed|ing|al|ally)\b|\bdemonstrat(?:es?|ed|ing)\s+that\b|\bprov(?:es?|ed|ing)\b|\bestablish(?:es|ed|ing)\s+that\b|\bshow(?:s|ed|n|ing)?\s+that\b|\bconfirm(?:s|ed|ing)?\s+that\b|\bresponsible\s+for\b|\bdetermin(?:es|ed|ing)\b"),
]
LADDER_RE = [(r, name, re.compile(p, re.IGNORECASE)) for r, name, p in LADDER]
HEDGE_RE = re.compile("|".join("(?:" + p + ")" for label, p in HEDGE_PATTERNS if label != "consistent with"), re.IGNORECASE)

ABBREVIATIONS = re.compile(
    r"\b(et al|e\.g|i\.e|vs|cf|approx|Fig|Figs|Eq|Eqs|No|Dr|Prof|Ref|Refs|etc)\.", re.IGNORECASE
)


SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+(?=[A-Z\[\\(\"'\u201c])|\n\s*\n")


def split_sentences(masked, raw):
    """Sentences as (masked, raw) pairs. The mask keeps every offset, so a
    sentence found in the masked text is sliced from the raw text to show."""
    protected = ABBREVIATIONS.sub(lambda m: m.group(0)[:-1] + "\x00", masked)
    protected = re.sub(r"(?<=\d)\.(?=\d)", "\x00", protected)
    out = []
    start = 0
    for m in list(SENTENCE_BREAK.finditer(protected)) + [None]:
        end = m.start() if m else len(protected)
        piece = protected[start:end]
        if piece.strip():
            out.append((piece.replace("\x00", ".").strip(), raw[start:end].strip()))
        start = m.end() if m else end
    return out


def sentence_strength(sentence):
    """(rung, rung name, matched cue, hedged) for one sentence; rung 0 means no cue."""
    best = (0, "", "")
    for rung, name, rx in LADDER_RE:
        m = rx.search(sentence)
        if m and rung >= best[0]:
            best = (rung, name, collapse(m.group(0)).lower())
    hedged = bool(HEDGE_RE.search(sentence)) or best[0] == 1
    return best[0], best[1], best[2], hedged


def content_words(sentence):
    return set(w for w in re.findall(r"[a-z][a-z0-9-]{2,}", sentence.lower()))


def all_tokens(sentence):
    """Every word, single letter and digit run of a raw sentence. A sentence
    made of variables and numbers has no content words, so this is the
    fallback for pairing it with its original."""
    return set(re.findall(r"[a-z0-9]+", sentence.lower()))


class SentenceIndex(object):
    """Finds the original sentence an edited sentence most resembles.

    An exact repeat is found by lookup. Otherwise only sentences that share
    a word not found in most of the text are scored, so a long manuscript
    does not cost a comparison of every sentence with every other."""

    COMMON = 200

    def __init__(self, sentences, words_of=content_words):
        self.words_of = words_of
        self.words = [words_of(x) for x in sentences]
        self.exact = {}
        self.postings = {}
        for i, x in enumerate(sentences):
            self.exact.setdefault(collapse(x).lower(), i)
            for w in self.words[i]:
                self.postings.setdefault(w, []).append(i)

    def best(self, sentence):
        hit = self.exact.get(collapse(sentence).lower())
        if hit is not None:
            return hit, 1.0
        words = self.words_of(sentence)
        if not words:
            return None, 0.0
        votes = Counter()
        for w in words:
            plist = self.postings.get(w)
            if plist and len(plist) <= self.COMMON:
                votes.update(plist)
        best, score = None, 0.0
        for idx, _ in votes.most_common(25):
            cw = self.words[idx]
            j = len(words & cw) / float(len(words | cw))
            if j > score:
                best, score = idx, j
        return best, score


def short(sentence, width=160):
    s = collapse(sentence)
    return s if len(s) <= width else s[: width - 3] + "..."


def around(raw, cue, width=70):
    """A window of the raw sentence centred on the claim cue, or its start."""
    flat = collapse(raw)
    i = flat.lower().find(cue.lower()) if cue else -1
    if i < 0 or len(flat) <= 2 * width + 10:
        return short(flat)
    lo, hi = max(0, i - width), min(len(flat), i + len(cue) + width)
    return ("..." if lo else "") + flat[lo:hi] + ("..." if hi < len(flat) else "")


def strength_findings(orig_masked, orig_raw, edit_masked, edit_raw):
    orig_s = split_sentences(orig_masked, orig_raw)
    edit_s = split_sentences(edit_masked, edit_raw)
    index = SentenceIndex([m for m, _ in orig_s])
    token_index = SentenceIndex([r for _, r in orig_s], all_tokens)
    findings = []
    threshold = 0.3
    for e_sent, e_raw in edit_s:
        e_rung, e_name, e_cue, e_hedged = sentence_strength(e_sent)
        idx, score = index.best(e_sent)
        if idx is None or score < threshold:
            # Short sentences of variables, numbers and citation keys share
            # no content word with their original; pair them by raw tokens.
            t_idx, t_score = token_index.best(e_raw)
            if t_idx is not None and t_score >= 0.5 and len(all_tokens(e_raw) & token_index.words[t_idx]) >= 3:
                idx, score = t_idx, threshold
        if idx is None or score < threshold:
            if e_rung >= 3:
                findings.append(
                    make_finding(
                        "claim", WARN, "added", None, around(e_raw, e_cue),
                        note="new sentence with a %s cue (%s) and no matching original sentence; check that the claim is the author's"
                        % (e_name, e_cue),
                    )
                )
            continue
        o_sent, o_raw = orig_s[idx]
        o_rung, o_name, o_cue, o_hedged = sentence_strength(o_sent)
        o_level = (o_rung, 0 if o_hedged else 1)
        e_level = (e_rung, 0 if e_hedged else 1)
        if e_level > o_level:
            if e_rung > o_rung:
                why = "cue moved up the ladder from %s (%s) to %s (%s)" % (
                    o_name or "none", o_cue or "no cue", e_name, e_cue)
            else:
                why = "same rung (%s) but a hedge was dropped" % e_name
            findings.append(make_finding("claim", ERROR, "upgraded", around(o_raw, o_cue), around(e_raw, e_cue), note=why))
        elif e_level < o_level:
            if e_rung < o_rung:
                why = "cue moved down the ladder from %s (%s) to %s (%s)" % (
                    o_name, o_cue, e_name or "none", e_cue or "no cue")
            else:
                why = "same rung (%s) but a hedge was added" % e_name
            findings.append(make_finding("claim", WARN, "downgraded", around(o_raw, o_cue), around(e_raw, e_cue), note=why))
    return findings


# ---------------------------------------------------------------------------
# Comparing item lists
# ---------------------------------------------------------------------------


def make_finding(category, severity, kind, original, edited, original_line=None, edited_line=None, note=None):
    f = {
        "category": category,
        "severity": severity,
        "kind": kind,
        "original": original,
        "edited": edited,
        "original_line": original_line,
        "edited_line": edited_line,
    }
    if note:
        f["note"] = note
    return f


def surplus(items_a, items_b):
    """Items of A beyond the count B holds, last occurrences first dropped from the match."""
    need = Counter(i.key for i in items_b)
    extra = []
    for item in items_a:
        if need[item.key] > 0:
            need[item.key] -= 1
        else:
            extra.append(item)
    return extra


def compare_items(category, severity, orig_items, edit_items):
    dropped = surplus(orig_items, edit_items)
    added = surplus(edit_items, orig_items)
    findings = []
    # Pair a dropped item with the most similar added one: that is a change.
    paired_added = set()
    for d in dropped:
        best, score = None, 0.0
        for idx, a in enumerate(added):
            if idx in paired_added:
                continue
            r = difflib.SequenceMatcher(None, d.key.split(":", 1)[-1], a.key.split(":", 1)[-1]).ratio()
            if r > score:
                best, score = idx, r
        if best is not None and score >= 0.5:
            paired_added.add(best)
            findings.append(make_finding(category, severity, "changed", d.shown, added[best].shown, d.line, added[best].line))
        else:
            findings.append(make_finding(category, severity, "dropped", d.shown, None, d.line, None))
    for idx, a in enumerate(added):
        if idx not in paired_added:
            findings.append(make_finding(category, severity, "added", None, a.shown, None, a.line))
    return findings


def protected_items(text, terms):
    items = []
    for term in terms:
        pat = re.escape(term)
        if term[:1].isalnum():
            pat = r"(?<!\w)" + pat
        if term[-1:].isalnum():
            pat = pat + r"(?!\w)"
        for m in re.finditer(pat, text):
            items.append(Item("p:" + term, term, line_of(text, m.start())))
    return items


REFERENCE_HEADING = re.compile(
    r"^[ \t]*(?:#{1,6}[ \t]*|\\(?:section|chapter)\*?\{)?(?:References|Bibliography|Works Cited|Literature Cited)\}?[ \t]*$|\\bibliography\{|\\begin\{thebibliography\}",
    re.IGNORECASE | re.MULTILINE,
)


def cut_references(text):
    m = REFERENCE_HEADING.search(text)
    return text[: m.start()] if m else text


def analyse(text, protect=(), hedge_extra=()):
    """Extract every tracked item from one text."""
    math_items, rest = extract_math(text)
    cites, refs, rest = extract_citations_and_references(rest)
    nums, comps, rest = extract_numeric(rest)
    return {
        "math": math_items,
        "citations": cites,
        "references": refs,
        "numbers": nums,
        "comparators": comps,
        "negations": extract_words(rest, NEGATION_PATTERNS),
        "hedges": extract_words(rest, HEDGE_PATTERNS, hedge_extra),
        "intensifiers": extract_words(rest, INTENSIFIER_PATTERNS),
        "protected": protected_items(text, protect),
        "_rest": rest,
        "_raw": text,
    }


ORDER = ["numbers", "comparators", "citations", "references", "math", "protected", "negations", "hedges", "intensifiers"]


def check(original, edited, protect=(), hedge_extra=(), skip_references=False):
    original = original.replace("\r\n", "\n")
    edited = edited.replace("\r\n", "\n")
    if skip_references:
        original, edited = cut_references(original), cut_references(edited)
    a = analyse(original, protect, hedge_extra)
    b = analyse(edited, protect, hedge_extra)
    findings = []
    for cat in ORDER:
        findings.extend(compare_items(cat, CATEGORY_SEVERITY[cat], a[cat], b[cat]))
    findings.extend(strength_findings(a["_rest"], a["_raw"], b["_rest"], b["_raw"]))
    errors = sum(1 for f in findings if f["severity"] == ERROR)
    warnings = sum(1 for f in findings if f["severity"] == WARN)
    status = 1 if errors else (3 if warnings else 0)
    return {"status": status, "errors": errors, "warnings": warnings, "findings": findings}


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------


def render(result):
    if not result["findings"]:
        return "No tracked item differs between the original and the edited text.\n"
    lines = []
    lines.append("%d error-level and %d warning-level findings." % (result["errors"], result["warnings"]))
    for cat in ORDER + ["claim"]:
        group = [f for f in result["findings"] if f["category"] == cat]
        if not group:
            continue
        lines.append("")
        lines.append("== %s (%d) ==" % (cat, len(group)))
        for f in group:
            where = []
            if f["original_line"]:
                where.append("original line %d" % f["original_line"])
            if f["edited_line"]:
                where.append("edited line %d" % f["edited_line"])
            loc = " (" + ", ".join(where) + ")" if where else ""
            if f["kind"] == "dropped":
                body = "dropped: %s" % f["original"]
            elif f["kind"] == "added":
                body = "added: %s" % f["edited"]
            else:
                body = "%s: %s -> %s" % (f["kind"], f["original"], f["edited"])
            lines.append("[%s] %s%s" % (f["severity"], body, loc))
            if f.get("note"):
                lines.append("    " + f["note"])
    lines.append("")
    return "\n".join(lines)


def read_input(path):
    if path == "-":
        return sys.stdin.read()
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def main(argv=None):
    p = argparse.ArgumentParser(description="Check that an edit preserves numbers, citations, references, math, negations, hedges and claim strength.")
    p.add_argument("original")
    p.add_argument("edited")
    p.add_argument("--json", action="store_true", help="print the result as JSON")
    p.add_argument("--protect", action="append", default=[], metavar="TERM", help="a term whose exact count must not change (repeatable)")
    p.add_argument("--hedge-extra", action="append", default=[], metavar="WORD", help="an extra hedge word to track (repeatable)")
    p.add_argument("--skip-references", action="store_true", help="ignore everything from a References or Bibliography heading on")
    args = p.parse_args(argv)
    if args.original == "-" and args.edited == "-":
        sys.stderr.write("only one of ORIGINAL and EDITED can be standard input\n")
        return 2
    try:
        original = read_input(args.original)
        edited = read_input(args.edited)
    except (OSError, UnicodeDecodeError) as exc:
        sys.stderr.write("cannot read input: %s\n" % exc)
        return 2
    result = check(original, edited, args.protect, args.hedge_extra, args.skip_references)
    if args.json:
        sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    else:
        sys.stdout.write(render(result))
    return result["status"]


if __name__ == "__main__":
    sys.exit(main())

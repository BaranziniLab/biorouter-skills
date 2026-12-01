# Written for Biorouter by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0.
"""Cheap semantic checks for a figure, using only the Python standard library.

These cover mistakes a size or DPI check cannot see. Each subcommand reads
files you name, prints one JSON document on stdout and never runs a figure's
code or touches the network.

    python3 -I semantic_checks.py spelling --svg fig.svg [--allow-file lab-terms.txt]
    python3 -I semantic_checks.py spelling --text-file ocr.txt --allow TP53
    python3 -I semantic_checks.py colour-state --colour '#D55E00' --colour '#009E73'
    python3 -I semantic_checks.py caption-groups --caption-file caption.txt --group Control --group Treated
    python3 -I semantic_checks.py limits --limits 0 10 --values-file values.csv --column dose

Exit codes: 0 nothing to report, 1 findings to review, 2 bad input,
3 the check could not run or could not read every value (for example, no
word list for spelling, or text cells in a values column).
A finding is a prompt to look, not a verdict: acronyms, gene symbols and
product names are legitimate words the list does not know.
"""

from __future__ import annotations

import argparse
import colorsys
import csv
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

WORD_LISTS = (
    "/usr/share/dict/words",
    "/usr/share/dict/american-english",
    "/usr/share/dict/british-english",
)
MAX_BYTES = 8 * 1024 * 1024


def _read_text(path: Path) -> str:
    if path.stat().st_size > MAX_BYTES:
        raise ValueError(f"{path} is larger than {MAX_BYTES} bytes")
    return path.read_text(encoding="utf-8", errors="replace")


def _emit(check: str, findings: list[dict[str, Any]], **extra: Any) -> int:
    report = {
        "check": check,
        "status": "review" if findings else "clean",
        "findings": findings,
        **extra,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if findings else 0


def _not_run(check: str, reason: str) -> int:
    print(json.dumps({"check": check, "status": "not_run", "reason": reason}, indent=2))
    return 3


# --- spelling -----------------------------------------------------------------


def _svg_text(source: str) -> list[str]:
    """Return the text of every <text> element, without parsing XML.

    The scan is linear: it uses str.find from the end of the previous element,
    so an unclosed <text> tag costs one search and ends the scan. There is no
    XML entity expansion, so a hostile file cannot make this check consume
    memory through entities either.
    """
    lowered = source.lower()
    pieces = []
    pos = 0
    while True:
        start = lowered.find("<text", pos)
        if start < 0:
            break
        after = start + 5
        if after < len(lowered) and (lowered[after].isalnum() or lowered[after] in "_-:"):
            pos = after  # <textPath> and similar are not <text>
            continue
        open_end = lowered.find(">", after)
        if open_end < 0:
            break
        close = lowered.find("</text", open_end + 1)
        if close < 0:
            break
        inner = re.sub(r"<[^>]+>", " ", source[open_end + 1 : close])
        inner = (
            inner.replace("&amp;", "&")
            .replace("&lt;", "<")
            .replace("&gt;", ">")
            .replace("&quot;", '"')
            .replace("&apos;", "'")
        )
        pieces.append(inner)
        pos = close + 6
    return pieces


def _load_words(explicit: str | None) -> set[str] | None:
    candidates = [explicit] if explicit else list(WORD_LISTS)
    for candidate in candidates:
        path = Path(candidate)
        if path.is_file():
            return {w.strip().lower() for w in _read_text(path).splitlines() if w.strip()}
    return None


def _plausible_word(token: str) -> bool:
    """Skip acronyms, identifiers and mixed-case names that a word list cannot judge."""
    if len(token) < 4:
        return False
    if token.isupper():
        return False
    if any(c.isupper() for c in token[1:]):
        return False
    return True


def cmd_spelling(args: argparse.Namespace) -> int:
    if bool(args.svg) == bool(args.text_file):
        print("error: give exactly one of --svg or --text-file", file=sys.stderr)
        return 2
    path = args.svg or args.text_file
    try:
        raw = _read_text(path)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    pieces = _svg_text(raw) if args.svg else [raw]
    words = _load_words(args.words)
    if words is None:
        return _not_run(
            "spelling",
            "no word list found; pass --words with a list of one word per line "
            "(spelling was not checked, so do not report it as passed)",
        )
    allowed = {a.lower() for a in args.allow}
    if args.allow_file:
        try:
            allowed |= {w.strip().lower() for w in _read_text(args.allow_file).splitlines() if w.strip()}
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    seen: dict[str, int] = {}
    for piece in pieces:
        for token in re.findall(r"[A-Za-z][A-Za-z'\-]*", piece):
            token = token.strip("'-")
            if not _plausible_word(token):
                continue
            low = token.lower()
            if low in words or low in allowed:
                continue
            if low.endswith("s") and low[:-1] in words:
                continue
            if "-" in low and all(p in words or p in allowed for p in low.split("-") if p):
                continue
            seen[token] = seen.get(token, 0) + 1
    findings = [
        {
            "check": "possible_misspelling",
            "severity": "warn",
            "word": word,
            "count": count,
            "action": "Compare with the intended label. Add real terms to --allow or --allow-file.",
        }
        for word, count in sorted(seen.items())
    ]
    return _emit("spelling", findings, text_pieces=len(pieces), words_known=len(words))


# --- red and green as the only state code ---------------------------------------


def _hex_to_rgb(value: str) -> tuple[float, float, float]:
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", value.strip())
    if not m:
        raise ValueError(f"not a six digit hex colour: {value!r}")
    h = m.group(1)
    return tuple(int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def _lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _unlin(c: float) -> float:
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


# Machado, Oliveira and Fernandes (2009), severity 1.0 matrices, linear RGB.
_DEUTAN = (
    (0.367322, 0.860646, -0.227968),
    (0.280085, 0.672501, 0.047413),
    (-0.011820, 0.042940, 0.968881),
)
_PROTAN = (
    (0.152286, 1.052583, -0.204868),
    (0.114503, 0.786281, 0.099216),
    (-0.003882, -0.048116, 1.051998),
)


def _simulate(rgb: tuple[float, float, float], matrix) -> tuple[float, float, float]:
    lin = [_lin(c) for c in rgb]
    out = [sum(matrix[r][c] * lin[c] for c in range(3)) for r in range(3)]
    return tuple(_unlin(v) for v in out)  # type: ignore[return-value]


def _lab(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    r, g, b = (_lin(c) for c in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t: float) -> float:
        return t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116

    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def _delta_e(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    la, lb = _lab(a), _lab(b)
    return math.dist(la, lb)


def _hue_family(rgb: tuple[float, float, float]) -> str:
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    if s < 0.25 or v < 0.2:
        return "neutral"
    deg = h * 360
    if deg < 20 or deg >= 335:
        return "red"
    if 75 <= deg < 170:
        return "green"
    return "other"


def cmd_colour_state(args: argparse.Namespace) -> int:
    try:
        colours = [(c, _hex_to_rgb(c)) for c in args.colour]
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if len(colours) < 2:
        print("error: give at least two --colour values", file=sys.stderr)
        return 2
    families = {hexv: _hue_family(rgb) for hexv, rgb in colours}
    reds = [h for h, f in families.items() if f == "red"]
    greens = [h for h, f in families.items() if f == "green"]
    findings: list[dict[str, Any]] = []
    pairs = []
    for r in reds:
        for g in greens:
            rr, gg = dict(colours)[r], dict(colours)[g]
            pairs.append(
                {
                    "red": r,
                    "green": g,
                    "delta_e_normal_vision": round(_delta_e(rr, gg), 1),
                    "delta_e_deuteranopia": round(_delta_e(_simulate(rr, _DEUTAN), _simulate(gg, _DEUTAN)), 1),
                    "delta_e_protanopia": round(_delta_e(_simulate(rr, _PROTAN), _simulate(gg, _PROTAN)), 1),
                }
            )
    if pairs and not args.redundant_encoding:
        findings.append(
            {
                "check": "red_green_only",
                "severity": "warn",
                "message": (
                    "The state colours include a red and a green and no second channel was declared. "
                    "Red against green is the pair most colour vision deficiencies merge."
                ),
                "action": (
                    "Add a marker shape, line style, label or position difference, then re-run with "
                    "--redundant-encoding, or choose colours that stay apart in the simulated columns."
                ),
                "pairs": pairs,
            }
        )
    return _emit("colour-state", findings, families=families, pairs=pairs, redundant_encoding=args.redundant_encoding)


# --- caption against plotted groups -------------------------------------------


def cmd_caption_groups(args: argparse.Namespace) -> int:
    try:
        caption = _read_text(args.caption_file)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not args.group:
        print("error: give each plotted group with --group", file=sys.stderr)
        return 2
    findings = []
    for group in args.group:
        pattern = r"(?<![A-Za-z0-9])" + re.escape(group.strip()) + r"(?![A-Za-z0-9])"
        if not re.search(pattern, caption, re.I):
            findings.append(
                {
                    "check": "group_not_in_caption",
                    "severity": "warn",
                    "group": group,
                    "action": (
                        "The caption never names this plotted group. Either name it or say why it is "
                        "left out, and make sure no claim in the caption covers it by implication."
                    ),
                }
            )
    return _emit("caption-groups", findings, groups_checked=len(args.group))


# --- data outside the axis limits ---------------------------------------------


def _read_values(path: Path, column: str | None) -> tuple[list[float], int, int]:
    """Return the readable numbers, the count of cells that are not numbers and the blank count.

    A cell that is text, NaN or otherwise unparseable is counted, never dropped silently.
    An infinite value is kept, because it lies outside any finite limits.
    """
    text = _read_text(path)
    if column:
        reader = csv.DictReader(text.splitlines())
        if reader.fieldnames is None or column not in reader.fieldnames:
            raise ValueError(f"column {column!r} not found in {path}")
        cells = [row[column] for row in reader]
    else:
        cells = [row[0] if row else "" for row in csv.reader(text.splitlines())]
    values: list[float] = []
    unreadable = 0
    blank = 0
    for cell in cells:
        cell = (cell or "").strip()
        if not cell:
            blank += 1
            continue
        try:
            number = float(cell)
        except ValueError:
            unreadable += 1
            continue
        if math.isnan(number):
            unreadable += 1
        else:
            values.append(number)
    return values, unreadable, blank


def _json_number(value: float) -> float | str:
    return value if math.isfinite(value) else str(value)


def cmd_limits(args: argparse.Namespace) -> int:
    lo, hi = args.limits
    if not lo < hi:
        print("error: --limits needs LOW below HIGH", file=sys.stderr)
        return 2
    try:
        values, unreadable, blank = _read_values(args.values_file, args.column)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not values:
        print("error: no numeric values found", file=sys.stderr)
        return 2
    span = hi - lo
    edge = span * args.edge_fraction
    outside = [v for v in values if v < lo or v > hi]
    on_edge = [v for v in values if lo <= v <= hi and (v - lo <= edge or hi - v <= edge)]
    findings = []
    if unreadable:
        findings.append(
            {
                "check": "non_numeric_values_skipped",
                "severity": "fail",
                "count": unreadable,
                "action": (
                    "These cells are text or NaN and were not checked against the limits, so the "
                    "result below covers only the numeric cells. Fix or remove them and re-run."
                ),
            }
        )
    if outside:
        findings.append(
            {
                "check": "data_outside_limits",
                "severity": "fail",
                "count": len(outside),
                "min": _json_number(min(outside)),
                "max": _json_number(max(outside)),
                "action": "Those marks are cut off or missing. Widen the limits, or mark the clipped points and say so in the caption.",
            }
        )
    if on_edge:
        findings.append(
            {
                "check": "data_on_axis_edge",
                "severity": "warn",
                "count": len(on_edge),
                "action": "These marks sit on or against the axis line and can be hidden by the spine or cut by the frame. Add padding.",
            }
        )
    code = _emit("limits", findings, values_checked=len(values), non_numeric_skipped=unreadable, blank_cells=blank, limits=[lo, hi])
    # A check that could not read every cell is incomplete, not clean, whatever else it found.
    return 3 if unreadable and code == 1 and not outside else code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("spelling", help="possible misspellings in SVG text or OCR output")
    sp.add_argument("--svg", type=Path)
    sp.add_argument("--text-file", type=Path, help="plain text, for example tesseract output")
    sp.add_argument("--words", help="word list, one word per line (default: the system list)")
    sp.add_argument("--allow", action="append", default=[], help="a word to accept (repeatable)")
    sp.add_argument("--allow-file", type=Path, help="accepted words, one per line")
    sp.set_defaults(func=cmd_spelling)

    cs = sub.add_parser("colour-state", help="red and green as the only state code")
    cs.add_argument("--colour", action="append", default=[], help="hex colour of one state (repeatable)")
    cs.add_argument("--redundant-encoding", action="store_true", help="states also differ by shape, line style or label")
    cs.set_defaults(func=cmd_colour_state)

    cg = sub.add_parser("caption-groups", help="plotted groups the caption never names")
    cg.add_argument("--caption-file", type=Path, required=True)
    cg.add_argument("--group", action="append", default=[])
    cg.set_defaults(func=cmd_caption_groups)

    lm = sub.add_parser("limits", help="values outside, or hard against, the axis limits")
    lm.add_argument("--limits", type=float, nargs=2, metavar=("LOW", "HIGH"), required=True)
    lm.add_argument("--values-file", type=Path, required=True)
    lm.add_argument("--column", help="CSV column name; without it the first column is read")
    lm.add_argument("--edge-fraction", type=float, default=0.005, help="share of the span counted as on the edge")
    lm.set_defaults(func=cmd_limits)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

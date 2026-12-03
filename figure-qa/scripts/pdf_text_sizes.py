# Adapted for Biorouter from Yuan1z0825/nature-skills, skills/nature-figure/scripts/audit_pdf_text.py
# (Apache-2.0, commit 96a89bc7ef78e3bece9a50bb9ad08ddea4dc0e1e). The content-stream scanner
# (the token pattern, matrix helpers and scan_text_runs) is kept; the stream reader now caps
# file size, stream count and decompressed size, the journal minimum comes from
# references/journal-specs.json, and the output and exit codes follow figure-qa. See LICENSE-UPSTREAM.
"""Report the smallest effective text size in an exported PDF figure.

The effective size is the ``Tf`` font size scaled by the text matrix (``Tm``) and
the ``cm`` transforms in force when the text is shown. That catches what a source
check cannot: a matplotlib mathtext superscript set at about 0.7 of its parent, or
a figure drawn at one size and scaled on placement. Standard library only; reads
the file, never runs it, makes no network call.

    python3 -I pdf_text_sizes.py figure.pdf --journal nature
    python3 -I pdf_text_sizes.py figure.pdf --min-pt 6 --json

Exit codes: 0 every text run meets the minimum, 1 a run is below it,
2 bad input (not a PDF, unreadable, too large), 3 the file could not be audited
(no supported text operators, or every stream was skipped). A 3 is not a pass.

Limits: only plain and FlateDecode content streams are read. Text drawn inside a
Form XObject is measured without the matrix that placed the form, so a PDF that
uses forms is reported with a warning. Text turned into outlines has no size to
read. Confirm a near-limit result on the rendered figure at its final size.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zlib
from dataclasses import asdict, dataclass
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

MAX_PDF_BYTES = 64 * 1024 * 1024
MAX_STREAMS = 20000
MAX_STREAM_BYTES = 32 * 1024 * 1024
MAX_TOTAL_DECODED_BYTES = 128 * 1024 * 1024
SPECS_FILE = Path(__file__).resolve().parent.parent / "references" / "journal-specs.json"

STREAM_START = re.compile(rb"stream\r?\n")
TOKEN = re.compile(
    rb"%[^\r\n]*"  # comment
    rb"|\((?:\\.|[^\\()])*\)"  # literal string (no nested parentheses)
    rb"|<<|>>|<[0-9A-Fa-f\s]*>"  # dict delimiters / hex string
    rb"|[\[\]]"
    rb"|/[^\s/<>\[\]()%]*"  # name
    rb"|[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?"  # number
    rb"|[^\s/<>\[\]()%]+",  # operator
    re.S,
)
NUMBER = re.compile(rb"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?$")
SHOW_OPERATORS = {b"Tj", b"TJ", b"'", b'"'}
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def multiply(first: tuple[float, ...], second: tuple[float, ...]) -> tuple[float, ...]:
    """Return ``first x second`` for PDF row-vector matrices ``[a b c d e f]``."""
    a1, b1, c1, d1, e1, f1 = first
    a2, b2, c2, d2, e2, f2 = second
    return (
        a1 * a2 + b1 * c2,
        a1 * b2 + b1 * d2,
        c1 * a2 + d1 * c2,
        c1 * b2 + d1 * d2,
        e1 * a2 + f1 * c2 + e2,
        e1 * b2 + f1 * d2 + f2,
    )


def matrix_scale(matrix: tuple[float, ...]) -> float:
    """Isotropic scale factor of the linear part (square root of |det|)."""
    return abs(matrix[0] * matrix[3] - matrix[1] * matrix[2]) ** 0.5


@dataclass(frozen=True)
class TextRun:
    stream: int
    font: str
    size_pt: float
    char_spacing: float = 0.0
    word_spacing: float = 0.0


def scan_text_runs(stream: bytes, stream_index: int) -> list[TextRun]:
    """Return glyph runs with the effective size ``Tf size x Tm x CTM``.

    Runs are recorded when text is shown, so a ``Tm`` that follows ``Tf`` (as in
    Cairo output using ``1 Tf``) is applied to the size.
    """
    runs: list[TextRun] = []
    operands: list[bytes] = []
    ctm = IDENTITY
    ctm_stack: list[tuple[float, ...]] = []
    text_matrix = IDENTITY
    font = ""
    font_size = 0.0
    char_spacing = 0.0
    word_spacing = 0.0
    last: tuple[str, float] | None = None
    for match in TOKEN.finditer(stream):
        token = match.group(0)
        if token.startswith(b"%"):
            continue
        if token.startswith(b"("):
            operands.append(b"(")
            continue
        if token[:1] in (b"/", b"[", b"]", b"<") or NUMBER.match(token):
            operands.append(token)
            continue
        operator = token
        if operator == b"q":
            ctm_stack.append(ctm)
        elif operator == b"Q":
            if ctm_stack:
                ctm = ctm_stack.pop()
        elif operator == b"cm" and len(operands) >= 6:
            try:
                values = tuple(float(value) for value in operands[-6:])
            except ValueError:
                values = None
            if values:
                ctm = multiply(values, ctm)
        elif operator == b"BT":
            text_matrix = IDENTITY
        elif operator == b"Tm" and len(operands) >= 6:
            try:
                text_matrix = tuple(float(value) for value in operands[-6:])
            except ValueError:
                pass
        elif operator == b"Tf" and len(operands) >= 2:
            try:
                font = operands[-2].lstrip(b"/").decode("ascii", errors="replace")
                font_size = float(operands[-1])
            except ValueError:
                pass
        elif operator == b"Tc" and len(operands) >= 1:
            try:
                char_spacing = float(operands[-1])
            except ValueError:
                pass
        elif operator == b"Tw" and len(operands) >= 1:
            try:
                word_spacing = float(operands[-1])
            except ValueError:
                pass
        elif operator in SHOW_OPERATORS:
            size = abs(font_size) * matrix_scale(multiply(text_matrix, ctm))
            if size > 0 and last != (font, size, char_spacing, word_spacing):
                runs.append(
                    TextRun(
                        stream=stream_index,
                        font=font,
                        size_pt=size,
                        char_spacing=char_spacing,
                        word_spacing=word_spacing,
                    )
                )
                last = (font, size, char_spacing, word_spacing)
        operands.clear()
    return runs


def _inflate(payload: bytes) -> bytes:
    """Decompress one Flate stream, refusing to expand past MAX_STREAM_BYTES."""
    inflater = zlib.decompressobj()
    out = inflater.decompress(payload, MAX_STREAM_BYTES + 1)
    if len(out) > MAX_STREAM_BYTES or inflater.unconsumed_tail:
        raise zlib.error(f"expands past {MAX_STREAM_BYTES} bytes")
    return out


def decoded_streams(data: bytes) -> tuple[list[bytes], list[str]]:
    streams: list[bytes] = []
    warnings: list[str] = []
    cursor = 0
    stream_number = 0
    total = 0
    while True:
        match = STREAM_START.search(data, cursor)
        if not match:
            break
        stream_number += 1
        if stream_number > MAX_STREAMS:
            warnings.append(f"stopped after {MAX_STREAMS} streams")
            break
        end = data.find(b"endstream", match.end())
        if end < 0:
            warnings.append(f"stream {stream_number} has no endstream marker")
            break
        # Keep the raw bytes: zlib accepts the line break PDF puts before endstream.
        payload = data[match.end() : end]
        header = data[max(0, match.start() - 2048) : match.start()]
        dictionary_start = header.rfind(b"<<")
        dictionary = header[dictionary_start:] if dictionary_start >= 0 else header
        cursor = end + len(b"endstream")
        if b"/FlateDecode" in dictionary:
            try:
                payload = _inflate(payload)
            except zlib.error as exc:
                warnings.append(f"stream {stream_number} FlateDecode failed: {exc}")
                continue
        elif b"/Filter" in dictionary:
            warnings.append(f"stream {stream_number} uses an unsupported PDF filter")
            continue
        total += len(payload)
        if total > MAX_TOTAL_DECODED_BYTES:
            warnings.append(f"stopped at stream {stream_number}: decoded data passed {MAX_TOTAL_DECODED_BYTES} bytes")
            break
        streams.append(payload)
    return streams, warnings


def audit_pdf(data: bytes, minimum_pt: float = 5.0) -> dict[str, object]:
    streams, warnings = decoded_streams(data)
    if b"/Subtype /Form" in data or b"/Subtype/Form" in data:
        warnings.append(
            "the PDF contains Form XObjects; text inside them is measured without the matrix that placed the form"
        )
    runs: list[TextRun] = []
    for stream_index, stream in enumerate(streams, 1):
        runs.extend(scan_text_runs(stream, stream_index))
    below = [run for run in runs if run.size_pt < minimum_pt]
    spacing = [run for run in runs if run.char_spacing != 0 or run.word_spacing != 0]
    return {
        "auditable": bool(runs),
        "minimum_required_pt": minimum_pt,
        "minimum_found_pt": min((run.size_pt for run in runs), default=None),
        "text_run_count": len(runs),
        "below_minimum_count": len(below),
        "below_minimum": [asdict(run) for run in below],
        "spacing_note_count": len(spacing),
        "spacing_notes": [asdict(run) for run in spacing],
        "warnings": warnings,
    }


def journal_minimum(journal: str) -> float:
    """The minimum text size for a venue, from references/journal-specs.json."""
    venues = json.loads(SPECS_FILE.read_text(encoding="utf-8")).get("venues", {})
    if journal not in venues or not isinstance(venues[journal].get("min_pt"), (int, float)):
        raise ValueError(f"no min_pt for {journal!r}; venues: {', '.join(sorted(venues))}")
    return float(venues[journal]["min_pt"])


def render_text(path: Path, result: dict[str, object]) -> str:
    lines = [f"pdf: {path}", f"minimum required: {result['minimum_required_pt']:g} pt"]
    if not result["auditable"]:
        lines.append("verdict: NOT AUDITED, no supported text-showing operators were found")
    else:
        lines += [
            f"smallest effective size found: {result['minimum_found_pt']:.2f} pt",
            f"text runs: {result['text_run_count']}",
            f"runs below the minimum: {result['below_minimum_count']}",
            f"verdict: {'FAIL' if result['below_minimum_count'] else 'PASS'}",
        ]
    for run in result["below_minimum"]:
        lines.append(f"  - stream {run['stream']}: /{run['font']} {run['size_pt']:.2f} pt")
    if result["spacing_note_count"]:
        lines.append(
            f"note: {result['spacing_note_count']} run(s) set character or word spacing (Tc or Tw); "
            "look at the rendered text for loose or tight lettering"
        )
    for warning in result["warnings"]:
        lines.append(f"warning: {warning}")
    lines.append("note: a stream scan does not replace a look at the figure at its final size")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Smallest effective text size in an exported PDF figure.")
    parser.add_argument("pdf", type=Path, help="exported PDF figure")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--min-pt", type=float, help="minimum allowed effective size in points (default 5)")
    group.add_argument("--journal", help="take the minimum from references/journal-specs.json (nature, science, cell, ...)")
    parser.add_argument("--json", action="store_true", help="print one JSON document")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        minimum = journal_minimum(args.journal) if args.journal else (args.min_pt if args.min_pt is not None else 5.0)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not (0 < minimum < 1000):
        print("error: the minimum must be a positive number of points", file=sys.stderr)
        return 2
    try:
        if args.pdf.stat().st_size > MAX_PDF_BYTES:
            print(f"error: {args.pdf} is larger than {MAX_PDF_BYTES} bytes", file=sys.stderr)
            return 2
        data = args.pdf.read_bytes()
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not data.startswith(b"%PDF-"):
        print(f"error: not a PDF file: {args.pdf}", file=sys.stderr)
        return 2
    result = audit_pdf(data, minimum_pt=minimum)
    if args.json:
        print(json.dumps({"pdf": str(args.pdf), **result}, indent=2, ensure_ascii=False))
    else:
        print(render_text(args.pdf, result))
    if not result["auditable"]:
        return 3
    return 1 if result["below_minimum_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Optional: text values against source-data columns whose units differ by a power of ten.

Reads one or more text files (the person's own extraction of a paper or supplement) and
one or more source-data tables. For each table row label found on a text line that also
holds a number with a unit from the table in _units.py, it compares the text value with
the cell. A match to the digit under a different unit, or a clean power-of-ten gap in
the same unit family, is printed as a candidate for a person to check.

  uv run --with defusedxml==0.7.1 python3 -I magnitude_consistency.py --text supp.txt --data source.xlsx
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _safe_io as sio  # noqa: E402
from _units import MENTION_RE, UNITS, header_unit  # noqa: E402


def read_text(path: str) -> list[str]:
    if os.path.getsize(path) > sio.MAX_FILE_BYTES:
        raise sio.LimitError(f"{path} is larger than {sio.MAX_FILE_BYTES} bytes")
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read().splitlines()


def table_cells(path: str):
    out = []
    for sheet, cells in sio.read_tables(path):
        by_row = {}
        for r, c, t, n in cells:
            by_row.setdefault(r, {})[c] = (t, n)
        if not by_row:
            continue
        first = min(by_row)
        heads = {c: t for c, (t, n) in by_row[first].items() if not n}
        for r, row in by_row.items():
            if r == first:
                continue
            label = next((row[c][0] for c in sorted(row) if not row[c][1]), None)
            if not label or len(label) < 3:
                continue
            for c, (t, n) in row.items():
                if n and c in heads:
                    hu = header_unit(heads[c])
                    if hu:
                        out.append({"sheet": sheet, "label": label.strip(), "header": heads[c], "unit": hu[0],
                                    "family": hu[1][0], "factor": hu[1][1], "value": float(t), "cell": sio.cell_name(r, c)})
    return out


def compare(text_lines: list[str], cells: list[dict], min_value: float, rel: float):
    hits = []
    for ln, line in enumerate(text_lines, start=1):
        low = line.lower()
        mentions = []
        for m in MENTION_RE.finditer(line):
            try:
                v = float(m.group(1).replace(",", ""))
            except ValueError:
                continue
            fam, fac = UNITS[m.group(2)]
            mentions.append((v, m.group(2), fam, fac))
        if not mentions:
            continue
        for cell in cells:
            if cell["label"].lower() not in low:
                continue
            for v, unit, fam, fac in mentions:
                if fam != cell["family"] or abs(v) < min_value and abs(cell["value"]) < min_value:
                    continue
                if unit == cell["unit"]:
                    # same unit: only a clean power-of-ten gap is of interest
                    if cell["value"] and v and abs(v - cell["value"]) / max(abs(v), abs(cell["value"])) > rel:
                        r = v / cell["value"]
                        k = round(math.log10(abs(r))) if r else 0
                        if k and abs(r / 10 ** k - 1) <= rel:
                            hits.append(("SCALE-MISMATCH", ln, line.strip()[:160], v, unit, cell, f"text is {10 ** k:g} times the cell in the same unit"))
                    continue
                if v and abs(v - cell["value"]) / max(abs(v), abs(cell["value"])) <= rel:
                    hits.append(("UNIT-CONFUSION", ln, line.strip()[:160], v, unit, cell,
                                 f"same number, but the text says {unit} and the column says {cell['unit']} (factor {fac / cell['factor']:g})"))
    return hits


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--text", nargs="+", required=True)
    ap.add_argument("--data", nargs="+", required=True)
    ap.add_argument("--min-value", type=float, default=100.0, help="ignore pairs where both values are below this (default 100)")
    ap.add_argument("--tolerance", type=float, default=0.01)
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    try:
        lines = [l for p in a.text for l in read_text(p)]
        cells = [c for p in a.data for c in table_cells(p)]
    except Exception as e:  # limits, a bad workbook, a refused XML construct or a bad path
        print(f"cannot read the input: {e}", file=sys.stderr)
        return 2
    hits = compare(lines, cells, a.min_value, a.tolerance)
    print(f"{len(lines)} text lines, {len(cells)} labelled cells with a unit in the header")
    for kind, ln, line, v, unit, cell, why in hits:
        print(f"  {kind}: line {ln}: {v:g} {unit}; {cell['sheet']} {cell['cell']} ({cell['label']}, {cell['header']}) = {cell['value']:g}: {why}")
        print(f"      {line}")
    if not hits:
        print("  no candidate at these settings")
    print("A candidate is a unit or scale to check against the source, not a finding of error.")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump([{"kind": h[0], "line": h[1], "text": h[2], "value": h[3], "unit": h[4], "cell": h[5]["cell"], "why": h[6]} for h in hits], fh, indent=1)
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())

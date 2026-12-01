#!/usr/bin/env python3
"""Print only the source cells of a Jupyter notebook, never its outputs.

Usage:
    python3 -I notebook_source.py NOTEBOOK.ipynb
    python3 -I notebook_source.py NOTEBOOK.ipynb | python3 -I prefilter.py - --kind py

A notebook's output cells hold printed tables, plots and error traces, which
in a research project are often rows of real data. A review needs the code,
not the data it printed, so this prints each cell's source after a one-line
marker and leaves out outputs, attachments and execution counts. It reads the
file as JSON and never runs anything in it.

Exit codes: 0 printed, 2 usage error, unreadable file or not a notebook.
Standard library only; Python 3.8 or later.
"""
import json
import os
import sys

MAX_BYTES = 20000000


def source_cells(path):
    """Return a list of (number, cell_type, text) for the cells of a notebook."""
    if os.path.getsize(path) > MAX_BYTES:
        raise ValueError("file is larger than %d bytes" % MAX_BYTES)
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    cells = data.get("cells") if isinstance(data, dict) else None
    if not isinstance(cells, list):
        raise ValueError("not a notebook (no cells list)")
    out = []
    for number, cell in enumerate(cells, 1):
        if not isinstance(cell, dict):
            continue
        kind = cell.get("cell_type")
        if kind not in ("code", "markdown", "raw"):
            continue
        source = cell.get("source", "")
        if isinstance(source, list):
            source = "".join(str(part) for part in source)
        if not isinstance(source, str):
            continue
        out.append((number, kind, source))
    return out


def main(argv):
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip().split("\n\n")[1], file=sys.stderr)
        return 2
    try:
        cells = source_cells(argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print("notebook_source: %s" % exc, file=sys.stderr)
        return 2
    for number, kind, text in cells:
        print("# %%%% cell %d (%s)" % (number, kind))
        print(text.rstrip("\n"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

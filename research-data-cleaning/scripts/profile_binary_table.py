#!/usr/bin/env python3
"""Bounded, read-only aggregate profile of a Parquet or Excel (.xlsx) file.

This follows the exploratory-data-analysis safety contract: a regular file inside --root,
no symlinks or URLs, size and row caps, aggregate output only (no cell values), no network.
It needs pyarrow for Parquet and openpyxl for Excel, which it never installs.

  python3 profile_binary_table.py data.parquet --root .
  python3 profile_binary_table.py workbook.xlsx --root . [--sentinels 'Sheet1.age=-99']

Parquet: schema and row-group metadata, then a profile of the first --max-rows rows. Nested,
binary and list columns are listed by type and not read.
Excel: macro formats (.xlsm, .xlsb, .xls) and any workbook that holds a macro project are
refused. The archive is size-checked before it is opened, formulas are counted and never
evaluated, cached values are read, hidden sheets are reported, and error cells (#N/A,
#DIV/0!) and dates in text-looking columns are counted per column.
"""

from __future__ import annotations

import argparse
import os
import sys
import zipfile
from datetime import date, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    DEFAULT_MAX_BYTES, DEFAULT_MAX_ROWS, MAX_COLUMNS, CliError, ColumnAcc, bounded_rows,
    checked_input_file, clean_label, emit_json, parse_sentinel_arg,
)

MAX_ARCHIVE_BYTES = 256 * 1024 * 1024
MAX_MEMBERS = 5_000
MAX_RATIO = 200
MAX_SHEETS = 50
MAX_ROW_GROUPS_LISTED = 10_000
ERROR_CELLS = {"#N/A", "#DIV/0!", "#REF!", "#VALUE!", "#NAME?", "#NUM!", "#NULL!", "#SPILL!", "#CALC!"}
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def as_text(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return str(value)


def profile_parquet(path, max_rows, sentinels):
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError:
        raise CliError("pyarrow is not installed. Install it in a dedicated environment (pip install pyarrow); this script never installs packages.")
    try:
        pf = pq.ParquetFile(path, memory_map=False)
    except Exception:
        raise CliError("Refused: the file is not a readable Parquet file.")
    schema = pf.schema_arrow
    if len(schema.names) > MAX_COLUMNS:
        raise CliError("Refused: more than %d columns." % MAX_COLUMNS)
    flat = [i for i, f in enumerate(schema)
            if not (pa.types.is_nested(f.type) or pa.types.is_binary(f.type) or pa.types.is_large_binary(f.type))]
    skipped = [clean_label(schema.field(i).name) for i in range(len(schema)) if i not in flat]
    names = [schema.field(i).name for i in flat]
    for col in sentinels:
        if col not in names:
            raise CliError("Refused: sentinel column %s is not a readable column." % clean_label(col))
    accs = {n: ColumnAcc(n, sentinels.get(n, ())) for n in names}
    rows = 0
    truncated = False
    if names:
        for batch in pf.iter_batches(batch_size=10_000, columns=names):
            take = min(batch.num_rows, max_rows - rows)
            for n in names:
                for v in batch.column(n).slice(0, take).to_pylist():
                    accs[n].add(as_text(v))
            rows += take
            if rows >= max_rows:
                truncated = pf.metadata.num_rows > rows
                break
    issues = []
    if truncated:
        issues.append(("medium", "Only the first %d of %d rows were profiled." % (rows, pf.metadata.num_rows)))
    if skipped:
        issues.append(("low", "Columns not read (nested or binary): %s." % ", ".join(skipped[:20])))
    for a in accs.values():
        issues.extend(a.issues())
    issues.sort(key=lambda x: SEVERITY_ORDER[x[0]])
    return {
        "format": "parquet", "total_rows_in_file": pf.metadata.num_rows, "rows_profiled": rows, "complete": not truncated,
        "row_groups": min(pf.metadata.num_row_groups, MAX_ROW_GROUPS_LISTED),
        "arrow_types": {clean_label(schema.field(i).name): str(schema.field(i).type) for i in range(len(schema))},
        "column_profiles": [a.report() for a in accs.values()],
        "issues": [{"severity": s, "finding": t} for s, t in issues],
    }


def preflight_xlsx(path):
    try:
        with zipfile.ZipFile(path) as z:
            members = z.infolist()
            if len(members) > MAX_MEMBERS:
                raise CliError("Refused: the workbook archive has more than %d members." % MAX_MEMBERS)
            total = 0
            for m in members:
                name = m.filename
                if name.startswith("/") or ".." in name.split("/"):
                    raise CliError("Refused: the workbook archive has an unsafe member path.")
                if m.flag_bits & 0x1:
                    raise CliError("Refused: the workbook is encrypted.")
                total += m.file_size
                if m.compress_size and m.file_size / m.compress_size > MAX_RATIO and m.file_size > 1_000_000:
                    raise CliError("Refused: a workbook member expands more than %dx." % MAX_RATIO)
                if name.lower().endswith("vbaproject.bin"):
                    raise CliError("Refused: the workbook holds a macro project. Save a macro-free copy first.")
            if total > MAX_ARCHIVE_BYTES:
                raise CliError("Refused: the workbook expands to more than %d bytes." % MAX_ARCHIVE_BYTES)
    except zipfile.BadZipFile:
        raise CliError("Refused: the file is not a valid .xlsx archive.")


def profile_xlsx(path, max_rows, sentinels):
    try:
        import openpyxl
    except ImportError:
        raise CliError("openpyxl is not installed. Install it in a dedicated environment (pip install openpyxl); this script never installs packages.")
    preflight_xlsx(path)
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True, keep_links=False)
        wf = openpyxl.load_workbook(path, read_only=True, data_only=False, keep_links=False)
    except Exception:
        raise CliError("Refused: the workbook could not be opened read-only.")
    sheets, issues = [], []
    try:
        if len(wb.sheetnames) > MAX_SHEETS:
            raise CliError("Refused: more than %d sheets." % MAX_SHEETS)
        for name in wb.sheetnames:
            ws, wsf = wb[name], wf[name]
            label = clean_label(name)
            hidden = ws.sheet_state != "visible"
            if hidden:
                issues.append(("medium", "Sheet %s is %s. Hidden content is part of the file; decide whether it belongs in the analysis." % (label, ws.sheet_state)))
            it = ws.iter_rows(values_only=True)
            header, accs = None, []
            rows = errors = 0
            truncated = False
            err_by_col = []
            for row in it:
                cells = [as_text(v) for v in row]
                if header is None:
                    if not any(c.strip() for c in cells):
                        continue
                    if len(cells) > MAX_COLUMNS:
                        raise CliError("Refused: sheet %s has more than %d columns." % (label, MAX_COLUMNS))
                    header = [c.strip() for c in cells]
                    pref = label + "."
                    sent = {h: sentinels.get(pref + h, ()) for h in header}
                    accs = [ColumnAcc(h, sent[h]) for h in header]
                    err_by_col = [0] * len(header)
                    continue
                if rows >= max_rows:
                    truncated = True
                    break
                rows += 1
                for k, acc in enumerate(accs):
                    c = cells[k] if k < len(cells) else ""
                    if c in ERROR_CELLS:
                        err_by_col[k] += 1
                        errors += 1
                        c = ""
                    acc.add(c)
            formulas = 0
            seen = 0
            for row in wsf.iter_rows(values_only=True):
                seen += 1
                if seen > max_rows + 1:
                    break
                formulas += sum(1 for v in row if isinstance(v, str) and v.startswith("="))
            profiles = []
            for acc, ec in zip(accs, err_by_col):
                rep = acc.report()
                if ec:
                    rep["error_cells"] = ec
                profiles.append(rep)
                issues.extend((s, "Sheet %s: %s" % (label, t)) for s, t in acc.issues())
            if errors:
                issues.append(("high", "Sheet %s holds %d error cells (#N/A, #DIV/0! and the like), counted as missing here." % (label, errors)))
            if formulas:
                issues.append(("low", "Sheet %s holds %d formula cells. Cached values were read; formulas were not evaluated." % (label, formulas)))
            if truncated:
                issues.append(("medium", "Sheet %s: only the first %d data rows were profiled." % (label, max_rows)))
            sheets.append({"sheet": label, "state": ws.sheet_state, "data_rows_profiled": rows, "complete": not truncated,
                           "formula_cells": formulas, "error_cells": errors, "column_profiles": profiles})
    finally:
        wb.close()
        wf.close()
    issues.sort(key=lambda x: SEVERITY_ORDER[x[0]])
    return {"format": "xlsx", "sheets": sheets, "issues": [{"severity": s, "finding": t} for s, t in issues]}


def main(argv=None):
    p = argparse.ArgumentParser(description="Aggregate profile of a Parquet or xlsx file. Prints no cell values.")
    p.add_argument("input")
    p.add_argument("--root", default=".")
    p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    p.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    p.add_argument("--sentinels", default="", help="per-column codes; for Excel write Sheet.column=code|code")
    args = p.parse_args(argv)
    try:
        path = checked_input_file(args.input, args.root, args.max_bytes, {".parquet", ".xlsx"})
        max_rows = bounded_rows(args.max_rows)
        sent = parse_sentinel_arg(args.sentinels)
        result = profile_parquet(path, max_rows, sent) if path.lower().endswith(".parquet") else profile_xlsx(path, max_rows, sent)
    except CliError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    result["file"] = clean_label(os.path.basename(path))
    emit_json(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Recode sentinel codes per column and apply declared exclusions, writing a derived file.

The raw file is never modified: the output must be a new path, the raw file's SHA-256 is
recorded before and after, and every step lands in an append-only log with N before and
after. Exclusions are explicit rules from a JSON file, not judgement made by this script.

Each run needs a new log path: the log is append-only and records one run from start to end,
so a log that already holds a run is refused before anything is appended. Decisions written
earlier with cleaning_log.py decide may already be in the log. To rerun on the raw file, give
the rerun its own log (and a new or --force derived path).

Sentinel map (JSON):  {"age": ["-99", "999"], "sex": ["9"]}      codes are per column only
Exclusions (JSON list, applied in order):
  [{"label": "Age under 18", "column": "age", "op": "lt", "value": 18, "reason": "protocol 4.2", "decision": "D1"},
   {"label": "Repeat of an earlier participant", "op": "repeat_key", "columns": ["id"]}]
ops: eq, ne, in, not_in, lt, le, gt, ge, missing, repeat_key. A rule removes the rows where it is
TRUE. A row whose value is missing or cannot be compared is kept by every op except `missing`,
and the count of such rows is logged, so a missing value is never dropped by accident.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    DEFAULT_MAX_BYTES, DEFAULT_MAX_ROWS, CliError, bounded_rows, checked_input_file, clean_label,
    checked_output_path, emit_json, is_missing, parse_number, refuse_output_over_raw, same_code, write_new_file,
)
from cleaning_log import CleaningLog, flow_table  # noqa: E402

OPS = {"eq", "ne", "in", "not_in", "lt", "le", "gt", "ge", "missing", "repeat_key"}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_json(path, root, what):
    real = checked_input_file(path, root, 1024 * 1024, {".json"})
    try:
        with open(real, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        raise CliError("Refused: the %s file is not valid JSON." % what)


def compare(op, cell, value):
    """True when the exclusion rule fires for this cell; None when the cell cannot be judged."""
    if is_missing(cell):
        return None
    s = cell.strip()
    if op in ("eq", "ne", "in", "not_in"):
        options = value if op in ("in", "not_in") else [value]
        hit = any(same_code(s, str(o)) for o in options)
        return hit if op in ("eq", "in") else not hit
    num, bound = parse_number(s), parse_number(str(value))
    if num is None or bound is None:
        return None
    return {"lt": num < bound, "le": num <= bound, "gt": num > bound, "ge": num >= bound}[op]


def validate_exclusions(rules, header):
    if not isinstance(rules, list):
        raise CliError("Refused: exclusions must be a JSON list.")
    for r in rules:
        if not isinstance(r, dict) or r.get("op") not in OPS or not r.get("label"):
            raise CliError("Refused: every exclusion needs a label and an op from: %s." % ", ".join(sorted(OPS)))
        cols = r.get("columns") if r["op"] == "repeat_key" else [r.get("column")]
        if not cols or any(c not in header for c in cols):
            raise CliError("Refused: exclusion '%s' names a column that is not in the header." % clean_label(r["label"]))
        if r["op"] not in ("missing", "repeat_key") and "value" not in r:
            raise CliError("Refused: exclusion '%s' needs a value." % clean_label(r["label"]))


def run(raw, out, log_path, root, sentinel_map, exclusions, max_bytes, max_rows, force):
    raw_real = checked_input_file(raw, root, max_bytes, {".csv", ".tsv"})
    out_path = checked_output_path(out, root)
    log_path = checked_output_path(log_path, root)
    refuse_output_over_raw(out_path, [raw_real])
    refuse_output_over_raw(log_path, [raw_real])
    delimiter = "\t" if raw_real.lower().endswith(".tsv") else ","
    if not out_path.lower().endswith(".tsv" if delimiter == "\t" else ".csv"):
        raise CliError("Refused: the derived file must keep the raw file's extension.")
    raw_hash = sha256_file(raw_real)
    with open(raw_real, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=delimiter)
        try:
            header = next(reader)
            rows = []
            cut_rows = padded_rows = 0
            for row in reader:
                if len(rows) >= max_rows:
                    raise CliError("Refused: more than --max-rows rows.")
                if len(row) > len(header):
                    cut_rows += 1
                elif len(row) < len(header):
                    padded_rows += 1
                rows.append((row + [""] * len(header))[: len(header)])
        except (StopIteration, UnicodeDecodeError, csv.Error):
            raise CliError("Refused: the raw file is empty or not readable UTF-8 delimited text.")
    names = [h.strip() for h in header]
    validate_exclusions(exclusions, names)
    for col in sentinel_map:
        if col not in names:
            raise CliError("Refused: sentinel column %s is not in the header." % clean_label(col))
    log = CleaningLog(log_path)
    if any(e.get("kind") == "start" for e in log.entries):
        raise CliError("Refused: the log already records a cleaning run. Use a new --log path for each run; the log is append-only and nothing was written.")
    n = len(rows)
    log.append("start", raw_name=clean_label(os.path.basename(raw_real)), raw_sha256=raw_hash, n_rows=n,
               rows_cut_to_header_width=cut_rows, rows_padded_to_header_width=padded_rows)
    if sentinel_map:
        recoded = {}
        for col, codes in sentinel_map.items():
            i = names.index(col)
            count = 0
            for row in rows:
                if any(same_code(row[i], str(c)) for c in codes if row[i].strip()):
                    row[i] = ""
                    count += 1
            recoded[col] = count
        log.step("Sentinel codes recoded to missing, per column", n, n, kind="recode",
                 reason="column-specific map", cells_recoded=recoded)
    for rule in exclusions:
        op = rule["op"]
        kept, unjudged = [], 0
        seen = set()
        for row in rows:
            if op == "repeat_key":
                idx = [names.index(c) for c in rule["columns"]]
                key = tuple(row[i].strip() for i in idx)
                if any(is_missing(k) for k in key):
                    unjudged += 1
                    kept.append(row)
                elif key in seen:
                    continue
                else:
                    seen.add(key)
                    kept.append(row)
                continue
            cell = row[names.index(rule["column"])]
            if op == "missing":
                fire = is_missing(cell)
            else:
                fire = compare(op, cell, rule.get("value"))
                if fire is None:
                    unjudged += 1
                    fire = False
            if not fire:
                kept.append(row)
        log.step(rule["label"], len(rows), len(kept), reason=rule.get("reason", ""), decision=rule.get("decision"),
                 rule_op=op, rows_kept_because_value_missing_or_not_comparable=unjudged)
        rows = kept
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=delimiter, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    write_new_file(out_path, buf.getvalue(), force)
    if sha256_file(raw_real) != raw_hash:
        raise CliError("The raw file changed while this ran. Stop and investigate before using the output.")
    log.append("end", out_name=clean_label(os.path.basename(out_path)), out_sha256=sha256_file(out_path), n_rows=len(rows),
               raw_sha256_unchanged=True)
    return {"raw_rows": n, "final_rows": len(rows), "raw_sha256": raw_hash, "raw_unchanged": True,
            "rows_cut_to_header_width": cut_rows, "rows_padded_to_header_width": padded_rows,
            "output": clean_label(os.path.basename(out_path)), "flow": flow_table(log.entries)}


def main(argv=None):
    p = argparse.ArgumentParser(description="Recode sentinels and apply declared exclusions to a derived copy.")
    p.add_argument("--raw", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--log", required=True)
    p.add_argument("--sentinel-map")
    p.add_argument("--exclusions")
    p.add_argument("--root", default=".")
    p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    p.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    p.add_argument("--force", action="store_true", help="replace an existing DERIVED file (never the raw one)")
    args = p.parse_args(argv)
    try:
        smap = load_json(args.sentinel_map, args.root, "sentinel map") if args.sentinel_map else {}
        if not isinstance(smap, dict) or not all(isinstance(v, list) for v in smap.values()):
            raise CliError("Refused: the sentinel map must be {column: [codes]}. Codes are per column.")
        excl = load_json(args.exclusions, args.root, "exclusions") if args.exclusions else []
        result = run(args.raw, args.out, args.log, args.root, smap, excl, args.max_bytes, bounded_rows(args.max_rows), args.force)
    except CliError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    emit_json(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())

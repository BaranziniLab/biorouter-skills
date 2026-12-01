#!/usr/bin/env python3
"""Generate a codebook from a cleaned CSV or TSV file and a small variables file.

The codebook is built from the cleaned data, not from the protocol: types, observed ranges
and missing counts are measured, while labels, units, allowed values, missing codes and
provenance come from the variables file and are checked against the data. It lists a
variable that is in the data but undocumented, a documented variable that is not in the
data, a value outside its declared range or allowed set, and a declared missing code that
is still present in the cleaned file.

Variables file (JSON):
{"variables": {"age": {"label": "Age at enrolment", "units": "years", "type": "integer",
                        "range": [0, 120], "missing_codes": ["-99"], "source": "intake form item 3"},
               "arm": {"label": "Study arm", "allowed": ["control", "treated"], "source": "randomisation file"},
               "bmi": {"label": "Body mass index", "units": "kg/m2", "derived_from": "weight_kg / height_m^2"}}}

Writes <prefix>.csv and <prefix>.md (new files only unless --force) and prints a JSON summary.
Allowed values are listed only when the variables file declares them; observed category values
are not copied from the data, because a category can be identifying.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (  # noqa: E402
    DEFAULT_MAX_BYTES, DEFAULT_MAX_ROWS, CliError, bounded_rows, checked_input_file, clean_label,
    checked_output_path, emit_json, is_missing, parse_date, parse_number, same_code, write_new_file,
)

FIELDS = ["variable", "label", "type", "units", "allowed_or_range", "observed", "n_rows", "n_missing", "pct_missing",
          "missing_codes_recorded", "source_or_derivation", "notes"]
META_KEYS = {"label", "units", "type", "range", "allowed", "missing_codes", "source", "derived_from", "reverse_coded", "notes"}


def build(header, rows, meta):
    variables = meta.get("variables", {})
    problems = []
    for name in variables:
        if name not in header:
            problems.append("%s is documented but not in the data." % clean_label(name))
    entries = []
    for i, name in enumerate(header):
        spec = variables.get(name)
        if spec is None:
            problems.append("%s is in the data but has no entry in the variables file." % clean_label(name))
            spec = {}
        elif set(spec) - META_KEYS:
            raise CliError("Refused: variable %s has unknown keys: %s." % (clean_label(name), ", ".join(sorted(set(spec) - META_KEYS))))
        codes = [str(c) for c in spec.get("missing_codes", [])]
        n = len(rows)
        missing = still_coded = out_of_range = not_allowed = zero_led = 0
        nums, dates = [], []
        kinds = set()
        for row in rows:
            raw = row[i] if i < len(row) else ""
            if is_missing(raw):
                missing += 1
                continue
            if any(same_code(raw, c) for c in codes):
                still_coded += 1
                continue
            s = raw.strip()
            num = parse_number(s)
            if num is not None:
                if len(s) > 1 and s.isdigit() and s.startswith("0"):
                    zero_led += 1
                nums.append(num)
                kinds.add("integer" if isinstance(num, int) else "float")
                lo_hi = spec.get("range")
                if lo_hi and not (lo_hi[0] <= num <= lo_hi[1]):
                    out_of_range += 1
            elif parse_date(s):
                dates.append(parse_date(s))
                kinds.add("date")
            else:
                kinds.add("text")
            if spec.get("allowed") is not None and s not in [str(a) for a in spec["allowed"]]:
                not_allowed += 1
        if len(kinds) > 1:
            inferred = "float" if kinds == {"integer", "float"} else "mixed"
        else:
            inferred = next(iter(kinds)) if kinds else "empty"
        if nums:
            observed = "%s to %s" % (min(nums), max(nums))
        elif dates:
            observed = "%s to %s" % (min(dates).date().isoformat(), max(dates).date().isoformat())
        else:
            observed = ""
        declared = spec.get("type")
        # A column declared text may hold digits (zero-padded identifiers kept as text on purpose).
        text_digits = declared == "text" and inferred in ("integer", "float")
        if declared and declared != inferred and inferred not in ("empty",) and not text_digits and not (declared == "number" and inferred in ("integer", "float")):
            problems.append("%s is declared %s but the data reads as %s." % (clean_label(name), declared, inferred))
        if zero_led and declared != "text":
            problems.append("%s has %d numeric-looking values with a leading zero; declare it as text so identifier padding is kept." % (clean_label(name), zero_led))
        if still_coded:
            problems.append("%s still holds %d declared missing-code values; the cleaned file should have recoded them." % (clean_label(name), still_coded))
        if out_of_range:
            problems.append("%s has %d values outside its declared range." % (clean_label(name), out_of_range))
        if not_allowed:
            problems.append("%s has %d values outside its allowed set." % (clean_label(name), not_allowed))
        if spec.get("allowed") is not None:
            allowed = "; ".join(str(a) for a in spec["allowed"])
        elif spec.get("range"):
            allowed = "%s to %s" % tuple(spec["range"])
        else:
            allowed = ""
        notes = []
        if spec.get("reverse_coded"):
            notes.append("reverse coded")
        if spec.get("notes"):
            notes.append(str(spec["notes"]))
        entries.append({
            "variable": clean_label(name), "label": spec.get("label", ""), "type": declared or inferred, "units": spec.get("units", ""),
            "allowed_or_range": allowed, "observed": observed, "n_rows": n, "n_missing": missing,
            "pct_missing": round(100.0 * missing / n, 1) if n else 0.0, "missing_codes_recorded": "; ".join(codes),
            "source_or_derivation": spec.get("source") or spec.get("derived_from") or "", "notes": "; ".join(notes),
        })
    return entries, problems


def to_markdown(entries, problems, title):
    lines = ["# Codebook: %s" % title, "", "| " + " | ".join(FIELDS) + " |", "|" + "---|" * len(FIELDS)]
    for e in entries:
        lines.append("| " + " | ".join(str(e[f]).replace("|", "/") for f in FIELDS) + " |")
    lines += ["", "## Open items", ""] + (["- " + p for p in problems] if problems else ["None."])
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="Generate a codebook from a cleaned table.")
    p.add_argument("input")
    p.add_argument("--variables", required=True)
    p.add_argument("--out-prefix", required=True, help="writes <prefix>.csv and <prefix>.md")
    p.add_argument("--root", default=".")
    p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    p.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    p.add_argument("--force", action="store_true")
    args = p.parse_args(argv)
    try:
        path = checked_input_file(args.input, args.root, args.max_bytes, {".csv", ".tsv"})
        vpath = checked_input_file(args.variables, args.root, 1024 * 1024, {".json"})
        try:
            with open(vpath, "r", encoding="utf-8") as handle:
                meta = json.load(handle)
        except (OSError, ValueError):
            raise CliError("Refused: the variables file is not valid JSON.")
        if not isinstance(meta, dict) or not isinstance(meta.get("variables", {}), dict):
            raise CliError("Refused: the variables file must be {\"variables\": {...}}.")
        max_rows = bounded_rows(args.max_rows)
        delimiter = "\t" if path.lower().endswith(".tsv") else ","
        with open(path, "r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle, delimiter=delimiter)
            try:
                header = [h.strip() for h in next(reader)]
                rows = []
                for row in reader:
                    if len(rows) >= max_rows:
                        raise CliError("Refused: more than --max-rows rows.")
                    rows.append(row)
            except (StopIteration, UnicodeDecodeError, csv.Error):
                raise CliError("Refused: the file is empty or not readable UTF-8 delimited text.")
        entries, problems = build(header, rows, meta)
        prefix = checked_output_path(args.out_prefix, args.root)
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(entries)
        write_new_file(prefix + ".csv", buf.getvalue(), args.force)
        write_new_file(prefix + ".md", to_markdown(entries, problems, clean_label(os.path.basename(path))), args.force)
    except CliError as exc:
        sys.stderr.write(str(exc) + "\n")
        return 2
    emit_json({"variables": len(entries), "rows": len(rows), "open_items": problems})
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

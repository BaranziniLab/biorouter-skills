#!/usr/bin/env python3
"""Turn GEO series-matrix sample characteristics into a covariate table.

Written for Biorouter (Baranzini Lab, UCSF). Python 3.9+, standard library only.

Two modes:
  survey   print every characteristics row with its key prefix and unique values,
           so a person (or an agent) can choose rows and write the rules.
  convert  apply a JSON rules file and write a CSV of sample, trait, age, sex.

The rules file is data, never code. Each variable names a row (0-based, in the
order the characteristics lines appear in the file) and one conversion:
  {"trait": {"row": 3, "type": "binary", "map": {"tumor": 1, "normal": 0}},
   "age":   {"row": 1, "type": "continuous", "regex": "([0-9]+(?:[.][0-9]+)?)"},
   "sex":   {"row": 2, "type": "binary", "map": {"female": 0, "male": 1}}}
A value is lowercased and stripped, the text before the first colon is removed,
and then the map or regex applies. Anything not matched becomes NA and is counted
and reported; nothing is guessed. The output file must not already exist.

  python3 -I characteristics_to_covariates.py survey series_matrix.txt
  python3 -I characteristics_to_covariates.py convert series_matrix.txt rules.json out.csv
  python3 -I characteristics_to_covariates.py --demo
"""
import csv
import json
import os
import re
import sys
import tempfile

MAX_UNIQUE_SHOWN = 12


def read_series_matrix(path):
    """Return (accessions, rows). rows is a list of lists of cell strings."""
    accessions, rows = None, []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("!series_matrix_table_begin"):
                break
            if line.startswith("!Sample_geo_accession"):
                accessions = [c.strip().strip('"') for c in line.rstrip("\n").split("\t")[1:]]
            elif line.startswith("!Sample_characteristics_ch1"):
                rows.append([c.strip().strip('"') for c in line.rstrip("\n").split("\t")[1:]])
    if not accessions:
        raise SystemExit("no !Sample_geo_accession line found: not a series matrix file")
    for i, r in enumerate(rows):
        if len(r) != len(accessions):
            raise SystemExit(f"characteristics row {i} has {len(r)} cells for {len(accessions)} samples")
    return accessions, rows


def strip_key(cell):
    """Text after the first colon, lowercased. Cells without a colon are kept whole."""
    text = cell.strip().lower()
    return text.split(":", 1)[1].strip() if ":" in text else text


def key_of(cell):
    return cell.strip().lower().split(":", 1)[0].strip() if ":" in cell else ""


def survey(path):
    accessions, rows = read_series_matrix(path)
    print(f"{len(accessions)} samples, {len(rows)} characteristics rows")
    for i, r in enumerate(rows):
        keys = sorted({key_of(c) for c in r if c})
        vals = sorted({strip_key(c) for c in r if c})
        empty = sum(1 for c in r if not c)
        note = ""
        if len(keys) > 1:
            note = "  WARNING: more than one key prefix in this row; a field was packed into the wrong row for some samples"
        shown = vals[:MAX_UNIQUE_SHOWN]
        more = f" ... (+{len(vals) - MAX_UNIQUE_SHOWN} more)" if len(vals) > MAX_UNIQUE_SHOWN else ""
        print(f"[{i}] keys={keys} unique={len(vals)} empty_cells={empty}{note}")
        print(f"     {shown}{more}")


RANGE_RE = re.compile(r"[0-9.]\s*(?:-|\u2013|\u2014|to)\s*[0-9]")
BOUND_RE = re.compile(r"[<>\u2264\u2265~]|\b(?:over|under|above|below|about|approx)\b")
UNIT_RE = re.compile(r"[0-9.]\s*(?:months?|mos?|weeks?|wks?|days?|d|hours?|hrs?|h)\b")


def continuous_problem(text):
    """Why a continuous cell must not become a number, or None. Ranges, bounds
    and non-year units are left missing and counted, never guessed."""
    if RANGE_RE.search(text):
        return "range"
    if BOUND_RE.search(text):
        return "bound"
    if UNIT_RE.search(text):
        return "unit"
    return None


def convert_cell(cell, spec):
    if not cell:
        return None
    text = strip_key(cell)
    if spec["type"] == "binary":
        mapping = {str(k).lower(): v for k, v in spec["map"].items()}
        return mapping.get(text)
    if spec["type"] == "continuous":
        if continuous_problem(text):
            return None
        m = re.search(spec.get("regex", r"(-?[0-9]+(?:[.][0-9]+)?)"), text)
        if not m:
            return None
        try:
            return float(m.group(1))
        except ValueError:
            return None
    raise SystemExit(f"unknown type {spec['type']!r}: use binary or continuous")


def convert(path, rules_path, out_path):
    if os.path.exists(out_path):
        raise SystemExit(f"{out_path} already exists; this script never overwrites")
    with open(rules_path, encoding="utf-8") as fh:
        rules = json.load(fh)
    accessions, rows = read_series_matrix(path)
    names = [n for n in ("trait", "age", "sex") if n in rules]
    if "trait" not in rules:
        raise SystemExit("rules must define a trait")
    table = {n: [] for n in names}
    report = []
    for n in names:
        spec = rules[n]
        row = spec["row"]
        if not isinstance(row, int) or not 0 <= row < len(rows):
            raise SystemExit(f"{n}: row {row!r} is not a characteristics row (0 to {len(rows) - 1})")
        vals = [convert_cell(c, spec) for c in rows[row]]
        table[n] = vals
        na = sum(v is None for v in vals)
        distinct = sorted({v for v in vals if v is not None})
        report.append(f"{n}: row {row}, {len(vals) - na} converted, {na} NA, distinct {distinct[:6]}")
        if len(distinct) < 2:
            report.append(f"  WARNING {n} is constant or empty after conversion: it cannot be used as a variable")
        if spec["type"] == "continuous":
            bad = {}
            for c, v in zip(rows[row], vals):
                if c and v is None and continuous_problem(strip_key(c)):
                    bad.setdefault(continuous_problem(strip_key(c)), set()).add(strip_key(c))
            for why, seen in sorted(bad.items()):
                report.append(f"  {why} values left as NA (not converted): {sorted(seen)[:MAX_UNIQUE_SHOWN]}")
        if spec["type"] == "binary":
            unmapped = sorted({strip_key(c) for c, v in zip(rows[row], vals) if c and v is None})
            if unmapped:
                report.append(f"  unmapped values left as NA: {unmapped[:MAX_UNIQUE_SHOWN]}")
    with open(out_path, "x", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["sample"] + names)
        for i, acc in enumerate(accessions):
            w.writerow([acc] + ["" if table[n][i] is None else table[n][i] for n in names])
    print("\n".join(report))
    print(f"wrote {out_path}")


DEMO = """!Series_title\t"invented cohort"
!Sample_geo_accession\t"S1"\t"S2"\t"S3"\t"S4"\t"S5"\t"S6"
!Sample_characteristics_ch1\t"age: 61"\t"age: 55"\t"age: 70"\t"age: n/a"\t"age: 48"\t"age: 60-69"
!Sample_characteristics_ch1\t"gender: Female"\t"gender: Male"\t"gender: Male"\t"gender: Female"\t"gender: Female"\t"gender: unknown"
!Sample_characteristics_ch1\t"tissue: tumor"\t"tissue: normal"\t"tissue: tumor"\t"tissue: normal"\t"tissue: tumor"\t"tissue: adjacent"
!series_matrix_table_begin
ID_REF\tS1\tS2\tS3\tS4\tS5\tS6
!series_matrix_table_end
"""
DEMO_RULES = {
    "trait": {"row": 2, "type": "binary", "map": {"tumor": 1, "normal": 0}},
    "age": {"row": 0, "type": "continuous"},
    "sex": {"row": 1, "type": "binary", "map": {"female": 0, "male": 1}},
}


def demo():
    with tempfile.TemporaryDirectory() as tmp:
        sm = os.path.join(tmp, "series_matrix.txt")
        rules = os.path.join(tmp, "rules.json")
        out = os.path.join(tmp, "covariates.csv")
        with open(sm, "w") as fh:
            fh.write(DEMO)
        with open(rules, "w") as fh:
            json.dump(DEMO_RULES, fh)
        survey(sm)
        convert(sm, rules, out)
        with open(out) as fh:
            got = list(csv.reader(fh))
        assert got[0] == ["sample", "trait", "age", "sex"], got[0]
        by = {r[0]: r for r in got[1:]}
        assert by["S1"][1:] == ["1", "61.0", "0"], by["S1"]
        assert by["S4"][2] == "", "n/a age must stay NA"
        assert by["S6"][2] == "", "an age range must stay NA"
        for text, why in (("60-69", "range"), (">89", "bound"), ("6 months", "unit"), ("12 d", "unit"), ("61 years", None), ("61", None)):
            assert continuous_problem(text) == why, (text, continuous_problem(text))
            assert (convert_cell("age: " + text, {"type": "continuous"}) is None) == (why is not None), text
        assert by["S6"][1] == "" and by["S6"][3] == "", "unmapped adjacent and unknown must stay NA"
        try:
            convert(sm, rules, out)
        except SystemExit:
            pass
        else:
            raise AssertionError("overwrite was not refused")
        print("DEMO PASS")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--demo"]:
        demo()
    elif len(a) == 2 and a[0] == "survey":
        survey(a[1])
    elif len(a) == 4 and a[0] == "convert":
        convert(a[1], a[2], a[3])
    else:
        raise SystemExit(__doc__)

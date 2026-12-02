#!/usr/bin/env python3
"""Audit NIH RePORTER v2 project results that a person already saved to files.

Reads JSON only. It makes no network call, runs nothing from the data and writes
nothing except the report on standard output (or --json). It checks the things
that quietly spoil a funding count:

  1. pages: rows read against meta.total, and the same application id read twice;
  2. units: project-year rows, distinct full project numbers, distinct core awards;
  3. nulls: a missing award amount is unknown, never zero, and totals say how many
     rows they cover;
  4. multi-component awards: a parent row and its subproject rows can both carry
     dollars, so adding them double counts when the components add up to the
     parent. The audit compares them and withholds a unique-award total when the
     structure does not reconcile;
  5. fiscal years: a per-year table, with a year the person names as partial left
     out of the comparison column.

Usage:
  python3 -I reporter_audit.py results1.json [results2.json ...]
          [--partial-fy 2026] [--json] [--self-test]

Each file is either a full response ({"meta": {...}, "results": [...]}) or a bare
list of result objects. Exit codes: 0 no finding that withholds a number,
1 at least one number must be withheld or the pages do not reconcile,
2 the input could not be read.
"""
import json
import sys
from collections import defaultdict

PAIRS = {
    "appl_id": ("appl_id", "ApplId"),
    "subproject_id": ("subproject_id", "SubprojectId"),
    "fiscal_year": ("fiscal_year", "FiscalYear"),
    "project_num": ("project_num", "ProjectNum"),
    "core_project_num": ("core_project_num", "CoreProjectNum"),
    "award_amount": ("award_amount", "AwardAmount"),
}


def get(row, name):
    for key in PAIRS[name]:
        if key in row:
            return row[key]
    return None


def load(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, list):
        return None, data
    if isinstance(data, dict) and isinstance(data.get("results"), list):
        meta = data.get("meta") if isinstance(data.get("meta"), dict) else None
        return meta, data["results"]
    raise ValueError("expected a list or an object with a results list")


def amount(row):
    value = get(row, "award_amount")
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def audit(pages, partial_fy=None):
    rows, totals = [], []
    for meta, page_rows in pages:
        rows.extend(r for r in page_rows if isinstance(r, dict))
        if meta and isinstance(meta.get("total"), int):
            totals.append(meta["total"])
    report = {"findings": [], "withhold": []}

    # 1. pages
    seen, repeats = set(), []
    for row in rows:
        ident = get(row, "appl_id")
        key = ident if ident is not None else (
            get(row, "project_num"), get(row, "subproject_id"), get(row, "fiscal_year"))
        if key in seen:
            repeats.append(key)
        seen.add(key)
    report["rows_read"] = len(rows)
    report["distinct_rows"] = len(seen)
    report["meta_total"] = max(totals) if totals else None
    if repeats:
        report["findings"].append(
            f"{len(repeats)} row(s) appear more than once across the files: the pages overlap or a page was read twice")
        report["withhold"].append("counts and dollars until the repeated rows are removed")
    if totals and len(set(totals)) > 1:
        report["findings"].append(
            f"files report different meta.total values {sorted(set(totals))}: they are not one search")
        report["withhold"].append("any total across these files")
    if totals and len(seen) != max(totals):
        report["findings"].append(
            f"{len(seen)} distinct rows read but meta.total is {max(totals)}: the slice is incomplete or over-read")
        report["withhold"].append("totals for this slice, or narrow it and read the pieces separately")
    if not totals:
        report["findings"].append("no meta.total was supplied, so completeness cannot be checked")

    # 2. units
    full = {get(r, "project_num") for r in rows if get(r, "project_num")}
    core = {get(r, "core_project_num") for r in rows if get(r, "core_project_num")}
    report["units"] = {
        "project_year_rows": len(rows),
        "distinct_full_project_numbers": len(full),
        "distinct_core_awards": len(core),
        "rows_without_core_number": sum(1 for r in rows if not get(r, "core_project_num")),
    }

    # 3. nulls
    known = [amount(r) for r in rows if amount(r) is not None]
    unknown = len(rows) - len(known)
    report["amounts"] = {
        "rows_with_amount": len(known),
        "rows_amount_unknown": unknown,
        "sum_of_known_nominal_dollars": sum(known) if known else None,
    }
    if unknown:
        report["findings"].append(
            f"{unknown} of {len(rows)} rows have no award amount: they are unknown, not zero; any dollar figure covers only the {len(known)} rows that report one")
    if not known and rows:
        report["findings"].append("no row reports an amount: dollars, shares and growth are unavailable, not zero")
        report["withhold"].append("every dollar figure")

    # 4. multi-component awards
    groups = defaultdict(list)
    for row in rows:
        groups[(get(row, "project_num"), get(row, "fiscal_year"))].append(row)
    multi = []
    for (num, fy), members in groups.items():
        subs = [r for r in members if get(r, "subproject_id") not in (None, "", 0)]
        if not subs:
            continue
        sub_ids = {id(r) for r in subs}
        parents = [r for r in members if id(r) not in sub_ids]
        sub_sum = sum(a for a in (amount(r) for r in subs) if a is not None)
        sub_unknown = sum(1 for r in subs if amount(r) is None)
        parent_amt = amount(parents[0]) if parents else None
        if not parents:
            verdict = "components with no parent row in the slice"
        elif sub_unknown or parent_amt is None:
            verdict = "cannot compare: an amount is missing"
        elif abs(sub_sum - parent_amt) < 1:
            verdict = "components add up to the parent: adding every row double counts"
        else:
            verdict = "components do not add up to the parent"
        multi.append({"project_num": num, "fiscal_year": fy, "components": len(subs),
                      "component_sum": sub_sum, "parent_amount": parent_amt, "verdict": verdict})
        if verdict != "components add up to the parent: adding every row double counts":
            report["withhold"].append(f"a unique-award dollar total (structure of {num} FY{fy} does not reconcile)")
        else:
            report["findings"].append(
                f"{num} FY{fy}: components add up to the parent; count the parent amount once and show components separately")
    report["multi_component"] = multi

    # 5. fiscal years
    by_year = defaultdict(lambda: {"rows": 0, "known_amount_rows": 0, "sum_known": 0.0})
    for row in rows:
        fy = get(row, "fiscal_year")
        bucket = by_year[fy]
        bucket["rows"] += 1
        value = amount(row)
        if value is not None:
            bucket["known_amount_rows"] += 1
            bucket["sum_known"] += value
    years = {str(fy): v for fy, v in sorted(by_year.items(), key=lambda kv: (kv[0] is None, kv[0]))}
    report["by_fiscal_year"] = years
    if partial_fy is not None and str(partial_fy) in years:
        years[str(partial_fy)]["excluded_from_comparison"] = "named as partial by the person"
        report["findings"].append(
            f"FY{partial_fy} is treated as partial and left out of year-to-year comparison; growth must not use it as an endpoint")
    elif years:
        newest = max(k for k in years if k != "None") if any(k != "None" for k in years) else None
        if newest:
            report["findings"].append(
                f"FY{newest} is the newest year in the slice: confirm on RePORTER whether it is complete before using it as an endpoint (pass --partial-fy {newest} to exclude it)")
    report["withhold"] = sorted(set(report["withhold"]))
    return report


def render(report):
    out = []
    out.append(f"rows read: {report['rows_read']}; distinct rows: {report['distinct_rows']}; meta.total: {report['meta_total']}")
    u = report["units"]
    out.append(f"units: {u['project_year_rows']} project-year rows, {u['distinct_full_project_numbers']} full project numbers, {u['distinct_core_awards']} distinct core awards")
    a = report["amounts"]
    total = "unavailable" if a["sum_of_known_nominal_dollars"] is None else f"{a['sum_of_known_nominal_dollars']:,.0f} nominal dollars"
    out.append(f"amounts: {a['rows_with_amount']} rows report one, {a['rows_amount_unknown']} unknown; sum of the known rows: {total}")
    for m in report["multi_component"]:
        out.append(f"multi-component {m['project_num']} FY{m['fiscal_year']}: {m['components']} components, sum {m['component_sum']:,.0f}, parent {m['parent_amount']}: {m['verdict']}")
    out.append("by fiscal year (rows, rows with an amount, sum of known amounts):")
    for fy, v in report["by_fiscal_year"].items():
        note = f"  [{v['excluded_from_comparison']}]" if "excluded_from_comparison" in v else ""
        out.append(f"  {fy}: {v['rows']}, {v['known_amount_rows']}, {v['sum_known']:,.0f}{note}")
    for f in report["findings"]:
        out.append(f"finding: {f}")
    if report["withhold"]:
        out.append("withhold: " + "; ".join(report["withhold"]))
    else:
        out.append("withhold: nothing")
    return "\n".join(out)


def run(argv):
    paths = [a for a in argv if not a.startswith("--") and not a.isdigit()]
    partial = None
    if "--partial-fy" in argv:
        at = argv.index("--partial-fy")
        try:
            partial = int(argv[at + 1])
        except (IndexError, ValueError):
            print("--partial-fy needs a year", file=sys.stderr)
            return 2
        paths = [p for p in paths if p != argv[at + 1]]
    if not paths:
        print(__doc__)
        return 2
    pages = []
    for path in paths:
        try:
            pages.append(load(path))
        except (OSError, ValueError) as err:
            print(f"cannot read {path}: {err}", file=sys.stderr)
            return 2
    report = audit(pages, partial)
    print(json.dumps(report, indent=2) if "--json" in argv else render(report))
    return 1 if report["withhold"] else 0


def self_test():
    """Invented data only. Returns 0 when every case behaves as written."""
    def row(appl, num, core, fy, amt, sub=None):
        return {"appl_id": appl, "project_num": num, "core_project_num": core,
                "fiscal_year": fy, "award_amount": amt, "subproject_id": sub}
    checks = []

    clean = [({"total": 3}, [row(1, "1R01XX000001-01", "R01XX000001", 2023, 100000),
                           row(2, "5R01XX000001-02", "R01XX000001", 2024, 110000),
                           row(3, "1R21XX000002-01", "R21XX000002", 2024, 50000)])]
    r = audit(clean)
    checks.append(("clean slice withholds nothing besides the newest-year note", not r["withhold"]))
    checks.append(("units distinguish rows from core awards", r["units"]["project_year_rows"] == 3 and r["units"]["distinct_core_awards"] == 2))

    nulls = [({"total": 2}, [row(1, "1R01XX000003-01", "R01XX000003", 2024, None),
                           row(2, "1R01XX000004-01", "R01XX000004", 2024, 80000)])]
    r = audit(nulls)
    checks.append(("a null amount stays unknown and out of the sum", r["amounts"]["rows_amount_unknown"] == 1 and r["amounts"]["sum_of_known_nominal_dollars"] == 80000.0))
    all_null = [({"total": 1}, [row(1, "1R01XX000005-01", "R01XX000005", 2024, None)])]
    checks.append(("all-null slice withholds dollars", "every dollar figure" in audit(all_null)["withhold"]))

    dup = [({"total": 2}, [row(1, "1R01XX000006-01", "R01XX000006", 2024, 1)]),
           ({"total": 2}, [row(1, "1R01XX000006-01", "R01XX000006", 2024, 1)])]
    checks.append(("a page read twice is caught", any("more than once" in f for f in audit(dup)["findings"])))

    short = [({"total": 5}, [row(1, "1R01XX000007-01", "R01XX000007", 2024, 1)])]
    checks.append(("incomplete slice is caught", any("incomplete" in f for f in audit(short)["findings"])))

    multi = [({"total": 3}, [row(1, "5P01XX000008-03", "P01XX000008", 2024, 300000),
                           row(2, "5P01XX000008-03", "P01XX000008", 2024, 200000, sub=1),
                           row(3, "5P01XX000008-03", "P01XX000008", 2024, 100000, sub=2)])]
    r = audit(multi)
    checks.append(("components that add up to the parent are flagged as double counting", r["multi_component"][0]["verdict"].startswith("components add up") and not r["withhold"]))
    bad = [({"total": 3}, [row(1, "5P01XX000009-03", "P01XX000009", 2024, 300000),
                         row(2, "5P01XX000009-03", "P01XX000009", 2024, 200000, sub=1),
                         row(3, "5P01XX000009-03", "P01XX000009", 2024, 50000, sub=2)])]
    checks.append(("components that do not add up withhold a unique-award total", bool(audit(bad)["withhold"])))
    orphan = [({"total": 1}, [row(1, "5P01XX000010-03", "P01XX000010", 2024, 5000, sub=1)])]
    checks.append(("components with no parent withhold a total", bool(audit(orphan)["withhold"])))

    partial = audit(clean, partial_fy=2024)
    checks.append(("a named partial year is excluded from comparison", "excluded_from_comparison" in partial["by_fiscal_year"]["2024"]))
    pascal = [({"total": 1}, [{"ApplId": 9, "ProjectNum": "1R01XX000011-01", "CoreProjectNum": "R01XX000011", "FiscalYear": 2023, "AwardAmount": 10}])]
    checks.append(("PascalCase field names are read", audit(pascal)["units"]["distinct_core_awards"] == 1))

    failed = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(("ok   " if ok else "FAIL ") + name)
    print(f"{len(checks) - len(failed)} of {len(checks)} cases pass")
    return 1 if failed else 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(self_test())
    sys.exit(run(sys.argv[1:]))

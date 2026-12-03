#!/usr/bin/env python3
"""Check the arithmetic of a PRISMA 2020 flow and draw it as text or Mermaid.

Input is one JSON file of counts. It holds numbers and short labels only; a path or
URL inside it is never opened. This script checks arithmetic and nothing else: it
cannot tell whether the counts match your screening files, so run it beside
screening_audit.py and the reconciliation script in the pipeline guide.

Counts (all non-negative integers):
  records_identified, duplicates_removed, records_removed_other (optional),
  records_screened, records_excluded, reports_sought, reports_not_retrieved,
  reports_assessed, reports_excluded, reports_included, studies_included
Optional breakdowns, each a list of {"label": str, "count": int}:
  records_by_source          must sum to records_identified
  reports_excluded_reasons   must sum to reports_excluded (one primary reason per report)

    python3 prisma_flow_check.py counts.json [--format text|mermaid] [--output FILE] [--overwrite]
"""
import argparse
import json
import re
import sys

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _safe import emit

REQUIRED = ["records_identified", "duplicates_removed", "records_screened", "records_excluded",
            "reports_sought", "reports_not_retrieved", "reports_assessed", "reports_excluded",
            "reports_included", "studies_included"]
OPTIONAL = ["records_removed_other"]


def _label(text):
    cleaned = re.sub(r"[^A-Za-z0-9 ,.()/+-]", " ", str(text))
    return re.sub(r"\s+", " ", cleaned).strip()[:60] or "unlabelled"


def check(data):
    problems = []
    for key in REQUIRED:
        v = data.get(key)
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            problems.append(f"{key} must be a non-negative integer")
    for key in OPTIONAL:
        if key in data and (not isinstance(data[key], int) or isinstance(data[key], bool) or data[key] < 0):
            problems.append(f"{key} must be a non-negative integer")
    if problems:
        return problems
    g = lambda k: data.get(k, 0)
    if g("records_identified") - g("duplicates_removed") - g("records_removed_other") != g("records_screened"):
        problems.append("records_identified minus duplicates and other removals must equal records_screened")
    if g("records_screened") != g("records_excluded") + g("reports_sought"):
        problems.append("records_screened must equal records_excluded plus reports_sought")
    if g("reports_sought") - g("reports_not_retrieved") != g("reports_assessed"):
        problems.append("reports_sought minus reports_not_retrieved must equal reports_assessed")
    if g("reports_assessed") != g("reports_excluded") + g("reports_included"):
        problems.append("reports_assessed must equal reports_excluded plus reports_included")
    if g("studies_included") > g("reports_included"):
        problems.append("studies_included cannot exceed reports_included")
    if g("reports_included") > 0 and g("studies_included") == 0:
        problems.append("reports are included but no study is")
    for key, total_key in (("records_by_source", "records_identified"), ("reports_excluded_reasons", "reports_excluded")):
        if key in data:
            items = data[key]
            if not isinstance(items, list) or not all(isinstance(i, dict) and isinstance(i.get("count"), int)
                                                       and not isinstance(i.get("count"), bool) and i["count"] >= 0 for i in items):
                problems.append(f"{key} must be a list of {{label, count}} with non-negative integer counts")
            elif sum(i["count"] for i in items) != g(total_key):
                problems.append(f"{key} sums to {sum(i['count'] for i in items)} but {total_key} is {g(total_key)}")
    return problems


def render_text(d):
    lines = [f"Identification: {d['records_identified']} records identified; {d['duplicates_removed']} duplicates removed"
             + (f"; {d['records_removed_other']} removed for other reasons" if d.get("records_removed_other") else ""),
             f"Screening: {d['records_screened']} records screened; {d['records_excluded']} excluded",
             f"Retrieval: {d['reports_sought']} reports sought; {d['reports_not_retrieved']} not retrieved",
             f"Eligibility: {d['reports_assessed']} reports assessed; {d['reports_excluded']} excluded"]
    for item in d.get("reports_excluded_reasons", []):
        lines.append(f"    {_label(item.get('label'))}: {item['count']}")
    lines.append(f"Included: {d['studies_included']} studies in {d['reports_included']} reports")
    return "\n".join(lines) + "\n"


def render_mermaid(d):
    reasons = "".join(f"<br/>{_label(i.get('label'))}: {i['count']}" for i in d.get("reports_excluded_reasons", []))
    other = d.get("records_removed_other", 0)
    other_removals = f'  A --> A3["Records removed for other reasons (n = {other})"]\n' if other else ""
    return ("flowchart TD\n"
            f'  A["Records identified (n = {d["records_identified"]})"] --> B["Records screened (n = {d["records_screened"]})"]\n'
            f'  A --> A2["Duplicates removed (n = {d["duplicates_removed"]})"]\n'
            f'{other_removals}'
            f'  B --> C["Reports sought (n = {d["reports_sought"]})"]\n'
            f'  B --> B2["Records excluded (n = {d["records_excluded"]})"]\n'
            f'  C --> D["Reports assessed (n = {d["reports_assessed"]})"]\n'
            f'  C --> C2["Reports not retrieved (n = {d["reports_not_retrieved"]})"]\n'
            f'  D --> E["Studies included (n = {d["studies_included"]}; reports n = {d["reports_included"]})"]\n'
            f'  D --> D2["Reports excluded (n = {d["reports_excluded"]}){reasons}"]\n')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("counts")
    ap.add_argument("--format", choices=("text", "mermaid"), default="text")
    ap.add_argument("--output")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args(argv)
    try:
        with open(args.counts, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        print("could not read the counts file as JSON", file=sys.stderr)
        return 2
    if not isinstance(data, dict):
        print("the counts file must hold one JSON object", file=sys.stderr)
        return 2
    problems = check(data)
    if problems:
        for p in problems:
            print("FAIL: " + p, file=sys.stderr)
        return 1
    print("PASS: the flow identities hold", file=sys.stderr)
    emit(render_text(data) if args.format == "text" else render_mermaid(data), args.output, args.overwrite)
    return 0


if __name__ == "__main__":
    sys.exit(main())

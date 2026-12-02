#!/usr/bin/env python3
"""Check an LLM-assisted cluster label table against its evidence cards and closed vocabulary.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0. Standard library only, no network, writes only --out and refuses to
overwrite it.

Inputs:
  --cards    JSON: {cluster_id: {"n_cells": int, "top_markers": [gene, ...],
             "reference_label": optional string}}
  --labels   CSV with columns cluster, lineage, label, ontology_id, markers_cited,
             contradicting_markers, confidence (markers separated by semicolons)
  --allowed  JSON: {lineage: [subtype, ...]}. Every lineage list should also be allowed as a
             label by itself ("keep the lineage label"). Include "unassigned",
             "possible doublet" and "low quality" as lineages with an empty list.

Failures: a cluster with no row or two rows; a lineage that is not in the allowed list; a label
that is neither the lineage nor one of its allowed subtypes (exact match, never substring); a
cited marker that is not in that cluster's top markers; a row with no cited markers unless its
lineage is unassigned, possible doublet or low quality; a missing ontology_id on a label that is
not one of those three. Disagreements with the reference label are listed and are not failures.
Exit status: 0 pass, 1 failed, 2 usage or input error.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

NO_CALL = {"unassigned", "possible doublet", "low quality"}


def split(v):
    return [x.strip() for x in (v or "").split(";") if x.strip()]


def check(cards, rows, allowed):
    fails, disagree = [], []
    by = {}
    for r in rows:
        by.setdefault(str(r.get("cluster", "")).strip(), []).append(r)
    for c in cards:
        n = len(by.get(str(c), []))
        if n != 1:
            fails.append(f"cluster {c} has {n} rows, expected exactly 1")
    for c in by:
        if c not in {str(k) for k in cards}:
            fails.append(f"row for cluster {c}, which has no evidence card")
    for c, rs in by.items():
        for r in rs:
            lin, lab = (r.get("lineage") or "").strip(), (r.get("label") or "").strip()
            if lin not in allowed:
                fails.append(f"cluster {c}: lineage '{lin}' is not in the allowed list")
                continue
            if lab != lin and lab not in allowed[lin]:
                fails.append(f"cluster {c}: label '{lab}' is not '{lin}' or one of its allowed subtypes")
            card = cards.get(c)
            cited = split(r.get("markers_cited"))
            if lin not in NO_CALL:
                if not cited:
                    fails.append(f"cluster {c}: no markers cited for '{lab}'")
                if not (r.get("ontology_id") or "").strip():
                    fails.append(f"cluster {c}: no ontology_id for '{lab}'")
            have = {m.upper() for m in (card or {}).get("top_markers", [])}
            for m in cited:
                if m.upper() not in have:
                    fails.append(f"cluster {c}: cited marker {m} is not in the cluster's top markers (invented support)")
            ref = (card or {}).get("reference_label")
            if ref and ref != lab:
                disagree.append({"cluster": c, "label": lab, "reference_label": ref})
    return {"clusters": len(cards), "failures": fails, "disagreements_with_reference": disagree, "passed": not fails}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cards", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--allowed", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        if a.out and Path(a.out).exists():
            print(f"refusing to overwrite {a.out}", file=sys.stderr)
            return 2
        cards = {str(k): v for k, v in json.loads(Path(a.cards).read_text(encoding="utf-8")).items()}
        allowed = json.loads(Path(a.allowed).read_text(encoding="utf-8"))
        with open(a.labels, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    except (OSError, ValueError) as e:
        print(f"cannot read input: {e}", file=sys.stderr)
        return 2
    if not isinstance(allowed, dict) or not all(isinstance(v, list) for v in allowed.values()):
        print("--allowed must map each lineage to a list of subtypes", file=sys.stderr)
        return 2
    res = check(cards, rows, allowed)
    text = json.dumps(res, indent=2)
    if a.out:
        with open(a.out, "x", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

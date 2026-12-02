#!/usr/bin/env python3
"""Audit a gene panel table before it is saved or sent to a vendor designer.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0. Reads one CSV, uses no network, writes only --out and refuses to overwrite it.

Checks (each is a failure when it does not hold):
  size          exactly --n rows
  duplicates    no gene symbol twice, compared without regard to letter case
  categories    every category has at least --min-per-category genes, and every name in
                --require-categories appears
  reason        a reason may name a source (reference, panglao, cellmarker, cellguide, pubmed,
                literature (src_pubmed), canonical) only when the matching src_<name> column is 1 for that row,
                and may say validated or expression-validated only when validated_expression is 1
  reason-empty  every row has a non-empty reason
A source word within four words after not, never, no, without, absent or missing is read as
a statement that the source lacked the gene and is not counted. Any use of the word validated
fails unless validated_expression is 1, so write "awaiting expression check" for an open check.
This is a screen for invented provenance, not a proof; a reviewer still reads the reasons.
Exit status: 0 pass, 1 audit failed, 2 usage or input error.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

SOURCE_WORDS = {
    "reference": ("reference", "census"),
    "panglao": ("panglao", "panglaodb"),
    "cellmarker": ("cellmarker",),
    "cellguide": ("cellguide",),
    "pubmed": ("pubmed", "pmid", "literature"),
    "canonical": ("canonical",),
}
VALIDATION_WORDS = re.compile(r"\b(validated|expression[- ]validated|confirmed in tissue)\b", re.I)
NEGATION = re.compile(r"^(not|never|no|without|absent|missing)$", re.I)


def truthy(v):
    return str(v).strip().lower() in {"1", "true", "yes", "y"}


def mentions(reason, words):
    low = reason.lower()
    for w in words:
        for m in re.finditer(r"\b" + re.escape(w) + r"\b", low):
            before = re.findall(r"[a-z]+", low[: m.start()])[-4:]
            if not any(NEGATION.match(t) for t in before):
                return True
    return False


def audit(rows, n, min_per_category, required):
    failures = []
    if len(rows) != n:
        failures.append({"check": "size", "detail": f"{len(rows)} genes, expected exactly {n}"})
    seen = {}
    for i, r in enumerate(rows, start=2):
        g = (r.get("gene") or "").strip()
        if not g:
            failures.append({"check": "duplicates", "detail": f"line {i} has no gene symbol"})
            continue
        k = g.upper()
        if k in seen:
            failures.append({"check": "duplicates", "detail": f"{g} on line {i} repeats line {seen[k]}"})
        seen[k] = i
    cats = {}
    for r in rows:
        c = (r.get("category") or "").strip()
        cats[c] = cats.get(c, 0) + 1
    for c, k in sorted(cats.items()):
        if not c:
            failures.append({"check": "categories", "detail": f"{k} genes have no category"})
        elif k < min_per_category:
            failures.append({"check": "categories", "detail": f"category {c} has {k} genes, needs {min_per_category}"})
    for c in required:
        if c not in cats:
            failures.append({"check": "categories", "detail": f"required category {c} has no gene"})
    for i, r in enumerate(rows, start=2):
        g = (r.get("gene") or "").strip()
        reason = (r.get("reason") or "").strip()
        if not reason:
            failures.append({"check": "reason-empty", "detail": f"{g} (line {i}) has no reason"})
            continue
        for src, words in SOURCE_WORDS.items():
            col = "src_" + src
            if mentions(reason, words) and not truthy(r.get(col, "")):
                failures.append({"check": "reason", "detail": f"{g} (line {i}): the reason names {src} but {col} is not 1"})
        if VALIDATION_WORDS.search(reason) and not truthy(r.get("validated_expression", "")):
            failures.append({"check": "reason", "detail": f"{g} (line {i}): the reason claims validation but validated_expression is not 1"})
    return {"genes": len(rows), "categories": cats, "failures": failures, "passed": not failures}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--panel", required=True)
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--min-per-category", type=int, default=2)
    ap.add_argument("--require-categories", help="text file, one category per line")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        with open(a.panel, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        required = []
        if a.require_categories:
            required = [x.strip() for x in Path(a.require_categories).read_text(encoding="utf-8").splitlines() if x.strip()]
        if a.out and Path(a.out).exists():
            print(f"refusing to overwrite {a.out}", file=sys.stderr)
            return 2
    except OSError as e:
        print(f"cannot read input: {e}", file=sys.stderr)
        return 2
    if not rows or "gene" not in rows[0]:
        print("the panel needs a header with a gene column and at least one row", file=sys.stderr)
        return 2
    res = audit(rows, a.n, a.min_per_category, required)
    text = json.dumps(res, indent=2)
    if a.out:
        with open(a.out, "x", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())

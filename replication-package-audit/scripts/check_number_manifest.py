#!/usr/bin/env python3
"""Check a paper-to-output number manifest. Standard library only.

  python3 -I check_number_manifest.py manifest.csv --root <package root> [--json]

Columns (see references/number-manifest.md): id, where, paper_value, kind
(count|estimate|pct), output_file, key_column, key, column, pattern, scale,
extra_tol, note. For each row the output cell is read and compared with the
printed value: a count must be equal; an estimate or percent must be what the
output rounds to at the printed precision, plus extra_tol. Reads files under the
root only, follows no symlinks, executes nothing.

Exit 0 all pass, 1 any FAIL, 2 any UNRESOLVED (and no FAIL) or bad input.
"""
import argparse
import csv
import json
import os
import re
import sys
from decimal import Decimal, InvalidOperation

MAX_BYTES = 20_000_000


def parse_printed(s):
    """Return the printed value with its original precision, or None."""
    t = str(s).strip().replace(",", "").replace("−", "-").rstrip("%").strip()
    if not re.fullmatch(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", t):
        return None
    return to_decimal(t)


def to_decimal(s):
    t = str(s).strip().replace(",", "").replace("−", "-")
    try:
        value = Decimal(t)
    except InvalidOperation:
        return None
    return value if value.is_finite() else None


def safe_path(root, rel):
    if os.path.isabs(rel):
        return None
    p = os.path.join(root, rel)
    parts = os.path.normpath(rel).split(os.sep)
    cur = root
    for part in parts:
        cur = os.path.join(cur, part)
        if os.path.islink(cur):
            return None
    rp = os.path.realpath(p)
    if not (rp == root or rp.startswith(root + os.sep)) or not os.path.isfile(rp):
        return None
    return rp


def read_text(p):
    if os.path.getsize(p) > MAX_BYTES:
        return None
    with open(p, "rb") as f:
        return f.read().decode("utf-8-sig", "replace")


def read_cell(row, root):
    rp = safe_path(root, row["output_file"].strip())
    if rp is None:
        return None, "output file missing, outside the root or a symlink"
    text = read_text(rp)
    if text is None:
        return None, "output file too large"
    pat = (row.get("pattern") or "").strip()
    if pat:
        try:
            m = re.search(pat, text)
        except re.error as e:
            return None, "bad pattern: %s" % e
        if not m or not m.groups():
            return None, "pattern matched nothing (it needs one capture group)"
        return m.group(1), None
    delim = "\t" if rp.lower().endswith((".tsv", ".tab")) else ","
    rows = list(csv.DictReader(text.splitlines(), delimiter=delim))
    col = (row.get("column") or "").strip()
    if not rows or col not in rows[0]:
        return None, "column %r not found" % col
    kc, k = (row.get("key_column") or "").strip(), (row.get("key") or "").strip()
    if kc:
        if kc not in rows[0]:
            return None, "key column %r not found" % kc
        hits = [r for r in rows if (r.get(kc) or "").strip() == k]
        if len(hits) != 1:
            return None, "key %r matched %d rows" % (k, len(hits))
        return hits[0][col], None
    if len(rows) != 1:
        return None, "no key given and the file has %d rows" % len(rows)
    return rows[0][col], None


def check_row(row, root):
    printed = parse_printed(row.get("paper_value", ""))
    if printed is None:
        return "UNRESOLVED", "paper_value is not a number"
    cell, err = read_cell(row, root)
    if err:
        return "UNRESOLVED", err
    ov = to_decimal(cell)
    if ov is None:
        return "UNRESOLVED", "output cell is not a number"
    scale = (row.get("scale") or "").strip()
    if scale:
        s = to_decimal(scale)
        if s is None:
            return "UNRESOLVED", "scale is not a number"
        ov = ov * s
    kind = (row.get("kind") or "estimate").strip().lower()
    if kind == "count":
        if ov == printed and ov == ov.to_integral_value():
            return "PASS", "equal"
        return "FAIL", "paper %s, output %s" % (printed, ov)
    if kind not in ("estimate", "pct"):
        return "UNRESOLVED", "kind must be count, estimate or pct"
    extra_text = (row.get("extra_tol") or "").strip()
    extra = to_decimal(extra_text or "0")
    if extra is None or extra < 0:
        return "UNRESOLVED", "extra_tol must be a finite non-negative number"
    half_unit = Decimal(5).scaleb(printed.as_tuple().exponent - 1)
    tolerance = half_unit + extra
    diff = abs(ov - printed)
    status = "PASS" if diff <= tolerance else "FAIL"
    return status, "paper %s, output %s (diff %s, rounding allows %s)" % (printed, ov, diff, tolerance)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check a paper-to-output number manifest.")
    ap.add_argument("manifest")
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    root = os.path.realpath(a.root)
    try:
        with open(a.manifest, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    except (OSError, UnicodeDecodeError) as e:
        print("cannot read manifest: %s" % e, file=sys.stderr)
        return 2
    need = {"id", "paper_value", "output_file"}
    if not rows or not need <= set(rows[0]):
        print("manifest needs columns: id, paper_value, output_file (and the rest from the reference)", file=sys.stderr)
        return 2
    out = []
    for r in rows:
        st, why = check_row(r, root)
        out.append({"id": r.get("id"), "status": st, "detail": why})
    counts = {k: sum(1 for o in out if o["status"] == k) for k in ("PASS", "FAIL", "UNRESOLVED")}
    if a.json:
        print(json.dumps({"counts": counts, "rows": out}, indent=1))
    else:
        for o in out:
            if o["status"] != "PASS":
                print("%-10s %s: %s" % (o["status"], o["id"], o["detail"]))
        print("%d checked: %d pass, %d fail, %d unresolved" % (len(out), counts["PASS"], counts["FAIL"], counts["UNRESOLVED"]))
    return 1 if counts["FAIL"] else (2 if counts["UNRESOLVED"] else 0)


if __name__ == "__main__":
    sys.exit(main())

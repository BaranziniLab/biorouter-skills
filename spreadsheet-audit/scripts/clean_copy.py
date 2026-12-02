#!/usr/bin/env python3
"""Plan and apply a data clean-up on one sheet of an .xlsx workbook, into a NEW workbook.

  python3 clean_copy.py plan  book.xlsx --root DIR --sheet 1 [--range A1:F200] [--no-header]
  python3 clean_copy.py apply book.xlsx --root DIR --sheet 1 --out cleaned.xlsx
          --fix whitespace,nonprinting,mojibake,casing,number-text,dates [--date-order ymd|dmy|mdy]
          [--dedupe] [--allow-values]

plan writes nothing and prints counts by column and issue, never a value.
apply never changes the source and never inserts or deletes a row or column in it. It
builds a new workbook with the cleaned table (typed values, no formulas), a list of the
changes by address, a list of the dropped duplicate rows, and a list of what was not
carried over. It then re-reads the new file and refuses it if it holds a formula or an
error cell, or if its row count differs from the plan. Original values are changed only
in the copy, and only for the fixes named in --fix.

Exit codes: 0 done; 2 refused or unreadable; 3 the source changed or the new file failed
its check (the new file is removed).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _xlsx_read import (  # noqa: E402
    DEFAULT_MAX_CELLS, DEFAULT_MAX_FILE, ERROR_CODES, MIB, Package, Refusal, Workbook,
    addr, col_letters, file_sha256, parse_range, read_sheet, safe, serial_to_iso,
)
from _xlsx_write import write_xlsx  # noqa: E402

FIXES = ("whitespace", "nonprinting", "mojibake", "casing", "number-text", "dates")
MAX_LISTED = 25
_MOJI = re.compile("Ã[\u0080-¿]|â€|Â[\u0080-¿]")
_NUM = re.compile(r"^[-+]?\$?\s*(\d{1,3}(,\d{3})+|\d+)(\.\d+)?$")
_PCT = re.compile(r"^[-+]?\d+(\.\d+)?\s*%$")
_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_SLASH = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$")
_MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_NAMED1 = re.compile(r"^([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})$")
_NAMED2 = re.compile(r"^(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})$")


def load_table(wb, sheet, rng, header, max_cells):
    sr = read_sheet(wb, sheet, max_cells=max_cells)
    if sr is None:
        raise Refusal("that sheet is not a worksheet")
    r1, c1, r2, c2 = rng if rng else (1, 1, max(sr.max_row, 1), max(sr.max_col, 1))
    ds = wb.date_styles()
    cells = {}
    formulas = 0
    for c in sr.cells:
        if r1 <= c.row <= r2 and c1 <= c.col <= c2:
            if c.f is not None:
                formulas += 1
            if c.v is None:
                continue
            if c.t == "e":
                v = ("e", c.v)
            elif c.t == "b":
                v = ("s", "TRUE" if c.v in ("1", "true") else "FALSE")
            elif c.t == "n":
                try:
                    num = float(c.v)
                except ValueError:
                    continue
                if c.style in ds:
                    iso = serial_to_iso(num, wb.date1904)
                    v = ("d", iso) if iso else ("n", num)
                else:
                    v = ("n", int(num) if num == int(num) and abs(num) < 1e15 else num)
            else:
                v = ("s", c.v)
            cells[(c.row, c.col)] = v
    first = r1 + (1 if header else 0)
    cols = list(range(c1, c2 + 1))
    rows = [(r, [cells.get((r, c)) for c in cols]) for r in range(first, r2 + 1)]
    head = [cells.get((r1, c)) for c in cols] if header else None
    return {"r1": r1, "c1": c1, "r2": r2, "c2": c2, "cols": cols, "rows": rows, "head": head,
            "formulas": formulas, "hidden_rows": len([r for r in sr.hidden_rows if r1 <= r <= r2]),
            "cells": len(sr.cells)}


def date_kind(s):
    if _ISO.match(s):
        return "iso"
    if _SLASH.match(s):
        return "numeric-slash"
    if _NAMED1.match(s) or _NAMED2.match(s):
        return "month-name"
    return None


def to_iso(s, order):
    m = _ISO.match(s)
    if m:
        y, mo, d = map(int, m.groups())
    elif _SLASH.match(s):
        a, b, y = map(int, _SLASH.match(s).groups())
        if order == "dmy":
            d, mo = a, b
        elif order == "mdy":
            mo, d = a, b
        else:
            return None
    elif _NAMED1.match(s):
        mn, d, y = _NAMED1.match(s).groups()
        mo = _MONTHS.get(mn[:3].lower())
        d, y = int(d), int(y)
    elif _NAMED2.match(s):
        d, mn, y = _NAMED2.match(s).groups()
        mo = _MONTHS.get(mn[:3].lower())
        d, y = int(d), int(y)
    else:
        return None
    if not mo or not (1 <= mo <= 12) or not (1 <= d <= 31) or not (1000 <= y <= 9999):
        return None
    days = [31, 29 if (y % 4 == 0 and (y % 100 or y % 400 == 0)) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if d > days[mo - 1]:
        return None
    return "%04d-%02d-%02d" % (y, mo, d)


def fix_text(s, fixes):
    """Apply the whitespace, nonprinting and mojibake fixes to one string."""
    t = s
    if "mojibake" in fixes and _MOJI.search(t):
        try:
            t2 = t.encode("cp1252").decode("utf-8")
            t = t2
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    if "nonprinting" in fixes:
        t = t.replace(" ", " ")
        t = "".join(ch for ch in t if ch in "\t\n" or unicodedata.category(ch)[0] != "C")
    if "whitespace" in fixes:
        t = re.sub(r"[ \t]+", " ", t).strip()
    return t


def number_from_text(s):
    t = s.strip()
    if not _NUM.match(t):
        return None
    digits = re.sub(r"[^0-9]", "", t)
    if len(digits) > 15:
        return None
    body = t.replace("$", "").replace(",", "").replace(" ", "")
    if re.match(r"^[-+]?0\d", body) and "." not in body:
        return None  # leading zero: an identifier, not a number
    return float(body) if "." in body else int(body)


def profile(tab):
    """Counts by column and issue, with capped address lists. No value is kept."""
    issues = []
    ncols = len(tab["cols"])
    for j in range(ncols):
        col = tab["cols"][j]
        letter = col_letters(col)
        vals = [(r, row[j]) for r, row in tab["rows"]]
        filled = [(r, v) for r, v in vals if v is not None]
        counts = defaultdict(list)
        types = Counter(v[0] if v[0] != "d" else "d" for _, v in filled)
        strs = [(r, v[1]) for r, v in filled if v[0] == "s"]
        for r, s in strs:
            if s != s.strip() or "  " in s:
                counts["whitespace"].append(r)
            if any(unicodedata.category(ch)[0] == "C" and ch not in "\t\n" for ch in s) or " " in s:
                counts["nonprinting"].append(r)
            if _MOJI.search(s):
                counts["mojibake"].append(r)
            t = s.strip()
            if _NUM.match(t):
                if number_from_text(s) is not None:
                    counts["number-text"].append(r)
                else:
                    counts["identifier-like (never converted)"].append(r)
            elif _PCT.match(t):
                counts["percent-text (needs a decision)"].append(r)
        for r, v in filled:
            if v[0] == "e":
                counts["error value"].append(r)
        # casing variants
        groups = defaultdict(Counter)
        for r, s in strs:
            groups[s.strip().casefold()][s.strip()] += 1
        if 0 < len(groups) <= 50:
            for cf, variants in groups.items():
                if len(variants) > 1:
                    top = variants.most_common(1)[0][0]
                    for r, s in strs:
                        if s.strip().casefold() == cf and s.strip() != top:
                            counts["casing"].append(r)
        # dates
        kinds = Counter()
        for r, s in strs:
            k = date_kind(s.strip())
            if k:
                kinds[k] += 1
        nd = types.get("d", 0)
        if nd:
            kinds["date-cell"] = nd
        if len(kinds) > 1:
            for r, s in strs:
                if date_kind(s.strip()):
                    counts["dates"].append(r)
        elif kinds.get("numeric-slash"):
            counts["dates (day or month first is ambiguous)"] = [r for r, s in strs if date_kind(s.strip())]
        # mixed types
        kinds_t = Counter(("text" if t == "s" else "number" if t == "n" else "date" if t == "d" else t) for t in types.elements())
        if len(kinds_t) > 1 and filled:
            major, mc = kinds_t.most_common(1)[0]
            minority = len(filled) - mc
            if mc / len(filled) >= 0.9:
                counts["mixed types (%d minority cells)" % minority] = [r for r, v in filled if ("text" if v[0] == "s" else "number" if v[0] == "n" else "date" if v[0] == "d" else v[0]) != major]
        # blanks
        if filled and len(filled) / max(len(vals), 1) >= 0.8 and len(filled) < len(vals):
            counts["blank cells in a mostly filled column"] = [r for r, v in vals if v is None]
        for k, rows in counts.items():
            issues.append({"column": letter, "issue": k, "count": len(rows), "rows": rows[:MAX_LISTED]})
    return issues


def cell_value(v, fixes, order, casing_map, col):
    """Return (cleaned value, [change categories]). v is ('s'|'n'|'d'|'e', value) or None."""
    if v is None:
        return None, []
    kind, val = v
    if kind == "e":
        return None, ["error value not carried"]
    if kind in ("n", "d"):
        return val, []
    changes = []
    s = fix_text(val, fixes)
    if s != val:
        for f in ("mojibake", "nonprinting", "whitespace"):
            if f in fixes:
                changes.append("text clean-up")
                break
    if "casing" in fixes and col is not None:
        m = casing_map.get(col, {}).get(s.strip().casefold())
        if m is not None and m != s.strip():
            s = m
            changes.append("casing")
    if "number-text" in fixes:
        n = number_from_text(s)
        if n is not None:
            return n, changes + ["number stored as text"]
    if "dates" in fixes and order:
        iso = to_iso(s.strip(), order)
        if iso and iso != s:
            return iso, changes + ["date standardised"]
    return s, changes


def build_casing(tab):
    out = {}
    for j in range(len(tab["cols"])):
        strs = [v[1].strip() for _, row in tab["rows"] for v in [row[j]] if v is not None and v[0] == "s"]
        groups = defaultdict(Counter)
        for s in strs:
            groups[s.casefold()][s] += 1
        if 0 < len(groups) <= 50:
            out[j] = {cf: variants.most_common(1)[0][0] for cf, variants in groups.items() if len(variants) > 1}
    return out


def apply_fixes(tab, fixes, order, dedupe):
    casing = build_casing(tab) if "casing" in fixes else {}
    cleaned = []
    changes = []
    seen = {}
    dropped = []
    for r, row in tab["rows"]:
        new = []
        for j, v in enumerate(row):
            val, ch = cell_value(v, fixes, order, casing, j)
            new.append(val)
            for c in ch:
                changes.append((addr(r, tab["cols"][j]), col_letters(tab["cols"][j]), c, v, val))
        if dedupe and any(x is not None for x in new):
            key = tuple(new)
            if key in seen:
                dropped.append((r, seen[key]))
                continue
            seen[key] = r
        cleaned.append((r, new))
    return cleaned, changes, dropped


def head_values(tab):
    if tab["head"] is None:
        return [col_letters(c) for c in tab["cols"]]
    return [(h[1] if h and h[0] in ("s", "n", "d") else None) for h in tab["head"]]


NOT_CARRIED = [
    "Formulas: the clean table holds each formula's stored result as a value.",
    "Number formats, fonts, fills, column widths, merged cells and freeze panes.",
    "Data validation, conditional formatting, charts, images, drawings and comments.",
    "Defined names, external links, data connections, pivot tables and macros.",
    "Other sheets of the source workbook, hidden sheets included.",
    "Error values: the cell is left blank and listed in Changes.",
    "Dates that carried a date format are written as ISO text (YYYY-MM-DD).",
]


def run_apply(args, wb, sheet, tab, pkg):
    fixes = [f for f in (args.fix or "").split(",") if f]
    for f in fixes:
        if f not in FIXES:
            raise Refusal("unknown fix: " + safe(f))
    if "dates" in fixes and args.date_order not in ("ymd", "dmy", "mdy"):
        raise Refusal("--fix dates needs --date-order ymd, dmy or mdy, stated by the person")
    root = os.path.realpath(args.root)
    dest = os.path.realpath(args.out)
    if not dest.startswith(root + os.sep) or dest == pkg.path or not dest.endswith(".xlsx"):
        raise Refusal("--out must be a new .xlsx file inside --root, never the source")
    if os.path.exists(dest):
        raise Refusal("--out already exists; choose a new name")
    cleaned, changes, dropped = apply_fixes(tab, fixes, args.date_order, args.dedupe)
    head = head_values(tab)
    cleaned_rows = [head] + [row for _, row in cleaned]
    change_rows = [["Source cell", "Column", "Change", "Before", "After"]]
    for a, col, cat, before, after in changes:
        if args.allow_values:
            change_rows.append([a, col, cat, "" if before is None else str(before[1]), "" if after is None else str(after)])
        else:
            change_rows.append([a, col, cat, "not shown", "not shown"])
    drop_rows = [["Dropped source row", "Same as source row"]] + [[a, b] for a, b in dropped]
    readme = [["What this workbook is"],
              ["A cleaned copy of one sheet. The source workbook was not changed."],
              ["Fixes applied: " + (", ".join(fixes) or "none") + ("; duplicates dropped" if args.dedupe else "")],
              ["Source rows read: %d. Rows kept: %d. Rows dropped as duplicates: %d." % (len(tab["rows"]), len(cleaned), len(dropped))],
              ["Not carried over:"]] + [[x] for x in NOT_CARRIED]
    tmp = dest + ".partial"
    try:
        write_xlsx(tmp, [("Cleaned", cleaned_rows), ("Changes", change_rows), ("Dropped rows", drop_rows), ("Read me", readme)])
        verify_copy(tmp, args.root, len(cleaned) + 1)
        os.rename(tmp, dest)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    return {"fixes": fixes, "dedupe": bool(args.dedupe), "rows_read": len(tab["rows"]), "rows_kept": len(cleaned),
            "rows_dropped": len(dropped), "changes": len(changes), "not_carried": NOT_CARRIED,
            "formulas_turned_to_values": tab["formulas"]}


class CopyCheckFailed(Exception):
    pass


def verify_copy(path, root, expect_rows):
    p = Package(path, root)
    try:
        wb = Workbook(p)
        for s in wb.sheets:
            sr = read_sheet(wb, s)
            if any(c.f is not None for c in sr.cells):
                raise CopyCheckFailed("the new workbook holds a formula")
            if any(c.t == "e" for c in sr.cells):
                raise CopyCheckFailed("the new workbook holds an error cell")
        first = read_sheet(wb, wb.sheets[0])
        if first.max_row > expect_rows:
            raise CopyCheckFailed("the new workbook has more rows than planned")
    finally:
        p.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Plan or apply a clean-up into a new workbook.")
    ap.add_argument("mode", choices=["plan", "apply"])
    ap.add_argument("file")
    ap.add_argument("--root", default=os.getcwd())
    ap.add_argument("--sheet", type=int, required=True)
    ap.add_argument("--range")
    ap.add_argument("--no-header", action="store_true")
    ap.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_FILE // MIB)
    ap.add_argument("--max-cells", type=int, default=DEFAULT_MAX_CELLS)
    ap.add_argument("--fix")
    ap.add_argument("--date-order")
    ap.add_argument("--dedupe", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--allow-values", action="store_true")
    ap.add_argument("--timeout", type=int, default=120)
    args = ap.parse_args(argv)
    try:
        import signal
        if args.timeout and hasattr(signal, "SIGALRM"):
            def _stop(*_a):
                raise Refusal("the clean-up ran past its %d second limit" % args.timeout)
            signal.signal(signal.SIGALRM, _stop)
            signal.alarm(args.timeout)
    except Exception:
        pass
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (3 * 1024 * MIB, 3 * 1024 * MIB))
    except Exception:
        pass
    try:
        if args.mode == "apply" and not args.out:
            raise Refusal("apply needs --out")
        before = file_sha256(os.path.realpath(args.file)) if os.path.isfile(args.file) else None
        pkg = Package(args.file, args.root, max_file=args.max_bytes * MIB)
        try:
            wb = Workbook(pkg)
            if not (1 <= args.sheet <= len(wb.sheets)):
                raise Refusal("--sheet must be between 1 and %d" % len(wb.sheets))
            sheet = wb.sheets[args.sheet - 1]
            rng = parse_range(args.range) if args.range else None
            tab = load_table(wb, sheet, rng, not args.no_header, args.max_cells)
            if args.mode == "plan":
                result = {"report_is_document_data": True, "sheet": args.sheet, "rows": len(tab["rows"]), "columns": len(tab["cols"]),
                          "formula_cells_in_range": tab["formulas"], "hidden_rows_in_range": tab["hidden_rows"],
                          "issues": profile(tab), "source_sha256": pkg.sha256}
                if len(tab["rows"]) and tab["formulas"]:
                    result["note"] = "The range holds formulas. A cleaned copy carries their stored results as values. Audit first and clean only table-shaped data."
            else:
                result = run_apply(args, wb, sheet, tab, pkg)
                result["source_sha256"] = pkg.sha256
        finally:
            pkg.close()
        after = file_sha256(os.path.realpath(args.file))
        result["source_unchanged"] = after == before == result["source_sha256"]
    except Refusal as e:
        print("NOT DONE: %s" % e, file=sys.stderr)
        return 2
    except CopyCheckFailed as e:
        print("NOT DONE: the new file failed its check (%s) and was removed" % e, file=sys.stderr)
        return 3
    except FileExistsError:
        print("NOT DONE: --out already exists", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=1))
    if not result["source_unchanged"]:
        print("FAIL: the source workbook changed during the run", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())

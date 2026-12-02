#!/usr/bin/env python3
"""Screen supplementary source data for repeated decimal patterns and for tables that disagree.

Two sweeps over .xlsx, .csv and .tsv files. Both report inconsistencies for a person to
check against the lab's records. Neither is a finding of fabrication or misconduct.

  decimals    Last-digits pattern sweep. Values are read as the text the file stores, so
              a trailing zero ("1.10") is kept. A signature is the last D digits. Under
              independent measurement every signature is about equally likely, so each
              signature's count is tested with an exact binomial tail, and the whole run
              is corrected with Holm.
  aggregate   The same quantity in two tables: columns that share a row label, whose sums
              differ by a small amount, with every row differing in the same direction.

Run with:
  uv run --with defusedxml==0.7.1 python3 -I source_data_sweep.py decimals data.xlsx
  python3 -I source_data_sweep.py decimals table.csv        (delimited text needs no extra package)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _safe_io as sio  # noqa: E402
from _units import header_unit  # noqa: E402

DECIMAL_RE = re.compile(r"^-?\d*\.(\d+)$")


def binom_tail(n: int, p: float, c: int) -> float:
    """P(X >= c) for X ~ Binomial(n, p), summed from the exact terms."""
    if c <= 0:
        return 1.0
    if c > n:
        return 0.0
    lp, lq = math.log(p), math.log1p(-p)
    total = 0.0
    for x in range(c, n + 1):
        term = math.exp(math.lgamma(n + 1) - math.lgamma(x + 1) - math.lgamma(n - x + 1) + x * lp + (n - x) * lq)
        total += term
        if term < 1e-18 * max(total, 1e-300) and x > c + 5:
            break
    return min(total, 1.0)


def holm(pvals: list[float], m: int) -> list[float]:
    """Holm-adjusted p for the given p-values taken from a family of m tests."""
    order = sorted(range(len(pvals)), key=lambda i: pvals[i])
    adj = [1.0] * len(pvals)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * pvals[i]))
        adj[i] = run
    return adj


def granular_denominator(values: list[str], decimals: int):
    """Smallest m in 2..12 such that nearly all values are within rounding of k/m (means of a few values)."""
    if len(values) < 10:
        return None
    tol = 0.5 * 10 ** (-decimals)
    for m in range(2, 13):
        hit = 0
        for t in values:
            v = abs(float(t))
            frac = v - math.floor(v)
            nearest = round(frac * m) / m
            if abs(frac - nearest) <= tol + 1e-12:
                hit += 1
        if hit / len(values) >= 0.95:
            return m
    return None


def sweep_decimals(files, digits, display, min_class, min_distinct, alpha, min_eligible, show):
    sheets = []
    for f in files:
        for name, cells in sio.read_tables(f):
            elig = []
            for r, c, txt, numeric in cells:
                if not numeric:
                    continue
                m = DECIMAL_RE.match(txt)
                if not m or len(m.group(1)) != display:
                    continue
                elig.append((sio.cell_name(r, c), txt))
            sheets.append((os.path.basename(f), name, elig))
    space = 10 ** digits
    candidates = []
    notes = []
    tests_100 = tests_90 = 0
    per_sheet = []
    for fname, sname, elig in sheets:
        n = len(elig)
        info = {"file": fname, "sheet": sname, "eligible": n}
        per_sheet.append(info)
        if n < min_eligible:
            info["skipped"] = f"fewer than {min_eligible} eligible values"
            continue
        gran = granular_denominator([t for _, t in elig], display)
        if gran:
            info["skipped"] = f"values sit on multiples of 1/{gran}: known false-positive source (means of a few whole numbers or a coarse scale)"
            notes.append(f"{fname} :: {sname}: {info['skipped']}")
            continue
        sig_cells = defaultdict(list)
        for coord, txt in elig:
            sig_cells[txt[-digits:]].append((coord, txt))
        zero_share = sum(1 for _, t in elig if t.endswith("0")) / n
        info["trailing_zero_share"] = round(zero_share, 3)
        dropped_zero = n >= 50 and zero_share < 0.02
        info["trailing_zeros_look_dropped"] = dropped_zero
        tests_100 += space
        tests_90 += (space - space // 10)
        for sig, cells in sig_cells.items():
            if len(cells) < min_class:
                continue
            distinct = len({t for _, t in cells})
            if distinct < min_distinct:
                continue
            p100 = binom_tail(n, 1 / space, len(cells))
            p90 = binom_tail(n, 1 / (space - space // 10), len(cells)) if dropped_zero and not sig.endswith("0") else p100
            candidates.append({"file": fname, "sheet": sname, "signature": sig, "count": len(cells), "distinct": distinct,
                               "eligible": n, "expected": n / space, "p100": p100, "p90": p90, "dropped_zero": dropped_zero,
                               "examples": cells[:show]})
    if candidates:
        adj100 = holm([c["p100"] for c in candidates], tests_100)
        adj90 = holm([c["p90"] for c in candidates], tests_90)
        for c, a, b in zip(candidates, adj100, adj90):
            c["p_holm"] = a
            c["p_holm_90"] = b if c["dropped_zero"] else None
            c["flag"] = a < alpha and (b < alpha if c["dropped_zero"] else True)
    return {"digits": digits, "display_decimals": display, "signature_space": space, "family_size": tests_100,
            "alpha": alpha, "sheets": per_sheet, "notes": notes, "candidates": candidates}


def raw_unit(header: str):
    """The unit text written in a header, '(TWh)' or '[mg/dL]', or None. Two columns are compared only when it is the same."""
    m = re.search(r"[(\[]([^()\[\]]+)[)\]]\s*$", header.strip())
    return m.group(1).strip().lower() if m else None


def sweep_aggregate(files, tol_low, tol_high, min_overlap, min_rows, same_sign_share):
    cols = []
    for f in files:
        for name, cells in sio.read_tables(f):
            by_row = defaultdict(dict)
            for r, c, txt, numeric in cells:
                by_row[r][c] = (txt, numeric)
            if not by_row:
                continue
            first = min(by_row)
            headers = {c: t for c, (t, n) in by_row[first].items() if not n}
            label_col = None
            for c in sorted(headers):
                body = [by_row[r].get(c) for r in by_row if r != first and by_row[r].get(c)]
                if len(body) >= min_rows and all(not n for _, n in body):
                    label_col = c
                    break
            if label_col is None:
                continue
            for c, h in headers.items():
                if c == label_col:
                    continue
                vals = {}
                for r in by_row:
                    if r == first:
                        continue
                    lab, num = by_row[r].get(label_col, (None, False))[0], by_row[r].get(c, (None, False))
                    if lab and num[1]:
                        vals[lab.strip().lower()] = float(num[0])
                if len(vals) >= min_rows:
                    cols.append({"file": os.path.basename(f), "sheet": name, "header": h, "unit": header_unit(h), "vals": vals})
    stop = {"total", "annual", "sum", "value", "values", "data", "the", "of", "and", "per", "yr", "year", "mean", "all"}

    def tokens(h):
        return {t for t in re.findall(r"[a-z]+", re.sub(r"\([^)]*\)", " ", h.lower())) if len(t) > 2 and t not in stop}
    flagged = []
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            a, b = cols[i], cols[j]
            if (a["file"], a["sheet"]) == (b["file"], b["sheet"]):
                continue
            if raw_unit(a["header"]) != raw_unit(b["header"]):
                continue
            shared = sorted(set(a["vals"]) & set(b["vals"]))
            if len(shared) < min_rows or len(shared) / min(len(a["vals"]), len(b["vals"])) < min_overlap:
                continue
            if not (tokens(a["header"]) & tokens(b["header"])):
                continue
            sa = sum(a["vals"][k] for k in shared)
            sb = sum(b["vals"][k] for k in shared)
            if sa == 0 or sb == 0:
                continue
            rel = abs(sa - sb) / max(abs(sa), abs(sb))
            if not (tol_low < rel < tol_high):
                continue
            signs = [1 if a["vals"][k] > b["vals"][k] else -1 for k in shared if a["vals"][k] != b["vals"][k]]
            share = max(signs.count(1), signs.count(-1)) / len(signs) if signs else 0.0
            flagged.append({"a": f"{a['file']}::{a['sheet']}::{a['header']}", "b": f"{b['file']}::{b['sheet']}::{b['header']}",
                            "shared_rows": len(shared), "sum_a": sa, "sum_b": sb, "relative_difference": rel,
                            "same_direction_share": share, "systematic": share >= same_sign_share})
    flagged.sort(key=lambda d: (not d["systematic"], d["relative_difference"]))
    return {"columns_read": len(cols), "flagged": flagged}


def print_decimals(res, flagged_only=True):
    print(f"decimals sweep: last {res['digits']} digits, values with exactly {res['display_decimals']} decimals, "
          f"signature space {res['signature_space']}, family of {res['family_size']} tests, Holm alpha {res['alpha']}")
    for s in res["sheets"]:
        extra = f" skipped: {s['skipped']}" if s.get("skipped") else f" trailing-zero share {s.get('trailing_zero_share')}"
        print(f"  {s['file']} :: {s['sheet']}: {s['eligible']} eligible{extra}")
    shown = 0
    for c in sorted(res["candidates"], key=lambda c: c["p_holm"]):
        if flagged_only and not c["flag"]:
            continue
        shown += 1
        print(f"  {'FLAG ' if c['flag'] else 'cand '} {c['file']} :: {c['sheet']} signature {c['signature']!r}: {c['count']} cells, "
              f"{c['distinct']} distinct values, expected {c['expected']:.2f}, Holm p {c['p_holm']:.3g}")
        print("        e.g. " + ", ".join(f"{k}={v}" for k, v in c["examples"]))
    if not shown:
        print("  no signature passes the Holm threshold at these settings")
    for n in res["notes"]:
        print(f"  note: {n}")
    print("A flag is a pattern worth asking about. Many source files are built from a small number of instruments or templates.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("decimals")
    d.add_argument("files", nargs="+")
    d.add_argument("--digits", type=int, default=2, choices=[1, 2, 3])
    d.add_argument("--display-decimals", type=int, default=None)
    d.add_argument("--min-class", type=int, default=8)
    d.add_argument("--min-distinct", type=int, default=6)
    d.add_argument("--min-eligible", type=int, default=50)
    d.add_argument("--alpha", type=float, default=0.01)
    d.add_argument("--show", type=int, default=12)
    d.add_argument("--all", action="store_true", help="also print candidates that did not pass Holm")
    d.add_argument("--json")
    g = sub.add_parser("aggregate")
    g.add_argument("files", nargs="+")
    g.add_argument("--tol-low", type=float, default=0.001)
    g.add_argument("--tol-high", type=float, default=0.05)
    g.add_argument("--min-overlap", type=float, default=0.5)
    g.add_argument("--min-rows", type=int, default=5)
    g.add_argument("--same-direction", type=float, default=0.9)
    g.add_argument("--json")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "decimals":
            display = a.display_decimals or a.digits
            if display < a.digits:
                ap.error("--display-decimals cannot be below --digits")
            res = sweep_decimals(a.files, a.digits, display, a.min_class, a.min_distinct, a.alpha, a.min_eligible, a.show)
            print_decimals(res, not a.all)
            if a.json:
                with open(a.json, "w", encoding="utf-8") as fh:
                    json.dump(res, fh, indent=1)
            return 1 if any(c["flag"] for c in res["candidates"]) else 0
        res = sweep_aggregate(a.files, a.tol_low, a.tol_high, a.min_overlap, a.min_rows, a.same_direction)
        print(f"aggregate sweep: {res['columns_read']} labelled numeric columns read")
        for f in res["flagged"]:
            tag = "SYSTEMATIC" if f["systematic"] else "differs"
            print(f"  {tag}: {f['a']}  vs  {f['b']}: {f['shared_rows']} shared rows, sums {f['sum_a']:.6g} and {f['sum_b']:.6g}, "
                  f"relative difference {f['relative_difference']:.3%}, same direction in {f['same_direction_share']:.0%} of rows")
        if not res["flagged"]:
            print("  no pair of columns differs by a small amount at these settings")
        if a.json:
            with open(a.json, "w", encoding="utf-8") as fh:
                json.dump(res, fh, indent=1)
        return 1 if res["flagged"] else 0
    except sio.LimitError as e:
        print(f"stopped by a safety limit: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # a bad workbook, a refused XML construct or a bad path all end the run the same way
        print(f"cannot read the input: {type(e).__name__}: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

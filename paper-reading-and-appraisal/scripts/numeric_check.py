#!/usr/bin/env python3
"""Recompute the numbers a paper reports and say whether they agree.

Standard library only; reads one JSON file; no process, no network.

  python3 -I numeric_check.py --file checks.json [--json]

The file is {"checks": [ ... ]}. Each check has "id" (your label, with the table or figure it came
from), "kind" and the fields below. Rounding is allowed for: give "decimals", the number of
decimals the paper prints. Exit codes: 0 every check matches, 2 at least one mismatch, 3 some check
could not be run and none mismatched, 1 the file could not be read.

  percent         n, N, reported, decimals
  effect_counts   measure RR | OR | RD, a, b, c, d, reported, decimals   (a, b events and non-events when
                  exposed or treated; c, d the same in the comparison group; RD in the unit of "scale",
                  1 for a proportion or 100 for percentage points)
  ci_consistent   estimate, lower, upper, scale "ratio" | "difference", decimals
  p_from_ci       estimate, lower, upper, scale, reported_p (number or "<0.001"), level (default 0.95)
  sum             parts [..], total, decimals
  difference      a, b, reported, decimals                        (reported = a - b)

p_from_ci uses the normal approximation, so it is a plausibility check for a reported p value, not a
replacement for the paper's own model. A mismatch is a finding to report with both values, not a
number to correct.
"""

import argparse
import json
import math
import sys
from pathlib import Path


def half_unit(decimals):
    return 0.5 * 10 ** (-int(decimals))


def row(check, status, computed=None, reported=None, note=""):
    return {"id": check.get("id", "?"), "kind": check.get("kind"), "status": status,
            "computed": computed, "reported": reported, "note": note}


def need(check, *keys):
    missing = [k for k in keys if k not in check or check[k] is None]
    if missing:
        raise ValueError("missing " + ", ".join(missing))


def num(check, key):
    v = check[key]
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError(f"{key} must be a finite number")
    return float(v)


def z_for(level):
    # Inverse of the two-sided normal: solve erfc(z/sqrt2) = 1 - level by bisection.
    target = 1 - level
    lo, hi = 0.0, 10.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if math.erfc(mid / math.sqrt(2)) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def do_percent(c):
    need(c, "n", "N", "reported")
    n, N, rep = num(c, "n"), num(c, "N"), num(c, "reported")
    d = c.get("decimals", 1)
    if N <= 0 or n < 0 or n > N:
        raise ValueError("need 0 <= n <= N and N > 0")
    comp = 100 * n / N
    ok = abs(comp - rep) <= half_unit(d) + 1e-9
    return row(c, "match" if ok else "mismatch", round(comp, d + 2), rep, "" if ok else f"{n:g} of {N:g} is {comp:.{d + 1}f} percent")


def do_effect(c):
    need(c, "measure", "a", "b", "c", "d", "reported")
    a, b, cc, d_ = (num(c, k) for k in "abcd")
    rep = num(c, "reported")
    dec = c.get("decimals", 2)
    m = c["measure"]
    if min(a, b, cc, d_) < 0 or a + b == 0 or cc + d_ == 0:
        raise ValueError("counts must be non-negative and each group non-empty")
    r1, r0 = a / (a + b), cc / (cc + d_)
    if m == "RR":
        if r0 == 0:
            raise ValueError("risk ratio undefined: no events in the comparison group")
        comp = r1 / r0
    elif m == "OR":
        if b * cc == 0:
            raise ValueError("odds ratio undefined: a zero cell")
        comp = (a * d_) / (b * cc)
    elif m == "RD":
        comp = (r1 - r0) * float(c.get("scale", 1))
    else:
        raise ValueError("measure must be RR, OR or RD")
    tol = half_unit(dec) + 1e-9
    ok = abs(comp - rep) <= tol
    return row(c, "match" if ok else "mismatch", round(comp, dec + 2), rep, f"risk {r1:.4f} versus {r0:.4f}")


def ci_center_ok(est, lo, hi, scale, dec):
    if not lo <= est <= hi:
        return False, "the estimate lies outside its own interval"
    h = half_unit(dec)
    if scale == "ratio":
        if min(est, lo, hi) <= 0:
            raise ValueError("a ratio scale needs positive numbers")
        center = (math.log(lo) + math.log(hi)) / 2
        tol = h * (0.5 / lo + 0.5 / hi + 1 / est) + 1e-9
        return abs(math.log(est) - center) <= tol, f"log-scale midpoint {math.exp(center):.4g}"
    if scale == "difference":
        center = (lo + hi) / 2
        tol = 2 * h + 1e-9
        return abs(est - center) <= tol, f"midpoint {center:.4g}"
    raise ValueError('scale must be "ratio" or "difference"')


def do_ci(c):
    need(c, "estimate", "lower", "upper", "scale")
    est, lo, hi = num(c, "estimate"), num(c, "lower"), num(c, "upper")
    ok, note = ci_center_ok(est, lo, hi, c["scale"], c.get("decimals", 2))
    return row(c, "match" if ok else "mismatch", None, est, note)


def parse_p(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return "=", float(v)
    s = str(v).strip().replace(" ", "")
    for op in ("<=", ">=", "<", ">", "="):
        if s.startswith(op):
            return ("<" if op == "<=" else ">" if op == ">=" else op), float(s[len(op):])
    return "=", float(s)


def do_p(c):
    need(c, "estimate", "lower", "upper", "scale", "reported_p")
    est, lo, hi = num(c, "estimate"), num(c, "lower"), num(c, "upper")
    level = float(c.get("level", 0.95))
    if not 0.5 < level < 1:
        raise ValueError("level must be between 0.5 and 1")
    ok_ci, note = ci_center_ok(est, lo, hi, c["scale"], c.get("decimals", 2) if "decimals" in c else 6)
    if c["scale"] == "ratio":
        if min(est, lo, hi) <= 0:
            raise ValueError("a ratio scale needs positive numbers")
        se = (math.log(hi) - math.log(lo)) / (2 * z_for(level))
        z = math.log(est) / se
    else:
        se = (hi - lo) / (2 * z_for(level))
        z = est / se
    comp = math.erfc(abs(z) / math.sqrt(2))
    op, rp = parse_p(c["reported_p"])
    if op == "=":
        agree = (rp / 2 <= comp <= rp * 2) or (rp < 0.001 and comp < 0.002)
        # both sides of 0.05 must agree even when within the factor
        agree = agree and ((comp < 0.05) == (rp < 0.05) or abs(comp - 0.05) < 0.005)
    elif op == "<":
        agree = comp < rp * 1.5
    else:
        agree = comp > rp / 1.5
    return row(c, "match" if agree else "mismatch", float(f"{comp:.3g}"), c["reported_p"], f"z {z:.3f} from the interval, normal approximation")


def do_sum(c):
    need(c, "parts", "total")
    parts = c["parts"]
    if not isinstance(parts, list) or not parts:
        raise ValueError("parts must be a non-empty list")
    s = sum(num({"x": p}, "x") for p in parts)
    tot = num(c, "total")
    d = c.get("decimals", 0)
    tol = half_unit(d) * len(parts) + 1e-9
    ok = abs(s - tot) <= tol
    return row(c, "match" if ok else "mismatch", round(s, d + 2), tot, f"{len(parts)} parts")


def do_diff(c):
    need(c, "a", "b", "reported")
    comp = num(c, "a") - num(c, "b")
    rep = num(c, "reported")
    d = c.get("decimals", 1)
    ok = abs(comp - rep) <= 2 * half_unit(d) + 1e-9
    return row(c, "match" if ok else "mismatch", round(comp, d + 2), rep)


KINDS = {"percent": do_percent, "effect_counts": do_effect, "ci_consistent": do_ci,
         "p_from_ci": do_p, "sum": do_sum, "difference": do_diff}


def run(doc):
    if not isinstance(doc, dict) or not isinstance(doc.get("checks"), list):
        raise ValueError('the file must be {"checks": [ ... ]}')
    rows = []
    for c in doc["checks"]:
        if not isinstance(c, dict) or c.get("kind") not in KINDS:
            rows.append(row(c if isinstance(c, dict) else {}, "cannot-check", note=f"unknown kind; use one of {', '.join(KINDS)}"))
            continue
        try:
            rows.append(KINDS[c["kind"]](c))
        except (ValueError, TypeError, KeyError) as e:
            rows.append(row(c, "cannot-check", note=str(e)))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--file", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        rows = run(json.loads(Path(args.file).read_text(encoding="utf-8")))
    except (OSError, ValueError) as e:
        print(f"numeric_check: {e}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            print(f"{r['status']:12} {r['id']} ({r['kind']}): computed {r['computed']} reported {r['reported']}" + (f" ; {r['note']}" if r["note"] else ""))
    if any(r["status"] == "mismatch" for r in rows):
        return 2
    return 3 if any(r["status"] == "cannot-check" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())

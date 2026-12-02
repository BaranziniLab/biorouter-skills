# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Collapse technical replicates to biological units, then compare groups.

    python3 -I replicates.py --input values.csv
    python3 -I replicates.py --input values.csv --log --reference vehicle

Input columns: ``unit`` (the biological replicate: an animal, a donor, an
independent culture or an independent experiment), ``group``, ``value``;
optional ``technical`` (a well or repeat id, ignored except for counting).
Technical rows with the same unit are averaged first (geometric mean with
--log). Only then are groups summarised, so the n in every result is the
number of biological units. A group with fewer than 3 units gets an estimate
and no interval. The script does not handle nesting deeper than one level
(for example cells within wells within donors) or repeated measures over
time; use a mixed model for those (see references/experimental-unit.md).
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import math
import warnings

import numpy as np
from scipy import stats

import _common as C


def _welch_p(a, b):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return float(stats.ttest_ind(a, b, equal_var=False).pvalue)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True)
    ap.add_argument("--log", action="store_true", help="work on the natural log of the values (positive, ratio-scale data)")
    ap.add_argument("--reference", help="group to compare every other group against (Welch, 95 percent interval)")
    C.add_format_arg(ap)
    args = ap.parse_args()
    rows = C.read_rows(args.input, ["unit", "group", "value"], ["technical"])
    units = {}
    gof = {}
    for r in rows:
        v = C.positive(r, "value") if args.log else C.number(r, "value")
        if gof.setdefault(r["unit"], r["group"]) != r["group"]:
            raise C.InputError(f"unit {r['unit']!r} appears in more than one group; a biological unit belongs to one group")
        units.setdefault(r["unit"], []).append(math.log(v) if args.log else v)
    findings = []
    per_unit = {u: float(np.mean(v)) for u, v in units.items()}
    tech_n = {u: len(v) for u, v in units.items()}
    groups = {}
    for u, g in gof.items():
        groups.setdefault(g, []).append(per_unit[u])
    out = {"scale": "natural log" if args.log else "raw", "units": len(per_unit), "technical_rows": len(rows), "groups": []}
    for g in sorted(groups, key=lambda g: (g != args.reference, g)):
        v = np.array(groups[g])
        e = {"group": g, "n_biological": int(len(v)), "mean": float(v.mean()), "sd": float(v.std(ddof=1)) if len(v) > 1 else None}
        if args.log:
            e["geometric_mean"] = math.exp(e["mean"])
        if len(v) >= 3:
            tc = stats.t.ppf(0.975, len(v) - 1)
            half = tc * v.std(ddof=1) / math.sqrt(len(v))
            e["ci95_t"] = [float(v.mean() - half), float(v.mean() + half)]
            if args.log:
                e["ci95_t_back_transformed"] = [math.exp(e["ci95_t"][0]), math.exp(e["ci95_t"][1])]
        else:
            e["interval"] = "none: fewer than 3 biological units"
            findings.append(f"group {g}: {len(v)} biological unit(s); no interval")
        out["groups"].append(e)
    if args.reference:
        if args.reference not in groups:
            raise C.InputError(f"reference group {args.reference!r} not found; groups: {sorted(groups)}")
        ref = np.array(groups[args.reference])
        comps = []
        for g, v in groups.items():
            if g == args.reference:
                continue
            v = np.array(v)
            c = {"group": g, "versus": args.reference}
            if len(v) >= 3 and len(ref) >= 3:
                va, vb = v.var(ddof=1) / len(v), ref.var(ddof=1) / len(ref)
                se = math.sqrt(va + vb)
                if se > 0:
                    dfw = (va + vb) ** 2 / (va ** 2 / (len(v) - 1) + vb ** 2 / (len(ref) - 1))
                    tc = stats.t.ppf(0.975, dfw)
                    d = float(v.mean() - ref.mean())
                    c.update({"difference": d, "ci95_welch": [d - tc * se, d + tc * se], "welch_p": _welch_p(v, ref)})
                    if args.log:
                        c["ratio"] = math.exp(d)
                        c["ratio_ci95"] = [math.exp(d - tc * se), math.exp(d + tc * se)]
            else:
                c["status"] = "not tested: fewer than 3 biological units in a group"
                findings.append(f"{g} vs {args.reference}: fewer than 3 biological units; no test")
            comps.append(c)
        out["comparisons"] = comps
        if len(comps) > 1:
            out["multiplicity"] = "several comparisons were made; the p values are not adjusted. Pre-specify the comparisons or adjust and say how"
    out["note"] = "technical replicates were averaged within each biological unit; they are never counted as n. Rows per unit: min %d, max %d" % (min(tech_n.values()), max(tech_n.values()))
    out["findings"] = findings
    return C.emit(out, args.format)


if __name__ == "__main__":
    C.run(main)

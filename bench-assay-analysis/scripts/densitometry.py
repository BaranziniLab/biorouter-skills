# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Western blot densitometry: find the linear range from a load series, then
normalise band intensities to a loading normaliser inside that range.

    python3 -I densitometry.py linear-range --input load_series.csv
    python3 -I densitometry.py normalize --input bands.csv --control-group vehicle \\
        --target-range 1200,48000 --normalizer-range 3000,90000

``linear-range`` input: ``load`` (known protein amount, above 0), ``intensity``
(background-subtracted band volume), optional ``saturated`` (yes, no, 1 or 0).
``normalize`` input: ``sample`` (biological replicate), ``group``, ``target``,
``normalizer``; optional ``blot`` (membrane id; ratios are taken to the control
lanes on the same blot) and ``saturated`` (yes or no, either band).

Rules the script enforces: a lane with a saturated band is excluded and
listed, a band outside the stated linear range is excluded and listed, and
without a stated range for both bands the result carries a finding that
linearity was not verified. The unit is the biological replicate. It does
not read images; quantify bands in your image software with a local
background and export the numbers.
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

R2_MIN = 0.98  # convention
DEV_MAX = 0.15  # convention: each load level within 15 percent of the line


def flag(v):
    t = (v or "").strip().lower()
    if t in ("", "no", "0", "false", "n"):
        return False
    if t in ("yes", "1", "true", "y"):
        return True
    raise C.InputError(f"saturated flag {v!r} is not yes or no")


def _welch_p(a, b):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return float(stats.ttest_ind(a, b, equal_var=False).pvalue)


def cmd_range(args):
    rows = C.read_rows(args.input, ["load", "intensity"], ["saturated"])
    d = {}
    sat = set()
    for r in rows:
        ld, it = C.positive(r, "load"), C.nonnegative(r, "intensity")
        if flag(r.get("saturated")):
            sat.add(ld)
            continue
        d.setdefault(ld, []).append(it)
    loads = sorted(d)
    if len(loads) < 5:
        raise C.InputError(f"{len(loads)} unsaturated load levels; at least 5 are needed")
    mean = {k: float(np.mean(d[k])) for k in loads}
    best = None
    for i in range(len(loads)):
        for j in range(i + 3, len(loads)):
            ks = loads[i: j + 1]
            x = np.array([k for k in ks for _ in d[k]])
            y = np.array([v for k in ks for v in d[k]])
            res = stats.linregress(x, y)
            ok = res.rvalue ** 2 >= R2_MIN
            dev = max(abs(mean[k] - (res.intercept + res.slope * k)) / max(abs(res.intercept + res.slope * k), 1e-12) for k in ks)
            if ok and dev <= DEV_MAX and res.slope > 0:
                score = (ks[-1] / ks[0], len(ks))
                if best is None or score > best[0]:
                    best = (score, ks, res, dev)
    findings = []
    out = {"levels": [{"load": k, "n": len(d[k]), "mean_intensity": mean[k]} for k in loads], "saturated_loads_excluded": sorted(sat),
           "criteria": {"r_squared_min": R2_MIN, "max_level_deviation_from_line": DEV_MAX, "min_levels": 4, "source": "conventions; confirm for the antibody and imager"}}
    if best is None:
        findings.append("no run of 4 or more consecutive load levels is linear by the criteria; reduce the load or change the exposure and repeat")
        out["linear_range"] = None
    else:
        ks, res = best[1], best[2]
        out["linear_range"] = {"load": [ks[0], ks[-1]], "intensity": [mean[ks[0]], mean[ks[-1]]], "slope": res.slope, "intercept": res.intercept, "r_squared": res.rvalue ** 2, "fold_range": ks[-1] / ks[0], "levels": len(ks)}
        out["use_as"] = f"--target-range or --normalizer-range {mean[ks[0]]:.6g},{mean[ks[-1]]:.6g} for this antibody and exposure"
        if ks[-1] / ks[0] < 4:
            findings.append("the linear range spans less than 4-fold; many lanes will fall outside it")
        if abs(res.intercept) > 0.1 * mean[ks[0]]:
            findings.append("the line has a large intercept relative to the lowest level; the background subtraction is probably off")
    if sat:
        findings.append(f"load level(s) {sorted(sat)} were flagged saturated and left out")
    out["findings"] = findings
    return C.emit(out, args.format)


def rng_arg(text, name):
    if text is None:
        return None
    try:
        lo, hi = (float(x) for x in text.split(","))
    except ValueError:
        raise C.InputError(f"{name} must be 'low,high' in intensity units") from None
    if not 0 <= lo < hi:
        raise C.InputError(f"{name} must satisfy 0 <= low < high")
    return lo, hi


def cmd_normalize(args):
    rows = C.read_rows(args.input, ["sample", "group", "target", "normalizer"], ["blot", "saturated"])
    tr, nr = rng_arg(args.target_range, "--target-range"), rng_arg(args.normalizer_range, "--normalizer-range")
    findings, excluded, used = [], [], []
    for r in rows:
        t, n = C.nonnegative(r, "target"), C.nonnegative(r, "normalizer")
        why = None
        if flag(r.get("saturated")):
            why = "saturated band"
        elif tr and not tr[0] <= t <= tr[1]:
            why = f"target {t:g} outside {tr[0]:g} to {tr[1]:g}"
        elif nr and not nr[0] <= n <= nr[1]:
            why = f"normalizer {n:g} outside {nr[0]:g} to {nr[1]:g}"
        elif n == 0:
            why = "normalizer is 0"
        if why:
            excluded.append({"sample": C.safe_cell(r["sample"]), "group": r["group"], "reason": why})
        else:
            used.append((r["sample"], r["group"], r.get("blot", "") or "1", t, n))
    if not used:
        raise C.InputError("every lane was excluded; nothing to normalise")
    if not (tr and nr):
        findings.append("linear range not stated for both bands (--target-range, --normalizer-range): linearity of the quantification is not verified")
    if excluded:
        findings.append(f"{len(excluded)} lane(s) excluded; see 'excluded'")
    blots = sorted({u[2] for u in used})
    ratio = {}
    for b in blots:
        ctrl = [u[3] / u[4] for u in used if u[2] == b and u[1] == args.control_group]
        if not ctrl:
            raise C.InputError(f"blot {b!r} has no usable lane in control group {args.control_group!r}")
        cm = float(np.mean(ctrl))
        if cm == 0:
            raise C.InputError(f"blot {b!r}: the control ratio is 0")
        for u in used:
            if u[2] == b:
                ratio.setdefault((u[0], u[1]), []).append((u[3] / u[4]) / cm)
    per_sample = {}
    for (s, g), v in ratio.items():
        if min(v) <= 0:
            raise C.InputError(f"sample {s!r} has a zero ratio; a log scale is not possible")
        per_sample[(s, g)] = float(np.exp(np.mean(np.log(v))))
    groups = sorted({g for _, g in per_sample}, key=lambda g: (g != args.control_group, g))
    by_group = {g: np.log([per_sample[k] for k in per_sample if k[1] == g]) for g in groups}
    out = {"control_group": args.control_group, "per_sample": [{"sample": C.safe_cell(s), "group": g, "ratio_to_control_lanes": per_sample[(s, g)]} for (s, g) in sorted(per_sample)],
           "excluded": excluded, "groups": []}
    norm_by_group = {}
    for u in used:
        norm_by_group.setdefault(u[1], []).append(u[4])
    cn = np.mean(norm_by_group.get(args.control_group, [float("nan")]))
    for g in groups:
        v = by_group[g]
        e = {"group": g, "n_biological": int(len(v)), "geometric_mean_ratio": float(np.exp(v.mean())), "mean_normalizer_vs_control": float(np.mean(norm_by_group[g]) / cn) if cn else None}
        if g != args.control_group:
            if abs(e["mean_normalizer_vs_control"] - 1) > 0.20:
                findings.append(f"group {g}: the normaliser differs from the control by {e['mean_normalizer_vs_control'] - 1:+.0%} (convention: within 20 percent); the loading control moves with the treatment and is not a valid normaliser")
            cv = by_group[args.control_group]
            if len(v) >= 3 and len(cv) >= 3:
                va, vb = v.var(ddof=1) / len(v), cv.var(ddof=1) / len(cv)
                se = math.sqrt(va + vb)
                if se > 0:
                    dfw = (va + vb) ** 2 / (va ** 2 / (len(v) - 1) + vb ** 2 / (len(cv) - 1))
                    tc = stats.t.ppf(0.975, dfw)
                    diff = float(v.mean() - cv.mean())
                    e["fold_vs_control"] = math.exp(diff)
                    e["fold_ci95_welch"] = [math.exp(diff - tc * se), math.exp(diff + tc * se)]
                    e["welch_p"] = _welch_p(v, cv)
            else:
                e["interval"] = "none: fewer than 3 biological replicates in this group or the control"
                findings.append(f"group {g}: fewer than 3 biological replicates; estimate only")
        out["groups"].append(e)
    out["note"] = "ratios are target over normaliser, divided by the mean ratio of the control lanes on the same blot; statistics are on the log scale, one value per biological replicate. A blot is not a replicate of itself: run the biological replicates on separate blots or include the blot as a factor"
    out["findings"] = findings
    return C.emit(out, args.format)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("linear-range")
    a.add_argument("--input", required=True)
    C.add_format_arg(a)
    b = sub.add_parser("normalize")
    b.add_argument("--input", required=True)
    b.add_argument("--control-group", required=True)
    b.add_argument("--target-range")
    b.add_argument("--normalizer-range")
    C.add_format_arg(b)
    args = ap.parse_args()
    return {"linear-range": cmd_range, "normalize": cmd_normalize}[args.cmd](args)


if __name__ == "__main__":
    C.run(main)

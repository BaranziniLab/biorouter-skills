# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Enzyme kinetics from initial velocities: Michaelis-Menten fit, kcat, a
substrate-inhibition check, inhibition-mechanism comparison, and the
Cheng-Prusoff conversion of an IC50 to a Ki.

    python3 -I kinetics.py mm --input sv.csv --conc-unit uM --time-unit s [--enzyme-conc 0.005]
    python3 -I kinetics.py inhibition --input svi.csv --conc-unit uM
    python3 -I kinetics.py ki --ic50 2.0 --substrate 10 --km 5 --mode competitive

``mm`` input columns: ``substrate``, ``velocity`` (concentration per time, in
the units named on the command line). ``inhibition`` input columns:
``substrate``, ``inhibitor``, ``velocity``; it needs inhibitor 0 and at least
two other inhibitor levels. All fits are nonlinear and unweighted on the
velocity scale; a double-reciprocal plot is never used for a reported value.
kcat is reported only when --enzyme-conc is given in the same concentration
unit as the velocities. Velocities must be initial rates; the script cannot
check that and says so.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import math

import numpy as np
from scipy import optimize, stats

import _common as C


def aicc(n, sse, k):
    kk = k + 1
    a = n * math.log(max(sse, 1e-300) / n) + 2 * kk
    return a + 2 * kk * (kk + 1) / (n - kk - 1) if n - kk - 1 > 0 else float("inf")


def nlfit(fn, x0, args, y, bounds=(-30, 30)):
    """Least squares in log-parameter space (every parameter positive)."""
    best = None
    for jitter in (0.0, 0.7, -0.7, 1.5, -1.5):
        start = np.asarray(x0, float) + jitter
        try:
            r = optimize.least_squares(lambda t: y - fn(np.exp(t), *args), start, bounds=(bounds[0], bounds[1]), xtol=1e-13, ftol=1e-13, gtol=1e-13, max_nfev=3000)
        except Exception:
            continue
        if best is None or r.cost < best.cost:
            best = r
    if best is None:
        raise C.InputError("the fit did not converge from any starting point")
    n, p = len(y), len(best.x)
    if n <= p:
        raise C.InputError(f"{n} points cannot fit {p} parameters")
    sse = float(2 * best.cost)
    df = n - p
    cov = np.linalg.pinv(best.jac.T @ best.jac) * sse / df
    se_log = np.sqrt(np.clip(np.diag(cov), 0, None))
    at_bound = [i for i, v in enumerate(best.x) if v <= bounds[0] + 1e-6 or v >= bounds[1] - 1e-6]
    return {"theta": np.exp(best.x), "se_log": se_log, "sse": sse, "df": df, "n": n, "p": p, "aicc": aicc(n, sse, p), "at_bound": at_bound,
            "cond": float(np.linalg.cond(best.jac.T @ best.jac)), "pred": fn(np.exp(best.x), *args)}


def interval(est, se_log, df):
    t = stats.t.ppf(0.975, df)
    return [est * math.exp(-t * se_log), est * math.exp(t * se_log)]


def mm_fn(th, s):
    return th[0] * s / (th[1] + s)


def si_fn(th, s):  # substrate inhibition: v = Vmax S / (Km + S (1 + S/Ksi))
    return th[0] * s / (th[1] + s * (1 + s / th[2]))


def cmd_mm(args):
    rows = C.read_rows(args.input, ["substrate", "velocity"])
    s = np.array([C.nonnegative(r, "substrate") for r in rows])
    v = np.array([C.nonnegative(r, "velocity") for r in rows])
    if args.enzyme_conc is not None and not (args.conc_unit and args.time_unit):
        raise C.InputError("--enzyme-conc needs --conc-unit and --time-unit")
    nd = len(np.unique(s))
    if nd < 5:
        raise C.InputError(f"{nd} distinct substrate concentrations; at least 5 are needed")
    if v.max() <= 0:
        raise C.InputError("every velocity is 0")
    f = nlfit(mm_fn, [math.log(v.max() * 1.3), math.log(np.median(s[s > 0]))], (s,), v)
    vmax, km = f["theta"]
    findings, notes = [], []
    res = {"n_points": f["n"], "n_distinct_substrate": nd, "df": f["df"],
           "vmax": {"value": vmax, "ci95": interval(vmax, f["se_log"][0], f["df"]), "unit": f"{args.conc_unit}/{args.time_unit}"},
           "km": {"value": km, "ci95": interval(km, f["se_log"][1], f["df"]), "unit": args.conc_unit},
           "vmax_over_km": vmax / km, "residual_standard_error": math.sqrt(f["sse"] / f["df"])}
    lo, hi = float(s[s > 0].min()), float(s.max())
    res["tested_substrate_range"] = [lo, hi]
    res["range_in_km"] = [lo / km, hi / km]
    if not lo <= km <= hi:
        findings.append("Km lies outside the tested substrate range; no Km is supported. Widen the range to span about 0.2 to 5 times Km")
    elif hi < 3 * km or lo > km / 3:
        findings.append(f"the substrate range covers {lo / km:.2g} to {hi / km:.2g} times Km; spanning about 0.2 to 5 times Km is needed to define both Km and Vmax")
    if f["at_bound"]:
        findings.append("a parameter sits at its search bound; the fit is not determined")
    if f["cond"] > 1e12:
        findings.append("the parameters are poorly identified")
    if args.enzyme_conc is not None:
        if args.enzyme_conc <= 0:
            raise C.InputError("--enzyme-conc must be greater than 0")
        res["kcat"] = {"value": vmax / args.enzyme_conc, "unit": f"1/{args.time_unit}", "assumes": f"total active enzyme {args.enzyme_conc:g} {args.conc_unit}, velocities in {args.conc_unit}/{args.time_unit}"}
        res["kcat_over_km"] = {"value": vmax / args.enzyme_conc / km, "unit": f"1/({args.conc_unit}*{args.time_unit})"}
    else:
        notes.append("no --enzyme-conc: kcat and kcat/Km are not reported")
    if nd >= 7:
        try:
            g = nlfit(si_fn, [math.log(v.max() * 1.3), math.log(np.median(s[s > 0])), math.log(s.max() * 5)], (s,), v)
            res["substrate_inhibition_check"] = {"aicc_michaelis_menten": f["aicc"], "aicc_substrate_inhibition": g["aicc"], "preferred": "substrate inhibition" if g["aicc"] + 2 < f["aicc"] else "michaelis-menten (or not distinguished)"}
            if g["aicc"] + 2 < f["aicc"]:
                findings.append("a substrate-inhibition model fits better by AICc (difference above 2); a single Michaelis-Menten Km is not appropriate")
        except C.InputError:
            res["substrate_inhibition_check"] = {"status": "fit did not converge"}
    res["checks_the_script_cannot_do"] = "velocities must be initial rates (linear phase, under about 10 percent of substrate used); confirm from the progress curves"
    res["findings"], res["notes"] = findings, notes
    return C.emit(res, args.format)


def inh_fn(th, mode, s, i):
    vmax, km, ki = th[0], th[1], th[2]
    if mode == "competitive":
        return vmax * s / (km * (1 + i / ki) + s)
    if mode == "uncompetitive":
        return vmax * s / (km + s * (1 + i / ki))
    if mode == "noncompetitive":
        return vmax * s / ((km + s) * (1 + i / ki))
    alpha = th[3]
    return vmax * s / (km * (1 + i / ki) + s * (1 + i / (alpha * ki)))


def cmd_inhibition(args):
    rows = C.read_rows(args.input, ["substrate", "inhibitor", "velocity"])
    s = np.array([C.positive(r, "substrate") for r in rows])
    i = np.array([C.nonnegative(r, "inhibitor") for r in rows])
    v = np.array([C.nonnegative(r, "velocity") for r in rows])
    levels = np.unique(i)
    if 0 not in levels or len(levels) < 3:
        raise C.InputError("need inhibitor 0 plus at least two other inhibitor concentrations")
    if len(np.unique(s)) < 5:
        raise C.InputError("need at least 5 distinct substrate concentrations")
    base = [math.log(v.max() * 1.3), math.log(np.median(s)), math.log(np.median(i[i > 0]))]
    fits = {}
    for mode in ("competitive", "uncompetitive", "noncompetitive", "mixed"):
        x0 = base + ([0.0] if mode == "mixed" else [])
        fits[mode] = nlfit(lambda th, ss, ii, m=mode: inh_fn(th, m, ss, ii), x0, (s, i), v)
    ranked = sorted(fits, key=lambda m: fits[m]["aicc"])
    best = fits[ranked[0]]["aicc"]
    out = {"models": []}
    findings = []
    for m in ranked:
        f = fits[m]
        th = f["theta"]
        entry = {"model": m, "aicc": f["aicc"], "delta_aicc": f["aicc"] - best, "vmax": th[0], "km": th[1], "ki": th[2], "ki_ci95": interval(th[2], f["se_log"][2], f["df"])}
        if m == "mixed":
            entry["alpha"] = th[3]
            entry["alpha_ci95"] = interval(th[3], f["se_log"][3], f["df"])
        if f["at_bound"]:
            entry["warning"] = "a parameter sits at its bound; the model is not determined by these data"
        out["models"].append(entry)
    close = [m for m in ranked[1:] if fits[m]["aicc"] - best < 2]
    out["best_by_aicc"] = ranked[0]
    out["not_distinguished_from_best"] = close
    if close:
        findings.append(f"models within 2 AICc units of the best ({ranked[0]}): {close}; the mechanism is not settled by these data")
    out["note"] = "mixed contains competitive (alpha large), uncompetitive (alpha small) and noncompetitive (alpha = 1) as limits, so it always fits at least as well; AICc penalises its extra parameter. Decide a mechanism from the pattern of Km and Vmax shifts and a second experiment, not from one number"
    out["findings"] = findings
    return C.emit(out, args.format)


def cmd_ki(args):
    for name in ("ic50", "substrate", "km"):
        if getattr(args, name) is None or getattr(args, name) <= 0:
            raise C.InputError(f"--{name} is required and must be above 0 (measured in the same assay, same unit)")
    if args.mode == "competitive":
        ki = args.ic50 / (1 + args.substrate / args.km)
    elif args.mode == "uncompetitive":
        ki = args.ic50 / (1 + args.km / args.substrate)
    else:
        ki = args.ic50
    res = {"mode": args.mode, "ki": ki, "formula": {"competitive": "IC50 / (1 + S/Km)", "uncompetitive": "IC50 / (1 + Km/S)", "noncompetitive": "IC50 (pure non-competitive, Ki for E equals Ki for ES)"}[args.mode],
           "note": "valid when the inhibitor is the only ligand varied, the enzyme concentration is far below Ki (no tight binding), and the mechanism is the one stated; the Km must come from the same assay conditions",
           "findings": []}
    return C.emit(res, args.format)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("mm")
    a.add_argument("--input", required=True)
    a.add_argument("--conc-unit", default="")
    a.add_argument("--time-unit", default="")
    a.add_argument("--enzyme-conc", type=float)
    C.add_format_arg(a)
    b = sub.add_parser("inhibition")
    b.add_argument("--input", required=True)
    b.add_argument("--conc-unit", default="")
    C.add_format_arg(b)
    c = sub.add_parser("ki")
    c.add_argument("--ic50", type=float)
    c.add_argument("--substrate", type=float)
    c.add_argument("--km", type=float)
    c.add_argument("--mode", choices=("competitive", "uncompetitive", "noncompetitive"), required=True)
    C.add_format_arg(c)
    args = ap.parse_args()
    return {"mm": cmd_mm, "inhibition": cmd_inhibition, "ki": cmd_ki}[args.cmd](args)


if __name__ == "__main__":
    C.run(main)

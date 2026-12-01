# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Concentration-response fitting (4PL or 5PL) with honest intervals.

Input CSV columns: ``concentration`` (linear scale, one unit), ``response``;
optional ``group`` (compound or condition) and ``experiment`` (an independent
run, the biological replicate). Each (group, experiment) is fitted on its own;
the log10 relative EC50 is then summarised across experiments, so the interval
reflects the experimental unit and not the number of wells.

    python3 -I dose_response.py --input data.csv --conc-unit uM
    python3 -I dose_response.py --input data.csv --conc-unit nM --model 5pl --absolute-level 50
    python3 -I dose_response.py --input data.csv --conc-unit uM --fix-y0 100 --fix-yinf 0
    python3 -I dose_response.py --input data.csv --conc-unit uM --compare
    python3 -I dose_response.py --input data.csv --conc-unit uM --parallel

Refusals: a concentration of zero is not fitted (it is listed), a value that
falls outside the tested range is never reported as an estimate, and a
potency from a curve with an undefined plateau is flagged.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import math

import numpy as np
from scipy import stats

import _common as C
import _fit as F


def load(path):
    rows = C.read_rows(path, ["concentration", "response"], ["group", "experiment"])
    data = {}
    zeros = 0
    for r in rows:
        c = C.nonnegative(r, "concentration")
        y = C.number(r, "response")
        if c == 0:
            zeros += 1
            continue
        key = (r.get("group", "") or "all", r.get("experiment", "") or "1")
        data.setdefault(key, []).append((math.log10(c), y, c))
    return data, zeros


def describe_fit(ft: F.Fit, args, conc_unit):
    names = ft.names
    v = ft.values
    f = v.get("f", 1.0)
    lx = ft.lx
    cmin, cmax = 10 ** lx.min(), 10 ** lx.max()
    findings = []
    notes = []
    out = {"n_points": ft.n, "n_distinct_concentrations": int(len(np.unique(np.round(lx, 9)))), "free_parameters": list(ft.free), "fixed_parameters": ft.fixed, "df": ft.df}
    if out["n_distinct_concentrations"] < 6:
        findings.append(f"only {out['n_distinct_concentrations']} distinct concentrations; 6 or more spanning both plateaus are needed for a reliable potency")
    if ft.df < 3:
        findings.append(f"only {ft.df} residual degrees of freedom; every interval is unreliable")
    # relative EC50
    lrel = F.relative_logec50(v["logc"], v["h"], f)
    se_lrel = F.delta_se(ft, lambda d: F.relative_logec50(d["logc"], d["h"], d.get("f", 1.0)))
    lo_w, hi_w = F.t_ci(lrel, se_lrel, ft.df)
    if "f" in names:
        ci_method = "wald_t_on_log10 (delta method, 5PL)"
        lo, hi = lo_w, hi_w
    else:
        pl, ph = F.profile_logc(ft, 0.95, args.weights)
        ci_method = "profile_likelihood (F cutoff)"
        lo, hi = pl, ph
    inside = lx.min() <= lrel <= lx.max()
    ec = {"log10_relative_ec50": lrel, "se_log10": se_lrel, "ci_method": ci_method, "unit": conc_unit}
    if inside:
        ec["relative_ec50"] = 10 ** lrel
        ec["ci95"] = [None if lo is None else 10 ** lo, None if hi is None else 10 ** hi]
        if lo is None or hi is None:
            findings.append("the 95% interval of the relative EC50 is open on at least one side; the data do not bound the potency")
        elif lo < lx.min() or hi > lx.max():
            notes.append("part of the interval lies outside the tested range")
    else:
        side = f"above the highest tested concentration ({cmax:g} {conc_unit})" if lrel > lx.max() else f"below the lowest tested concentration ({cmin:g} {conc_unit})"
        ec["relative_ec50"] = None
        ec["log10_relative_ec50"] = None
        ec["se_log10"] = None
        ec["ci95"] = None
        ec["status"] = f"not reported: the fitted value lies {side}; reporting it would be extrapolation"
        findings.append(ec["status"])
    out["relative_ec50"] = ec
    # A fitted internal that sits at a bound, or that rests on an extrapolated curve (potency withheld),
    # is not a measurement: print no value for a bound-hit parameter and label the rest.
    withheld = ec["relative_ec50"] is None

    def internal(name, value, se):
        if name in ft.at_bound:
            return {"value": None, "se": None, "status": "not reported: the fit hit its bound; the data do not determine it"}
        d = {"value": value, "se": se}
        if withheld:
            d["unreliable"] = "potency was not reported (outside the tested range); treat this fit internal as unreliable"
        return d

    out["hill_slope"] = internal("h", v["h"], ft.se["h"])
    out["y0_response_at_zero_concentration"] = internal("y0", v["y0"], ft.se["y0"])
    out["yinf_response_at_infinite_concentration"] = internal("yinf", v["yinf"], ft.se["yinf"])
    if "f" in names:
        out["asymmetry_f"] = internal("f", f, ft.se["f"])
    # plateaus reached?
    span = v["y0"] - v["yinf"]
    if span != 0:
        low_left = abs(float(ft.predict(lx.min())) - v["y0"]) / abs(span)
        high_left = abs(float(ft.predict(lx.max())) - v["yinf"]) / abs(span)
        out["fraction_of_span_not_yet_reached"] = {"at_lowest_concentration": low_left, "at_highest_concentration": high_left}
        if high_left > 0.10 and "yinf" not in ft.fixed:
            findings.append(f"the upper-concentration plateau is not reached ({high_left:.0%} of the span remains at the highest concentration); yinf and the potency rest on extrapolation")
        if low_left > 0.10 and "y0" not in ft.fixed:
            findings.append(f"the lower-concentration plateau is not reached ({low_left:.0%} of the span remains at the lowest concentration); y0 and the potency rest on extrapolation")
    for name in ft.at_bound:
        findings.append(f"{name} sits at its bound; the data do not determine it. Fix it only with a reason from controls, and say so")
    if ft.ill_conditioned:
        findings.append("the parameters are poorly identified (near-singular information matrix); do not interpret individual parameters")
    if not ft.converged:
        findings.append("the optimiser reported no convergence")
    # absolute level
    if args.absolute_level is not None:
        lab = F.absolute_logx(args.absolute_level, v["y0"], v["yinf"], v["logc"], v["h"], f)
        ab = {"level": args.absolute_level}
        if lab is None:
            ab["status"] = "not reported: the fitted curve never reaches this level"
            findings.append(f"absolute level {args.absolute_level:g} is not reached by the fitted curve")
        elif not (lx.min() <= lab <= lx.max()):
            ab["status"] = "not reported: the crossing lies outside the tested range"
            findings.append(f"absolute level {args.absolute_level:g} is crossed outside the tested range; no value is reported")
        else:
            se = F.delta_se(ft, lambda d: F.absolute_logx(args.absolute_level, d["y0"], d["yinf"], d["logc"], d["h"], d.get("f", 1.0)))
            a, b = F.t_ci(lab, se, ft.df)
            ab.update({"absolute_ec50": 10 ** lab, "ci95_wald_t": [10 ** a, 10 ** b], "unit": conc_unit})
        out["absolute_ec50"] = ab
    ss_tot = float(np.sum(ft.w * (ft.y - np.average(ft.y, weights=ft.w)) ** 2))
    out["residual_standard_error"] = ft.sigma
    out["r_squared_descriptive"] = 1 - ft.sse / ss_tot if ss_tot > 0 else None
    out["aicc"] = ft.aicc
    return out, findings, notes


def fit_one(pairs, names, fixed, weights):
    lx = np.array([p[0] for p in pairs])
    y = np.array([p[1] for p in pairs])
    return F.fit(lx, y, names, fixed, weights)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True)
    ap.add_argument("--conc-unit", required=True, help="the one unit of the concentration column, for example uM")
    ap.add_argument("--model", choices=("4pl", "5pl"), default="4pl")
    ap.add_argument("--fix-y0", type=float)
    ap.add_argument("--fix-yinf", type=float)
    ap.add_argument("--fix-h", type=float)
    ap.add_argument("--weights", choices=("none", "1/y", "1/y2"), default="none")
    ap.add_argument("--absolute-level", type=float, help="response level for an absolute EC50/IC50 (for example 50 on a percent scale)")
    ap.add_argument("--compare", action="store_true", help="fit 4PL and 5PL, give AICc and the nested F test")
    ap.add_argument("--parallel", action="store_true", help="shared-slope comparison of the groups (relative potency and parallelism F test)")
    C.add_format_arg(ap)
    args = ap.parse_args()

    data, zeros = load(args.input)
    names = F.NAMES5 if args.model == "5pl" else F.NAMES4
    fixed = {k: v for k, v in (("y0", args.fix_y0), ("yinf", args.fix_yinf), ("h", args.fix_h)) if v is not None}
    if args.model == "4pl" and "f" in fixed:
        fixed.pop("f")
    findings, notes = [], []
    if zeros:
        notes.append(f"{zeros} row(s) with concentration 0 were not fitted (log of 0 is undefined). Use them upstream to normalise, or fix y0 with a stated reason")
    result = {"model": args.model, "concentration_unit": args.conc_unit, "weights": args.weights, "groups": {}}

    groups = sorted({k[0] for k in data})
    for g in groups:
        exps = sorted(k[1] for k in data if k[0] == g)
        per = {}
        for e in exps:
            pairs = data[(g, e)]
            try:
                ft = fit_one(pairs, names, fixed, args.weights)
            except ValueError as exc:
                raise C.InputError(f"group {g!r} experiment {e!r}: {exc}") from None
            desc, f_, n_ = describe_fit(ft, args, args.conc_unit)
            if args.compare:
                other_names = F.NAMES5 if args.model == "4pl" else F.NAMES4
                try:
                    ft2 = fit_one(pairs, other_names, fixed, args.weights)
                    a, b = (ft, ft2) if args.model == "4pl" else (ft2, ft)  # a = 4PL, b = 5PL
                    cmp = {"aicc_4pl": a.aicc, "aicc_5pl": b.aicc, "preferred_by_aicc": "5pl" if b.aicc + 2 < a.aicc else ("4pl" if a.aicc + 2 < b.aicc else "not distinguished (difference under 2)")}
                    if b.df > 0 and a.sse >= b.sse:
                        Fv = ((a.sse - b.sse) / (a.df - b.df)) / (b.sse / b.df)
                        cmp["nested_F"] = Fv
                        cmp["nested_p"] = float(stats.f.sf(Fv, a.df - b.df, b.df))
                    desc["model_comparison"] = cmp
                except ValueError as exc:
                    desc["model_comparison"] = {"status": f"not possible: {exc}"}
            tag = f"{g}/{e}" if len(exps) > 1 or e != "1" else g
            per[e] = desc
            findings += [f"[{tag}] {x}" for x in f_]
            notes += [f"[{tag}] {x}" for x in n_]
        entry = {"experiments": per}
        logs = [d["relative_ec50"]["log10_relative_ec50"] for d in per.values() if d["relative_ec50"].get("relative_ec50") is not None]
        if len(per) > 1:
            if len(logs) >= 3:
                m, sd = float(np.mean(logs)), float(np.std(logs, ddof=1))
                a, b = F.t_ci(m, sd / math.sqrt(len(logs)), len(logs) - 1)
                entry["across_experiments"] = {"n_experiments": len(logs), "mean_log10_relative_ec50": m, "sd": sd, "geometric_mean_relative_ec50": 10 ** m, "ci95_t": [10 ** a, 10 ** b], "unit": args.conc_unit}
            else:
                entry["across_experiments"] = {"n_experiments": len(logs), "status": "no interval: fewer than 3 usable experiments"}
                findings.append(f"[{g}] fewer than 3 experiments with a reportable EC50; no across-experiment interval is given")
        else:
            notes.append(f"[{g}] one experiment: the interval describes this run's wells, not the repeatability between experiments")
        result["groups"][g] = entry

    if args.parallel:
        if len(groups) < 2:
            raise C.InputError("--parallel needs at least two groups")
        gl, gp = [], []
        for g in groups:
            exps = [k for k in data if k[0] == g]
            if len(exps) > 1:
                raise C.InputError("--parallel compares groups within one experiment; give one experiment per group")
            pairs = data[exps[0]]
            gp.append((np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])))
        try:
            J = F.fit_parallel(gp, names, fixed, args.weights)
        except ValueError as exc:
            raise C.InputError(str(exc)) from None
        ns = J["n_shared"]
        cov = J["cov"]
        par = {"groups": groups, "shared": J["shared"], "unit": args.conc_unit}
        d_sse = J["sse"] - J["sse_separate"]
        d_df = J["npar_separate"] - J["npar"]
        dfr = J["n"] - J["npar_separate"]
        if d_df > 0 and dfr > 0 and J["sse_separate"] > 0:
            Fv = (d_sse / d_df) / (J["sse_separate"] / dfr)
            par["parallelism_F"] = Fv
            par["parallelism_p"] = float(stats.f.sf(Fv, d_df, dfr))
            if par["parallelism_p"] < 0.05:
                findings.append("the curves are not parallel at the 5% level: a single relative-potency ratio is not a clean summary")
        par["log10_ec50_by_group"] = dict(zip(groups, J["logc"]))
        ref = 0
        rp = []
        for i in range(1, len(groups)):
            diff = J["logc"][i] - J["logc"][ref]
            var = cov[ns + i, ns + i] + cov[ns + ref, ns + ref] - 2 * cov[ns + i, ns + ref]
            a, b = F.t_ci(diff, math.sqrt(max(var, 0)), J["df"])
            rp.append({"numerator": groups[i], "denominator": groups[ref], "ec50_ratio": 10 ** diff, "ci95_wald_t": [10 ** a, 10 ** b]})
        par["relative_potency_ec50_ratio"] = rp
        par["note"] = "ratio of EC50 values (numerator over denominator); a ratio above 1 means the numerator is less potent. This is a relative potency from a shared-slope model, not a statement about absolute potency"
        result["parallel"] = par

    result["findings"] = findings
    result["notes"] = notes
    return C.emit(result, args.format)


if __name__ == "__main__":
    C.run(main)

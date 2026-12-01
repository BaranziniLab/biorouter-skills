# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Microbial or cell growth curves: maximum specific growth rate, lag time,
doubling time and the plateau, by a model-free window method and by the
modified Gompertz model.

    python3 -I growth.py --input od.csv --time-unit h --od-linear-max 1.0
    python3 -I growth.py --input od.csv --time-unit h --od-unchecked --blank 0.04 --window 6

Input columns: ``time``, ``od``; optional ``group`` and ``curve`` (one id per
well or culture; each curve is analysed on its own). ``--blank`` subtracts a
stated blank OD; without it the OD is taken as already blank-corrected, and
the result says so. ``--od-linear-max`` is the OD above which the reader is no
longer linear: points above it are excluded and listed. If you have not
measured that limit, say ``--od-unchecked`` and the result carries a finding.
An OD at or below 0 after the blank is an error (its logarithm does not
exist); decide how to treat it before running.

Model-free: the steepest slope of ln(OD) over a sliding window of --window
points (default 5). Lag: where that tangent meets the starting ln(OD) (mean
of the first 3 points). Model: Zwietering's modified Gompertz on ln(OD),
ln OD = ln N0 + A exp(-exp(mu e / A (lag - t) + 1)). The plateau is reported
only when the last points are flat; otherwise it is not reached.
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


def gompertz(t, ln_n0, a, mu, lag):
    return ln_n0 + a * np.exp(-np.exp(mu * math.e / a * (lag - t) + 1.0))


def analyse(t, od, window, label, time_unit):
    findings = []
    order = np.argsort(t)
    t, od = t[order], od[order]
    n = len(t)
    if n < 8:
        raise C.InputError(f"curve {label}: {n} time points; at least 8 are needed")
    y = np.log(od)
    if window < 3 or window > n:
        raise C.InputError("--window must be between 3 and the number of points")
    best = None
    for i in range(0, n - window + 1):
        r = stats.linregress(t[i: i + window], y[i: i + window])
        if best is None or r.slope > best[0].slope:
            best = (r, i)
    r, i0 = best
    mu = float(r.slope)
    out = {"n_points": n, "time_unit": time_unit}
    if mu <= 0:
        out["model_free"] = {"status": "no growth: the steepest window has a non-positive slope"}
        findings.append(f"curve {label}: no growth detected")
        out["findings"] = findings
        return out
    y0 = float(np.mean(y[:3]))
    lag = float((y0 - r.intercept) / mu)
    mf = {"mu_max": mu, "mu_max_se": float(r.stderr), "doubling_time": math.log(2) / mu, "lag_tangent": lag, "window": [float(t[i0]), float(t[i0 + window - 1])], "window_r_squared": float(r.rvalue ** 2)}
    if i0 + window >= n - 1:
        findings.append(f"curve {label}: the steepest window is at the end of the series; exponential growth may not have ended and mu_max may be higher")
    if i0 == 0:
        findings.append(f"curve {label}: the steepest window starts at the first point; the lag is not captured")
    if lag < t[0] or lag > t[-1]:
        mf["lag_tangent"] = None
        mf["lag_status"] = "tangent meets the starting level outside the observed times; no lag is reported"
        findings.append(f"curve {label}: lag not identified")
    out["model_free"] = mf
    # plateau
    tail = slice(n - 4, n)
    rt = stats.linregress(t[tail], y[tail])
    flat = abs(rt.slope) < 0.1 * mu
    if flat:
        out["plateau_od"] = float(np.mean(od[n - 3:]))
    else:
        out["plateau_od"] = None
        out["plateau_status"] = "not reached: the last points are still changing (slope above 10 percent of mu_max)"
        findings.append(f"curve {label}: no plateau; carrying capacity is not reported")
    # Gompertz fit
    A0 = float(max(y.max() - y0, 0.1))
    best_g = None
    for lag0 in (lag if mf["lag_tangent"] is not None else t[0], t[0], float(np.median(t))):
        for mu0 in (mu, mu * 0.6, mu * 1.5):
            try:
                g = optimize.least_squares(lambda p: y - gompertz(t, *p), [y0, A0, mu0, lag0], bounds=([y.min() - 2, 1e-3, 1e-6, t[0] - (t[-1] - t[0])], [y.max() + 1, 20, 50, t[-1]]), xtol=1e-12, ftol=1e-12, gtol=1e-12, max_nfev=3000)
            except Exception:
                continue
            if best_g is None or g.cost < best_g.cost:
                best_g = g
    if best_g is not None and n > 4:
        df = n - 4
        sse = float(2 * best_g.cost)
        cov = np.linalg.pinv(best_g.jac.T @ best_g.jac) * sse / df
        se = np.sqrt(np.clip(np.diag(cov), 0, None))
        tc = stats.t.ppf(0.975, df)
        p = best_g.x
        gm = {"mu_max": float(p[2]), "mu_max_ci95": [float(p[2] - tc * se[2]), float(p[2] + tc * se[2])], "lag": float(p[3]), "lag_ci95": [float(p[3] - tc * se[3]), float(p[3] + tc * se[3])],
              "amplitude_ln_units": float(p[1]), "fitted_plateau_od": float(math.exp(p[0] + p[1])), "residual_sd_ln_od": math.sqrt(sse / df)}
        if not flat:
            gm["fitted_plateau_od"] = None
            gm["fitted_plateau_status"] = "extrapolated beyond the data; not reported"
        out["gompertz"] = gm
        if abs(p[2] - mu) / mu > 0.25:
            findings.append(f"curve {label}: the Gompertz mu_max differs from the model-free value by more than 25 percent; report which one and why")
        if p[1] <= 1.0001e-3 or p[1] >= 19.99 or p[2] <= 1.01e-6 or p[2] >= 49.9:
            findings.append(f"curve {label}: a Gompertz parameter sits at a bound")
    else:
        out["gompertz"] = {"status": "fit did not converge"}
        findings.append(f"curve {label}: the Gompertz fit did not converge")
    if n < 12:
        findings.append(f"curve {label}: fewer than 12 time points; the window method is coarse")
    out["findings"] = findings
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True)
    ap.add_argument("--time-unit", required=True)
    ap.add_argument("--window", type=int, default=5)
    ap.add_argument("--blank", type=float)
    ap.add_argument("--od-linear-max", type=float)
    ap.add_argument("--od-unchecked", action="store_true")
    C.add_format_arg(ap)
    args = ap.parse_args()
    if (args.od_linear_max is None) == (not args.od_unchecked):
        raise C.InputError("give exactly one of --od-linear-max (the reader's measured linear limit) or --od-unchecked")
    rows = C.read_rows(args.input, ["time", "od"], ["group", "curve"])
    curves = {}
    for r in rows:
        key = (r.get("group", "") or "all", r.get("curve", "") or "1")
        t = C.number(r, "time")
        od = C.number(r, "od") - (args.blank or 0.0)
        if od <= 0:
            raise C.InputError(f"line {r['_line']}: OD {od:g} after the blank is not above 0; its logarithm does not exist. Decide how to treat it before running")
        curves.setdefault(key, []).append((t, od))
    findings, result = [], {}
    if args.blank is None:
        findings.append("no --blank: OD values are taken as already blank-corrected")
    if args.od_unchecked:
        findings.append("reader linearity not checked (--od-unchecked): high-OD points may under-read and flatten the plateau and the rate")
    for (g, c), pts in sorted(curves.items()):
        t = np.array([p[0] for p in pts])
        od = np.array([p[1] for p in pts])
        label = f"{g}/{c}"
        if args.od_linear_max is not None:
            keep = od <= args.od_linear_max
            if not keep.all():
                findings.append(f"curve {label}: {int((~keep).sum())} point(s) above the linear limit {args.od_linear_max:g} excluded")
            t, od = t[keep], od[keep]
        res = analyse(t, od, args.window, label, args.time_unit)
        findings += res.pop("findings", [])
        result.setdefault(g, {})[c] = res
    return C.emit({"curves": result, "findings": findings}, args.format)


if __name__ == "__main__":
    C.run(main)

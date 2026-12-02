# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Four- and five-parameter logistic fitting, profile-likelihood intervals and a
shared-slope (parallel) comparison. Written for Biorouter; no upstream code.

Model, on log10 concentration ``lx``::

    y = yinf + (y0 - yinf) / (1 + 10**(h * (lx - logc)))**f

``y0`` is the response as concentration goes to zero, ``yinf`` as it goes to
infinity, ``h`` > 0 the Hill slope, ``f`` the asymmetry (1 for the 4PL) and
``logc`` the log10 of the location parameter ``c``. For f = 1 ``c`` is the
relative EC50 (the concentration halfway between the fitted plateaus). For a
5PL the relative EC50 is ``c * (2**(1/f) - 1)**(1/h)``.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import optimize, stats

NAMES4 = ("y0", "yinf", "logc", "h")
NAMES5 = NAMES4 + ("f",)
H_BOUNDS = (0.05, 20.0)
F_BOUNDS = (0.05, 20.0)


def model(lx, y0, yinf, logc, h, f=1.0):
    lx = np.asarray(lx, dtype=float)
    z = np.power(10.0, np.clip(h * (lx - logc), -300, 300))
    return yinf + (y0 - yinf) / np.power(1.0 + z, f)


def relative_logec50(logc, h, f=1.0):
    return logc + math.log10(2.0 ** (1.0 / f) - 1.0) / h


def absolute_logx(level, y0, yinf, logc, h, f=1.0):
    """log10 concentration at which the curve equals ``level``; None if it never does."""
    if y0 == yinf:
        return None
    frac = (level - yinf) / (y0 - yinf)
    if not 0.0 < frac < 1.0:
        return None
    z = frac ** (-1.0 / f) - 1.0
    if z <= 0:
        return None
    return logc + math.log10(z) / h


@dataclass
class Fit:
    names: tuple
    values: dict
    fixed: dict
    se: dict
    cov: np.ndarray | None
    free: tuple
    n: int
    df: int
    sse: float
    sigma: float
    aicc: float
    lx: np.ndarray
    y: np.ndarray
    w: np.ndarray
    at_bound: list = field(default_factory=list)
    ill_conditioned: bool = False
    converged: bool = True

    @property
    def p(self):
        return len(self.free)

    def predict(self, lx):
        v = self.values
        return model(lx, v["y0"], v["yinf"], v["logc"], v["h"], v.get("f", 1.0))


def _weights(y, scheme):
    if scheme == "none":
        return np.ones_like(y)
    if np.any(y == 0):
        raise ValueError(f"weighting {scheme} needs every response to be nonzero")
    return 1.0 / np.abs(y) if scheme == "1/y" else 1.0 / (y * y)


def _bounds(name, lx):
    span = float(lx.max() - lx.min())
    if name == "logc":
        return (float(lx.min()) - max(3.0, span), float(lx.max()) + max(3.0, span))
    if name == "h":
        return H_BOUNDS
    if name == "f":
        return F_BOUNDS
    return (-np.inf, np.inf)


def _starts(lx, y, names, fixed):
    order = np.argsort(lx)
    lo = float(np.mean(y[order][: max(1, len(y) // 8)]))
    hi = float(np.mean(y[order][-max(1, len(y) // 8):]))
    qs = np.quantile(lx, [0.2, 0.4, 0.5, 0.6, 0.8])
    out = []
    for lc in qs:
        for h in (0.7, 1.5, 3.0):
            for f in ((1.0,) if "f" not in names else (0.5, 1.0, 2.0)):
                s = {"y0": lo, "yinf": hi, "logc": float(lc), "h": h, "f": f}
                s.update(fixed)
                out.append(s)
    return out


def fit(lx, y, names=NAMES4, fixed=None, weights="none", start=None) -> Fit:
    lx = np.asarray(lx, float)
    y = np.asarray(y, float)
    fixed = dict(fixed or {})
    free = tuple(n for n in names if n not in fixed)
    n = len(y)
    if n <= len(free):
        raise ValueError(f"{n} points cannot fit {len(free)} free parameters; need more points than parameters")
    w = _weights(y, weights)
    sw = np.sqrt(w)
    lb = np.array([_bounds(k, lx)[0] for k in free])
    ub = np.array([_bounds(k, lx)[1] for k in free])

    def full(theta, base):
        d = dict(base)
        d.update(dict(zip(free, theta)))
        return d

    def resid(theta, base):
        d = full(theta, base)
        return sw * (y - model(lx, d["y0"], d["yinf"], d["logc"], d["h"], d.get("f", 1.0)))

    starts = [start] if start else _starts(lx, y, names, fixed)
    best = None
    for s in starts:
        x0 = np.clip(np.array([s[k] for k in free], float), lb + 1e-9, ub - 1e-9)
        try:
            r = optimize.least_squares(resid, x0, args=(s,), bounds=(lb, ub), method="trf", xtol=1e-12, ftol=1e-12, gtol=1e-12, max_nfev=2000)
        except Exception:
            continue
        if best is None or r.cost < best[0].cost:
            best = (r, s)
    if best is None:
        raise ValueError("no starting point converged")
    r, s = best
    d = full(r.x, s)
    sse = float(2 * r.cost)
    df = n - len(free)
    sigma2 = sse / df
    J = r.jac
    cov = None
    ill = False
    try:
        jtj = J.T @ J
        cond = np.linalg.cond(jtj)
        ill = not np.isfinite(cond) or cond > 1e12
        cov = np.linalg.pinv(jtj) * sigma2
        se = dict(zip(free, np.sqrt(np.clip(np.diag(cov), 0, None))))
    except np.linalg.LinAlgError:
        se = {k: float("nan") for k in free}
        ill = True
    for k in fixed:
        se[k] = 0.0
    k_par = len(free) + 1
    sw_sum = float(np.sum(np.log(w)))
    # AICc on the weighted residuals; the weight term is constant across models for one data set
    aic = n * math.log(max(sse, 1e-300) / n) + 2 * k_par - sw_sum
    aicc = aic + (2 * k_par * (k_par + 1)) / max(n - k_par - 1, 1) if n - k_par - 1 > 0 else float("inf")
    at_bound = [k for k, v, a, b in zip(free, r.x, lb, ub) if (np.isfinite(a) and abs(v - a) < 1e-6 * max(1, abs(a))) or (np.isfinite(b) and abs(v - b) < 1e-6 * max(1, abs(b)))]
    values = {k: float(d[k]) for k in names}
    return Fit(names, values, fixed, se, cov, free, n, df, sse, math.sqrt(sigma2), aicc, lx, y, w, at_bound, ill, bool(r.success))


def t_ci(est, se, df, level=0.95):
    t = stats.t.ppf(0.5 + level / 2, df)
    return est - t * se, est + t * se


def profile_logc(ft: Fit, level=0.95, weights="none"):
    """Profile-likelihood interval for logc (4PL: the relative EC50). Returns (lo, hi);
    a side is None when the profile does not reach the cutoff inside the search range."""
    if "logc" in ft.fixed:
        return (ft.values["logc"],) * 2
    t = stats.t.ppf(0.5 + level / 2, ft.df)
    thr = ft.sse * (1.0 + t * t / ft.df)
    base = ft.values["logc"]
    lo_b, hi_b = _bounds("logc", ft.lx)

    def g(lc):
        fx = dict(ft.fixed)
        fx["logc"] = lc
        start = dict(ft.values)
        start["logc"] = lc
        try:
            f2 = fit(ft.lx, ft.y, ft.names, fx, weights, start=start)
            f3 = fit(ft.lx, ft.y, ft.names, fx, weights)
            return min(f2.sse, f3.sse) - thr
        except Exception:
            return float("nan")

    out = []
    for direction, limit in ((-1, lo_b), (1, hi_b)):
        step = 0.05
        a = base
        found = None
        x = base
        while True:
            x = x + direction * step
            if (direction < 0 and x < limit) or (direction > 0 and x > limit):
                break
            val = g(x)
            if math.isfinite(val) and val > 0:
                found = x
                break
            a = x
            step = min(step * 1.6, 0.5)
        if found is None:
            out.append(None)
        else:
            lo, hi = sorted((a, found))
            try:
                out.append(optimize.brentq(g, lo, hi, xtol=1e-7))
            except ValueError:
                out.append(None)
    return out[0], out[1]


def delta_se(ft: Fit, fn):
    """Standard error of fn(values) by the delta method over the free parameters."""
    if ft.cov is None:
        return float("nan")
    base = dict(ft.values)
    grad = []
    for k in ft.free:
        h = 1e-6 * max(1.0, abs(base[k]))
        up, dn = dict(base), dict(base)
        up[k] += h
        dn[k] -= h
        a, b = fn(up), fn(dn)
        if a is None or b is None:
            return float("nan")
        grad.append((a - b) / (2 * h))
    g = np.array(grad)
    return float(math.sqrt(max(g @ ft.cov @ g, 0.0)))


def fit_parallel(groups, names=NAMES4, fixed=None, weights="none"):
    """Joint fit of several groups sharing y0, yinf, h (and f) with a separate logc each.
    ``groups`` is a list of (lx, y). Returns dict with the shared fit, per-group logc,
    covariance and the pooled SSE."""
    fixed = dict(fixed or {})
    shared = [k for k in names if k != "logc" and k not in fixed]
    G = len(groups)
    lx_all = np.concatenate([g[0] for g in groups])
    y_all = np.concatenate([np.asarray(g[1], float) for g in groups])
    idx = np.concatenate([np.full(len(g[0]), i) for i, g in enumerate(groups)])
    w = _weights(y_all, weights)
    sw = np.sqrt(w)
    n = len(y_all)
    npar = len(shared) + G
    if n <= npar:
        raise ValueError("too few points for a shared-slope fit")
    lb = np.array([_bounds(k, lx_all)[0] for k in shared] + [_bounds("logc", lx_all)[0]] * G)
    ub = np.array([_bounds(k, lx_all)[1] for k in shared] + [_bounds("logc", lx_all)[1]] * G)

    def unpack(theta):
        d = dict(fixed)
        d.update(dict(zip(shared, theta[: len(shared)])))
        return d, theta[len(shared):]

    def resid(theta):
        d, lcs = unpack(theta)
        pred = model(lx_all, d["y0"], d["yinf"], lcs[idx], d["h"], d.get("f", 1.0))
        return sw * (y_all - pred)

    singles = [fit(g[0], g[1], names, fixed, weights) for g in groups]
    best = None
    for h0 in (0.7, 1.5, 3.0):
        base = {"y0": np.mean([s.values["y0"] for s in singles]), "yinf": np.mean([s.values["yinf"] for s in singles]), "h": h0, "f": 1.0}
        base.update(fixed)
        x0 = np.array([base[k] for k in shared] + [s.values["logc"] for s in singles], float)
        x0 = np.clip(x0, lb + 1e-9, ub - 1e-9)
        r = optimize.least_squares(resid, x0, bounds=(lb, ub), xtol=1e-12, ftol=1e-12, gtol=1e-12, max_nfev=2000)
        if best is None or r.cost < best.cost:
            best = r
    r = best
    sse = float(2 * r.cost)
    df = n - npar
    cov = np.linalg.pinv(r.jac.T @ r.jac) * (sse / df)
    d, lcs = unpack(r.x)
    return {"shared": {k: float(v) for k, v in d.items()}, "logc": [float(v) for v in lcs], "cov": cov, "n_shared": len(shared), "sse": sse, "df": df, "n": n, "npar": npar,
            "sse_separate": float(sum(s.sse for s in singles)), "npar_separate": int(sum(s.p for s in singles)), "singles": singles}

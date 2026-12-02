# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Multi-start least-squares fit with profile-likelihood identifiability for small ODE models.

Written for Biorouter. For one built-in model and one CSV of observations it

1. fits the free parameters from several seeded starts and reports how many starts reached
   the best answer (a single start can sit in a local minimum);
2. checks structural identifiability at the optimum from the singular values of the
   sensitivity matrix, and names the combination of parameters that is not determined;
3. profiles each parameter: fixes it on a grid, refits the others, and reads a likelihood
   interval from where the excess -2 log-likelihood crosses the chi-square threshold. An
   interval that never closes inside the bounds is reported as open (practically
   non-identifiable);
4. optionally fits on the early part of the series only and scores the rest (`fit_until`).

    python3 -I profile_likelihood.py spec.json --data obs.csv

spec.json: {"model": "decay"|"scaled_decay"|"biexp"|"sir_infected",
            "bounds": {"<param>": [low, high], ...}      (positive; searched on a log scale)
            "fixed": {...}                                (model constants, e.g. N and I0 for sir_infected)
            "sigma": null | number                        (known measurement SD; null estimates it)
            "starts": 12, "seed": 1, "grid": 25, "fit_until": null | time}
obs.csv:  header t,y ; one observation per row.

Noise model: independent Gaussian errors with constant SD. Say so in the report; change the
residual function if the data are counts (Poisson or negative binomial) and refit.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import csv
import json
import math
import sys

import numpy as np
from scipy.optimize import brentq, least_squares
from scipy.stats import chi2

import _dyn
from _dyn import BadInput


# ----------------------------------------------------------------- models

def m_decay(t, p, fixed):
    return p["A0"] * np.exp(-p["k"] * t)


def m_scaled_decay(t, p, fixed):
    # Only the product s * a0 reaches the data: a structural identifiability failure on purpose.
    return p["s"] * p["a0"] * np.exp(-p["k"] * t)


def m_biexp(t, p, fixed):
    return p["A"] * np.exp(-p["a"] * t) + p["B"] * np.exp(-p["b"] * t)


def m_sir_infected(t, p, fixed):
    N, I0 = fixed["N"], fixed["I0"]
    sol = _dyn.integrate(_dyn.sir, {"beta": p["beta"], "gamma": p["gamma"]}, [N - I0, I0, 0.0],
                         float(t.max()), rtol=1e-8, atol=1e-10, n_points=2001)
    return np.interp(t, sol.t, sol.y[1])


MODELS = {
    "decay": (m_decay, ["A0", "k"], []),
    "scaled_decay": (m_scaled_decay, ["s", "a0", "k"], []),
    "biexp": (m_biexp, ["A", "a", "B", "b"], []),
    "sir_infected": (m_sir_infected, ["beta", "gamma"], ["N", "I0"]),
}


def read_obs(path: _Path):
    t, y = [], []
    with path.open(newline="", encoding="utf-8") as fh:
        rdr = csv.DictReader(fh)
        if rdr.fieldnames is None or [c.strip() for c in rdr.fieldnames][:2] != ["t", "y"]:
            raise BadInput("the CSV header must start with t,y")
        for i, row in enumerate(rdr, start=2):
            try:
                t.append(float(row["t"]))
                y.append(float(row["y"]))
            except (TypeError, ValueError) as exc:
                raise BadInput(f"line {i}: t and y must be numbers") from exc
    t, y = np.asarray(t), np.asarray(y)
    if t.size < 4 or not np.isfinite(t).all() or not np.isfinite(y).all():
        raise BadInput("need at least 4 finite observations")
    if (np.diff(t) < 0).any():
        raise BadInput("t must not decrease")
    return t, y


class Problem:
    def __init__(self, spec, t, y):
        name = spec.get("model")
        if name not in MODELS:
            raise BadInput(f"model must be one of {sorted(MODELS)}")
        self.fn, self.names, needs = MODELS[name]
        self.name = name
        bounds = spec.get("bounds")
        if not isinstance(bounds, dict) or set(bounds) != set(self.names):
            raise BadInput(f"bounds must give exactly {self.names}")
        self.lo = np.empty(len(self.names))
        self.hi = np.empty(len(self.names))
        for i, n in enumerate(self.names):
            b = bounds[n]
            if (not isinstance(b, list) or len(b) != 2 or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in b)
                    or not 0 < b[0] < b[1] or not math.isfinite(b[1])):
                raise BadInput(f"bounds.{n} must be [low, high] with 0 < low < high")
            self.lo[i], self.hi[i] = math.log(b[0]), math.log(b[1])
        fixed = spec.get("fixed", {})
        if not isinstance(fixed, dict) or set(fixed) != set(needs):
            raise BadInput(f"fixed must give exactly {needs}")
        self.fixed = {k: _dyn.positive(f"fixed.{k}", v) for k, v in fixed.items()}
        sigma = spec.get("sigma")
        self.sigma = None if sigma is None else _dyn.positive("sigma", sigma)
        fit_until = spec.get("fit_until")
        if fit_until is None:
            self.t, self.y = t, y
            self.t_val = self.y_val = None
        else:
            cut = _dyn.positive("fit_until", fit_until)
            m = t <= cut
            if m.sum() < len(self.names) + 2 or (~m).sum() < 1:
                raise BadInput("fit_until leaves too few points to fit or none to validate")
            self.t, self.y, self.t_val, self.y_val = t[m], y[m], t[~m], y[~m]
        if self.t.size <= len(self.names):
            raise BadInput("need more observations than parameters")

    def predict(self, logp, t=None):
        p = dict(zip(self.names, np.exp(logp)))
        return self.fn(self.t if t is None else t, p, self.fixed)

    def residuals(self, logp):
        try:
            r = self.predict(logp) - self.y
        except RuntimeError:
            return np.full(self.y.shape, 1e6)
        return r / self.sigma if self.sigma else r

    def m2ll(self, rss_like):
        """-2 log-likelihood up to a constant, from the sum of squared (scaled) residuals."""
        n = self.y.size
        return float(rss_like) if self.sigma else float(n * math.log(max(rss_like, 1e-300) / n))


def fit(prob, starts, rng, free_mask=None, fixed_log=None, x_init=None):
    """Least squares in log space. free_mask False entries are held at fixed_log."""
    k = len(prob.names)
    free = np.ones(k, bool) if free_mask is None else free_mask
    base = np.zeros(k) if fixed_log is None else np.array(fixed_log, dtype=float)

    def expand(x):
        full = base.copy()
        full[free] = x
        return full

    best, results = None, []
    inits = [] if x_init is None else [np.asarray(x_init)[free]]
    for _ in range(starts):
        inits.append(rng.uniform(prob.lo[free], prob.hi[free]))
    for x0 in inits:
        try:
            sol = least_squares(lambda x: prob.residuals(expand(x)), x0, bounds=(prob.lo[free], prob.hi[free]),
                                xtol=1e-12, ftol=1e-12, gtol=1e-12, max_nfev=400)
        except (ValueError, FloatingPointError):
            continue
        cost = prob.m2ll(2 * sol.cost)
        results.append(cost)
        if best is None or cost < best[0]:
            best = (cost, expand(sol.x), sol)
    if best is None:
        raise RuntimeError("no start produced a fit")
    return best, np.asarray(results)


def sensitivity_check(prob, logp):
    """Singular values of the finite-difference Jacobian of the residuals with respect to log-parameters."""
    k = len(logp)
    cols = []
    for j in range(k):
        h = 1e-5
        up, dn = logp.copy(), logp.copy()
        up[j] += h
        dn[j] -= h
        cols.append((prob.residuals(up) - prob.residuals(dn)) / (2 * h))
    J = np.column_stack(cols)
    J = J / np.maximum(np.linalg.norm(J, axis=0), 1e-300)  # unit columns so scale does not hide a null direction
    _, s, vt = np.linalg.svd(J, full_matrices=False)
    return s, vt


def profile_point(prob, j, v, start, rng, m2ll_best):
    """Excess -2 log-likelihood with parameter j held at log-value v; returns (excess, refit)."""
    free = np.ones(len(prob.names), bool)
    free[j] = False
    base = np.array(start, dtype=float)
    base[j] = v
    if not free.any():
        return prob.m2ll(float(np.sum(prob.residuals(base) ** 2))) - m2ll_best, base
    (cost, x, _), _ = fit(prob, 1, rng, free_mask=free, fixed_log=base, x_init=base)
    return cost - m2ll_best, x


def profile(prob, best_log, j, grid, rng, m2ll_best, thresh):
    """Profile parameter j over its bounds. A coarse sweep, warm-started outward from the
    optimum, finds where the excess first passes the threshold on each side; the crossing is
    then located by root finding on refitted profile values, not by interpolation, because a
    profile is far from linear between coarse grid points. Returns the sweep and the two
    crossings (log-scale; None when the profile stays under the threshold up to the bound)."""
    cuts = []
    sweep = []
    for direction, end in ((+1, prob.hi[j]), (-1, prob.lo[j])):
        pts = np.linspace(best_log[j], end, grid // 2 + 2)[1:]
        prev_v, prev_x, prev_e = best_log[j], best_log.copy(), 0.0
        found = None
        for v in pts:
            e, x = profile_point(prob, j, v, prev_x, rng, m2ll_best)
            sweep.append((float(v), e))
            if e >= thresh:
                found = (prev_v, prev_x, v)
                break
            prev_v, prev_x = v, x
        if found is None:
            cuts.append(None)
            continue
        lo_v, lo_x, hi_v = found
        state = {"x": lo_x}

        def f(v):
            e, x = profile_point(prob, j, v, state["x"], rng, m2ll_best)
            if e < thresh:
                state["x"] = x
            return e - thresh

        a, b = (lo_v, hi_v) if direction > 0 else (hi_v, lo_v)
        cuts.append(float(brentq(f, a, b, xtol=1e-4, maxiter=40)))
    sweep.append((float(best_log[j]), 0.0))
    sweep.sort()
    return np.array(sweep), cuts[1], cuts[0]  # (sweep, low crossing, high crossing)


def analyse(spec, t, y):
    prob = Problem(spec, t, y)
    starts = int(_dyn.positive("starts", spec.get("starts", 12)))
    seed = spec.get("seed")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise BadInput("seed must be a non-negative integer")
    grid = int(_dyn.positive("grid", spec.get("grid", 25)))
    rng_fit, rng_prof = _dyn.seeds(seed, 2)
    findings: list[str] = []
    (cost, logp, _), all_costs = fit(prob, starts, rng_fit)
    agree = int(np.sum(np.abs(all_costs - cost) <= 1e-6 * max(1.0, abs(cost)) + 1e-6))
    report = {"model": prob.name, "n_obs": int(prob.y.size), "seed": seed, "starts": starts,
              "best_m2ll": cost, "starts_reaching_best": agree,
              "estimate": dict(zip(prob.names, np.exp(logp).tolist()))}
    if agree < max(2, starts // 4):
        findings.append(f"only {agree} of {starts} starts reached the best fit; the surface is rugged, "
                        "raise the starts or tighten the bounds")
    # Residuals: a fit is not credible while they have structure.
    r = prob.predict(logp) - prob.y
    rss = float(np.sum(r ** 2))
    report["rmse"] = math.sqrt(rss / r.size)
    sd_hat = prob.sigma or math.sqrt(rss / max(r.size - len(prob.names), 1))
    report["sigma_used"] = sd_hat
    if r.size >= 8:
        signs = np.sign(r)
        runs = 1 + int(np.sum(signs[1:] != signs[:-1]))
        report["residual_sign_runs"] = runs
        if runs < r.size / 4:
            findings.append("residuals come in long runs of one sign; the model does not follow the data")
    structural: set[str] = set()
    s, vt = sensitivity_check(prob, logp)
    report["sensitivity_singular_values"] = s.tolist()
    ratio = float(s[-1] / s[0])
    report["sensitivity_ratio"] = ratio
    if ratio < 1e-6:
        combo = {n: round(float(c), 3) for n, c in zip(prob.names, vt[-1]) if abs(c) > 0.05}
        report["undetermined_direction_in_log_parameters"] = combo
        structural = set(combo)
        findings.append(f"structural problem: the smallest sensitivity direction is {ratio:.1e} of the largest; "
                        f"only a combination of parameters is determined (weights on log-parameters: {combo})")
    thresh = float(chi2.ppf(0.95, 1))
    prof = {}
    for j, n in enumerate(prob.names):
        sweep, lo, hi = profile(prob, logp, j, grid, rng_prof, cost, thresh)
        ys = sweep[:, 1]
        entry = {"estimate": math.exp(logp[j]),
                 "ci95_low": None if lo is None else math.exp(lo),
                 "ci95_high": None if hi is None else math.exp(hi),
                 "profile_max_excess": float(ys.max())}
        entry["set_by_bounds"] = n in structural
        entry["open_low"] = bool(lo is None and logp[j] - prob.lo[j] > 1e-9)
        entry["open_high"] = bool(hi is None and prob.hi[j] - logp[j] > 1e-9)
        if n in structural:
            findings.append(f"{n}: not identifiable on its own; any interval printed for it is set by the "
                            "search bounds, not by the data")
        elif entry["open_low"] or entry["open_high"]:
            side = " and ".join(s for s, f in (("below", entry["open_low"]), ("above", entry["open_high"])) if f)
            findings.append(f"{n}: the 95% profile interval does not close {side} inside the bounds "
                            "(practically non-identifiable with these data)")
        prof[n] = entry
    report["profile"] = prof
    report["profile_threshold_m2ll"] = thresh
    if prob.t_val is not None:
        pred = prob.predict(logp, prob.t_val)
        v = pred - prob.y_val
        report["validation"] = {"n": int(v.size), "rmse": float(math.sqrt(np.mean(v ** 2))),
                                "fit_rmse": report["rmse"]}
        if report["validation"]["rmse"] > 3 * max(sd_hat, 1e-12):
            findings.append("validation error is more than three times the noise level; the fit does not "
                            "carry over to the held-out window")
    return report, findings


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("spec", type=_Path)
    p.add_argument("--data", type=_Path, required=True)
    args = p.parse_args(argv)
    try:
        spec = _dyn.read_json_object(args.spec.read_text(encoding="utf-8"))
        t, y = read_obs(args.data)
        report, findings = analyse(spec, t, y)
    except (BadInput, OSError, KeyError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return _dyn.EXIT_BAD_INPUT
    print(json.dumps(report, indent=2))
    return _dyn.finish(findings)


if __name__ == "__main__":
    sys.exit(main())

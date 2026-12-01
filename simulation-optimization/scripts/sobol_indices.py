#!/usr/bin/env python3
"""Variance-based global sensitivity indices with bootstrap intervals and a convergence table.

A small, readable cross-check for a Sobol analysis (first-order index by the Saltelli 2010
estimator, total-order index by the Jansen estimator, plain Monte Carlo sampling). Use it to
see how indices settle as the sample grows, or to confirm a library run on a cheap model.
For production work on an expensive model use SALib (see references/global-sensitivity-analysis.md).
Needs numpy. No network.

Usage:
  python3 -I sobol_indices.py demo        # Ishigami function, convergence table
  python3 -I sobol_indices.py selftest    # asserts the known Ishigami answers

In your own code:
  from sobol_indices import sobol_indices
  res = sobol_indices(model, bounds=[(0, 1), (0, 1)], n=4096, seed=1)
  # model takes an (n, d) array and returns an (n,) array
"""
import sys

import numpy as np


def sobol_indices(model, bounds, n, seed=0, n_boot=200):
    """Return dict with S1, ST and 95 percent bootstrap half widths (arrays of length d).

    Cost: n * (d + 2) model evaluations.
    """
    rng = np.random.default_rng(seed)
    bounds = np.asarray(bounds, dtype=float)
    d = len(bounds)
    lo, hi = bounds[:, 0], bounds[:, 1]
    A = lo + (hi - lo) * rng.random((n, d))
    B = lo + (hi - lo) * rng.random((n, d))
    fA, fB = np.asarray(model(A), float), np.asarray(model(B), float)
    fAB = np.empty((d, n))
    for i in range(d):
        ABi = A.copy()
        ABi[:, i] = B[:, i]
        fAB[i] = np.asarray(model(ABi), float)
    if not (np.isfinite(fA).all() and np.isfinite(fB).all() and np.isfinite(fAB).all()):
        raise ValueError("the model returned NaN or inf; fix the model or its bounds first")

    def estimate(idx):
        a, b, ab = fA[idx], fB[idx], fAB[:, idx]
        var = np.var(np.concatenate([a, b]), ddof=1)
        if var == 0:
            raise ValueError("the output does not vary over the bounds; there is nothing to apportion")
        s1 = np.mean(b * (ab - a), axis=1) / var
        st = 0.5 * np.mean((a - ab) ** 2, axis=1) / var
        return s1, st

    s1, st = estimate(np.arange(n))
    boots = [estimate(rng.integers(0, n, n)) for _ in range(n_boot)]
    s1_ci = 1.96 * np.std([b[0] for b in boots], axis=0)
    st_ci = 1.96 * np.std([b[1] for b in boots], axis=0)
    return {"S1": s1, "S1_ci": s1_ci, "ST": st, "ST_ci": st_ci, "evaluations": n * (d + 2)}


def ishigami(x, a=7.0, b=0.1):
    return np.sin(x[:, 0]) + a * np.sin(x[:, 1]) ** 2 + b * x[:, 2] ** 4 * np.sin(x[:, 0])


ISHIGAMI_BOUNDS = [(-np.pi, np.pi)] * 3
# Analytic values for a=7, b=0.1.
ISHIGAMI_S1 = np.array([0.3139, 0.4424, 0.0])
ISHIGAMI_ST = np.array([0.5576, 0.4424, 0.2437])


def convergence_table(model, bounds, sizes, seed=0):
    print(f"{'N':>8} {'evals':>9}  " + "  ".join(f"S1[{i}] +/- ci    ST[{i}] +/- ci" for i in range(len(bounds))))
    out = None
    for n in sizes:
        out = sobol_indices(model, bounds, n, seed=seed)
        cells = [f"{out['S1'][i]:6.3f} {out['S1_ci'][i]:5.3f}  {out['ST'][i]:6.3f} {out['ST_ci'][i]:5.3f}" for i in range(len(bounds))]
        print(f"{n:>8} {out['evaluations']:>9}  " + "   ".join(cells))
    return out


def selftest():
    out = sobol_indices(ishigami, ISHIGAMI_BOUNDS, 2 ** 15, seed=3)
    for name, got, want, ci in (("S1", out["S1"], ISHIGAMI_S1, out["S1_ci"]), ("ST", out["ST"], ISHIGAMI_ST, out["ST_ci"])):
        err = np.abs(got - want)
        assert np.all(err < np.maximum(3 * ci, 0.03)), f"{name} off: got {got}, want {want}, ci {ci}"
    # an inert input must have ST near zero and its S1 interval must cover zero
    inert = lambda x: x[:, 0] + 2 * x[:, 1]
    r = sobol_indices(inert, [(0, 1)] * 3, 2 ** 13, seed=5)
    assert r["ST"][2] < 0.02 and abs(r["S1"][2]) <= max(r["S1_ci"][2], 0.02), r
    # a constant model is refused, not divided by zero
    try:
        sobol_indices(lambda x: np.ones(len(x)), [(0, 1)] * 2, 256)
    except ValueError:
        pass
    else:
        raise AssertionError("constant model accepted")
    print("selftest: 3 checks passed")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "selftest":
        selftest()
    elif len(sys.argv) == 2 and sys.argv[1] == "demo":
        convergence_table(ishigami, ISHIGAMI_BOUNDS, [2 ** 8, 2 ** 10, 2 ** 12, 2 ** 14])
        print("analytic S1:", ISHIGAMI_S1, " ST:", ISHIGAMI_ST)
    else:
        print(__doc__)
        sys.exit(2)

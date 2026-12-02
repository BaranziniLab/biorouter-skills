#!/usr/bin/env python3
"""A small, complete simulation study in the ADEMP layout, on invented data.

Aims:        does a model-based standard error give honest intervals for a
             regression slope when the errors are skewed or the variance grows
             with x, and does a heteroskedasticity-robust (HC3) error fix it?
Data-generating mechanisms: y = 1 + 0.5 x + e, x standard normal, with
             normal, skewed (centred exponential) or heteroskedastic errors.
Estimand:    the slope, true value 0.5.
Methods:     ordinary least squares with the classical standard error, and with
             the HC3 robust standard error; both use t intervals.
Performance: bias, empirical SE, mean model SE, coverage of the 95% interval,
             rejection rate of H0: slope = 0, and mean squared error, each with
             its Monte Carlo standard error (MCSE).

Seeding: one master seed becomes a SeedSequence; each scenario gets a spawned
child and each replication a spawned grandchild, fixed before any work starts, so
the table is identical for any number of worker processes and any run order.

Usage:
  python3 -I ademp_simulation.py --reps 2000 --seed 20261201 --workers 2
  python3 -I ademp_simulation.py --reps 200 --json out.json

The Monte Carlo formulas follow Morris, White and Crowther (2019), Statistics in
Medicine 38:2074-2102, Table 6.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import stats

TRUE_SLOPE = 0.5
METHODS = ("ols_classical", "ols_hc3")
ERROR_KINDS = ("normal", "skewed", "heteroskedastic")


def make_data(rng: np.random.Generator, n: int, kind: str):
    """One dataset from the data-generating mechanism."""
    x = rng.standard_normal(n)
    if kind == "normal":
        e = rng.standard_normal(n)
    elif kind == "skewed":
        e = rng.exponential(1.0, n) - 1.0  # mean 0, variance 1
    elif kind == "heteroskedastic":
        e = rng.standard_normal(n) * np.exp(0.5 * np.abs(x))
    else:
        raise ValueError(f"unknown error kind {kind!r}")
    return x, 1.0 + TRUE_SLOPE * x + e


def fit_ols(x: np.ndarray, y: np.ndarray):
    """Slope, classical SE, HC3 SE and residual degrees of freedom."""
    n = len(x)
    X = np.column_stack([np.ones(n), x])
    xtx_inv = np.linalg.inv(X.T @ X)
    beta = xtx_inv @ X.T @ y
    resid = y - X @ beta
    df = n - 2
    s2 = float(resid @ resid) / df
    se_classical = math.sqrt(s2 * xtx_inv[1, 1])
    h = np.einsum("ij,jk,ik->i", X, xtx_inv, X)  # leverages
    w = (resid / (1.0 - h)) ** 2
    meat = (X * w[:, None]).T @ X
    cov_hc3 = xtx_inv @ meat @ xtx_inv
    return float(beta[1]), se_classical, math.sqrt(cov_hc3[1, 1]), df


def one_replication(seed_seq: np.random.SeedSequence, n: int, kind: str):
    """Fit both methods to one invented dataset; return a row per method."""
    rng = np.random.default_rng(seed_seq)
    x, y = make_data(rng, n, kind)
    est, se_c, se_r, df = fit_ols(x, y)
    tcrit = stats.t.ppf(0.975, df)
    rows = []
    for name, se in (("ols_classical", se_c), ("ols_hc3", se_r)):
        if not (math.isfinite(est) and math.isfinite(se) and se > 0):
            rows.append((name, None))  # a failure is recorded, never dropped
            continue
        lo, hi = est - tcrit * se, est + tcrit * se
        rows.append((name, (est, se, lo <= TRUE_SLOPE <= hi, not (lo <= 0.0 <= hi))))
    return rows


def run_chunk(args):
    seeds, n, kind = args
    return [one_replication(s, n, kind) for s in seeds]


def summarize(values, B_total):
    """Performance measures and their MCSEs for one method in one scenario."""
    ok = [v for v in values if v is not None]
    B = len(ok)
    est = np.array([v[0] for v in ok])
    se = np.array([v[1] for v in ok])
    cover = np.array([v[2] for v in ok], float)
    reject = np.array([v[3] for v in ok], float)
    err = est - TRUE_SLOPE
    bias = float(err.mean())
    emp_se = float(est.std(ddof=1))
    mod_se = math.sqrt(float((se**2).mean()))
    mse = float((err**2).mean())
    p = float(cover.mean())
    return {
        "reps": B_total,
        "failures": B_total - B,
        "bias": bias,
        "bias_mcse": emp_se / math.sqrt(B),
        "emp_se": emp_se,
        "emp_se_mcse": emp_se / math.sqrt(2 * (B - 1)),
        "mod_se": mod_se,
        "mod_se_mcse": math.sqrt(float((se**2).var(ddof=1)) / (4 * B * mod_se**2)),
        "coverage": p,
        "coverage_mcse": math.sqrt(p * (1 - p) / B),
        "rejection": float(reject.mean()),
        "rejection_mcse": math.sqrt(float(reject.mean()) * (1 - float(reject.mean())) / B),
        "mse": mse,
        "mse_mcse": math.sqrt(float(((err**2 - mse) ** 2).sum()) / (B * (B - 1))),
    }


def reps_needed(proportion: float, target_mcse: float) -> int:
    """Replications so that a proportion's MCSE is at most target_mcse."""
    return math.ceil(round(proportion * (1 - proportion) / target_mcse**2, 6))


def run_study(master_seed: int, reps: int, sizes, kinds, workers: int = 1, chunk: int = 250):
    root = np.random.SeedSequence(master_seed)
    scenarios = [(n, k) for k in kinds for n in sizes]
    scen_seeds = root.spawn(len(scenarios))
    results = []
    executor = ProcessPoolExecutor(max_workers=workers) if workers > 1 else None
    try:
        for (n, kind), ss in zip(scenarios, scen_seeds):
            rep_seeds = ss.spawn(reps)  # fixed before any replication runs
            jobs = [(rep_seeds[i : i + chunk], n, kind) for i in range(0, reps, chunk)]
            parts = list(executor.map(run_chunk, jobs)) if executor else [run_chunk(j) for j in jobs]
            rows = [r for part in parts for r in part]
            for m_idx, method in enumerate(METHODS):
                vals = [rep[m_idx][1] for rep in rows]
                results.append({"n": n, "errors": kind, "method": method, **summarize(vals, reps)})
    finally:
        if executor:
            executor.shutdown()
    return {"master_seed": master_seed, "reps": reps, "true_slope": TRUE_SLOPE, "results": results}


def render(study) -> str:
    head = f"{'errors':<16}{'n':>5}  {'method':<14}{'bias (mcse)':>18}{'emp SE':>9}{'mod SE':>9}{'cover (mcse)':>17}{'fail':>6}"
    lines = [head, "-" * len(head)]
    for r in study["results"]:
        lines.append(
            f"{r['errors']:<16}{r['n']:>5}  {r['method']:<14}"
            f"{r['bias']:>10.4f} ({r['bias_mcse']:.4f})"
            f"{r['emp_se']:>9.4f}{r['mod_se']:>9.4f}"
            f"{r['coverage']:>9.3f} ({r['coverage_mcse']:.3f})"
            f"{r['failures']:>6}"
        )
    lines.append(
        f"master seed {study['master_seed']}, {study['reps']} replications per scenario; "
        f"coverage MCSE at 0.95 is {math.sqrt(0.95 * 0.05 / study['reps']):.4f}"
    )
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=20261201)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--sizes", type=int, nargs="+", default=[30, 100])
    ap.add_argument("--errors", nargs="+", default=list(ERROR_KINDS), choices=ERROR_KINDS)
    ap.add_argument("--json", help="write the full results to this file")
    ap.add_argument("--reps-needed", nargs=2, type=float, metavar=("P", "MCSE"),
                    help="print the replications a proportion P needs for the given MCSE and exit")
    a = ap.parse_args(argv)
    if a.reps_needed:
        print(reps_needed(a.reps_needed[0], a.reps_needed[1]))
        return 0
    if a.reps < 10:
        ap.error("--reps must be at least 10")
    study = run_study(a.seed, a.reps, a.sizes, a.errors, a.workers)
    print(render(study))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(study, fh, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())

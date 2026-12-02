#!/usr/bin/env python3
"""Convergence checks for one or more MD observable time series.

Reads plain numeric columns (one value per frame, or time and value) and reports,
per series: mean, block-averaging standard error by block size, the integrated
autocorrelation time, the effective number of independent samples, and a
first-half versus second-half drift check. With two or more series (independent
replicates) it also compares the replicate means.

Usage:
  python3 convergence_check.py --demo
  python3 convergence_check.py --selftest
  python3 convergence_check.py rep1.dat rep2.dat rep3.dat [--column N] [--skip K] [--dt PS]

Only numpy is needed. Nothing is written and no network is used.
"""
import argparse
import sys

import numpy as np


def load_series(path, column, skip):
    data = np.loadtxt(path, comments=("#", "@"), ndmin=2)
    if data.shape[0] <= skip + 8:
        raise SystemExit(f"{path}: too few rows after skipping {skip}")
    col = column if column is not None else data.shape[1] - 1
    if not 0 <= col < data.shape[1]:
        raise SystemExit(f"{path}: column {col} not present")
    x = data[skip:, col].astype(float)
    if not np.all(np.isfinite(x)):
        raise SystemExit(f"{path}: non-finite values")
    return x


def block_sem(x, n_blocks_list=None):
    """Standard error of the mean from non-overlapping blocks, for several block counts."""
    n = len(x)
    out = []
    counts = n_blocks_list or [b for b in (200, 100, 50, 25, 10, 5) if n // b >= 2]
    for b in counts:
        size = n // b
        if size < 2 or b < 2:
            continue
        means = x[: size * b].reshape(b, size).mean(axis=1)
        out.append((size, b, means.std(ddof=1) / np.sqrt(b)))
    return out


def autocorr_time(x):
    """Integrated autocorrelation time in frames (Sokal automatic window, c=5)."""
    x = np.asarray(x, float) - np.mean(x)
    n = len(x)
    f = np.fft.rfft(x, n=2 * n)
    acf = np.fft.irfft(f * np.conj(f))[:n]
    if acf[0] == 0:
        return float("nan")
    acf /= acf[0]
    taus = 2.0 * np.cumsum(acf) - 1.0
    for m in range(len(taus)):
        if m >= 5.0 * taus[m]:
            return float(max(taus[m], 1.0))
    return float(max(taus[-1], 1.0))


def analyse(x):
    n = len(x)
    tau = autocorr_time(x)
    h = n // 2
    a, b = x[:h], x[h:]
    sem_naive = x.std(ddof=1) / np.sqrt(n)
    sem_auto = x.std(ddof=1) * np.sqrt(tau / n)
    # A trend inflates the autocorrelation time, so judge drift with the time of the
    # series after a straight line is removed.
    t = np.arange(n)
    resid = x - np.polyval(np.polyfit(t, x, 1), t)
    tau_d = autocorr_time(resid)
    se_pooled = np.sqrt(a.var(ddof=1) * (tau_d / h) + b.var(ddof=1) * (tau_d / (n - h)))
    drift = (b.mean() - a.mean()) / se_pooled if se_pooled > 0 else 0.0
    return {
        "n": n,
        "mean": float(x.mean()),
        "sd": float(x.std(ddof=1)),
        "tau_frames": tau,
        "n_eff": float(n / tau),
        "sem_naive": float(sem_naive),
        "sem_autocorr": float(sem_auto),
        "blocks": block_sem(x),
        "drift_z": float(drift),
    }


def report(name, r, dt):
    print(f"== {name}")
    print(f"  frames {r['n']}  mean {r['mean']:.4g}  sd {r['sd']:.4g}")
    t = r["tau_frames"]
    extra = f" ({t * dt:.4g} ps)" if dt else ""
    print(f"  autocorrelation time {t:.1f} frames{extra}  effective samples {r['n_eff']:.1f}")
    print(f"  standard error: naive {r['sem_naive']:.4g}  from autocorrelation {r['sem_autocorr']:.4g}")
    print("  block averaging (block length in frames, blocks, standard error):")
    for size, b, s in r["blocks"]:
        print(f"    {size:8d} {b:5d} {s:.4g}")
    flag = "possible drift" if abs(r["drift_z"]) > 2 else "no clear drift"
    print(f"  first half versus second half: z = {r['drift_z']:.2f} ({flag})")
    if r["n_eff"] < 20:
        print("  WARNING: fewer than 20 effective samples; do not report this mean as converged")


def compare(results):
    means = np.array([r["mean"] for r in results])
    sems = np.array([r["sem_autocorr"] for r in results])
    k = len(means)
    print(f"== {k} replicates")
    print(f"  replicate means: {', '.join(f'{m:.4g}' for m in means)}")
    grand = means.mean()
    spread = means.std(ddof=1)
    print(f"  mean of replicate means {grand:.4g}  standard deviation between replicates {spread:.4g}")
    print(f"  mean within-replicate standard error {sems.mean():.4g}")
    if spread > 3 * sems.mean():
        print("  WARNING: replicates differ by more than their own error bars suggest; the runs are not sampling the same distribution (or are not long enough)")
    else:
        print("  replicate means agree within their error bars")
    print(f"  uncertainty to report: standard error across replicates {spread / np.sqrt(k):.4g} (k={k})")


def ar1(n, tau, rng, mean=0.0, sd=1.0):
    phi = np.exp(-1.0 / tau)
    e = rng.normal(size=n) * np.sqrt(1 - phi * phi)
    x = np.empty(n)
    x[0] = rng.normal()
    for i in range(1, n):
        x[i] = phi * x[i - 1] + e[i]
    return mean + sd * x


def demo():
    rng = np.random.default_rng(7)
    reps = [ar1(20000, 50.0, rng, mean=1.5, sd=0.2) for _ in range(3)]
    for i, x in enumerate(reps, 1):
        report(f"invented replicate {i}", analyse(x), 10.0)
    compare([analyse(x) for x in reps])
    drifting = ar1(20000, 50.0, rng, 1.5, 0.2) + np.linspace(0, 1.0, 20000)
    report("invented drifting series", analyse(drifting), 10.0)


def selftest():
    rng = np.random.default_rng(1)
    x = ar1(100000, 40.0, rng)
    tau = autocorr_time(x)
    assert 65 < tau < 100, tau  # 1 + 2*sum(rho) = (1+phi)/(1-phi), about 80 here
    white = rng.normal(size=20000)
    assert autocorr_time(white) < 2.0
    r = analyse(x)
    assert abs(r["drift_z"]) < 3.5, r["drift_z"]
    blocks = r["blocks"]
    assert blocks[-1][2] > blocks[0][2], "block error should grow with block length for correlated data"
    d = analyse(ar1(20000, 40.0, rng) + np.linspace(0, 2.0, 20000))
    assert abs(d["drift_z"]) > 2, d["drift_z"]
    print("selftest ok")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="*")
    p.add_argument("--column", type=int, default=None, help="0-based column to analyse (default: last)")
    p.add_argument("--skip", type=int, default=0, help="frames to discard as equilibration")
    p.add_argument("--dt", type=float, default=None, help="time between frames, ps, for reporting")
    p.add_argument("--demo", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        return selftest()
    if a.demo:
        return demo()
    if not a.files:
        p.error("give one or more files, or --demo / --selftest")
    results = []
    for f in a.files:
        r = analyse(load_series(f, a.column, a.skip))
        report(f, r, a.dt)
        results.append(r)
    if len(results) > 1:
        compare(results)


if __name__ == "__main__":
    sys.exit(main())

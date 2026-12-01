#!/usr/bin/env python3
"""Compare two runs, models or settings scored on the same units, with an interval and an honest test.

Input is a CSV with a header row `unit,a,b`: one row per independent unit that both runs were scored on
(a cross-validation fold, a seed, a patient, a held-out site). Column a is run A's score, column b is run B's.
The comparison is paired: it works on the per-unit difference b - a.

  python compare_runs.py scores.csv
  python compare_runs.py scores.csv --lower-is-better
  python compare_runs.py scores.csv --cv-test-fraction 0.2      # the units are folds of one data set

It prints one JSON object: the mean difference, a bootstrap interval over units, a sign-flip permutation p
value, wins and losses, the paired effect size, and the smallest mean difference this many units could have
detected with about 80% power. With --cv-test-fraction it adds the variance-corrected t interval that allows for
folds sharing training data. Needs numpy only.
"""
import argparse
import csv
import json
import math
import sys

import numpy as np


def read_pairs(path):
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows or not {"unit", "a", "b"} <= set(rows[0]):
        sys.exit("the CSV needs a header row with the columns unit,a,b and at least one data row")
    units, a, b = [], [], []
    for i, r in enumerate(rows, start=2):
        try:
            x, y = float(r["a"]), float(r["b"])
        except (TypeError, ValueError):
            sys.exit(f"line {i}: a and b must be numbers")
        if not (math.isfinite(x) and math.isfinite(y)):
            sys.exit(f"line {i}: a and b must be finite; fix or drop the unit")
        units.append(r["unit"])
        a.append(x)
        b.append(y)
    if len(set(units)) != len(units):
        sys.exit("unit names must be unique: a repeated unit means the rows are not independent")
    return np.array(a), np.array(b)


def _betacf(a, b, x):
    """Continued fraction for the regularised incomplete beta function (Lentz's method)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-14:
            break
    return h


def _betainc(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def t_cdf(t, df):
    x = df / (df + t * t)
    tail = 0.5 * _betainc(df / 2.0, 0.5, x)
    return 1.0 - tail if t > 0 else tail


def t_quantile(p, df):
    """Student t quantile by bisection on the CDF (p in (0.5, 1))."""
    lo, hi = 0.0, 1.0
    while t_cdf(hi, df) < p:
        hi *= 2
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_cdf(mid, df) < p else (lo, mid)
    return (lo + hi) / 2


def sign_flip_p(d, rng, draws=20000):
    """Two-sided p for 'the mean paired difference is zero', flipping the sign of each unit's difference."""
    n = len(d)
    observed = abs(d.mean())
    eps = 1e-12 * max(1.0, np.abs(d).max())
    if n <= 15:
        signs = ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1) * 2 - 1
        means = np.abs((signs * d).mean(axis=1))
        return float(np.mean(means >= observed - eps)), "exact"
    signs = rng.choice([-1.0, 1.0], size=(draws, n))
    means = np.abs((signs * d).mean(axis=1))
    return float((1 + np.sum(means >= observed - eps)) / (draws + 1)), f"{draws} random sign flips"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", help="CSV with columns unit,a,b")
    ap.add_argument("--lower-is-better", action="store_true", help="for losses and errors: a positive gain means b is lower")
    ap.add_argument("--resamples", type=int, default=10000, help="bootstrap resamples (default 10000)")
    ap.add_argument("--level", type=float, default=0.95, help="interval level (default 0.95)")
    ap.add_argument("--cv-test-fraction", type=float, help="test size over total size when the units are folds of one data set (for 5-fold, 0.2)")
    ap.add_argument("--gain-of-interest", type=float, help="the smallest gain that would matter, in the score's own units; lets the reading say underpowered or no meaningful difference")
    ap.add_argument("--seed", type=int, default=0)
    o = ap.parse_args()
    if not 0 < o.level < 1:
        ap.error("--level must be between 0 and 1")
    if o.cv_test_fraction is not None and not 0 < o.cv_test_fraction < 1:
        ap.error("--cv-test-fraction must be between 0 and 1")
    if o.gain_of_interest is not None and not (math.isfinite(o.gain_of_interest) and o.gain_of_interest > 0):
        ap.error("--gain-of-interest must be a positive number")
    a, b = read_pairs(o.csv)
    n = len(a)
    if n < 3:
        sys.exit(f"{n} paired unit(s) cannot support an interval or a test; score more units (at least 5, ideally 10 or more)")
    sign = -1.0 if o.lower_is_better else 1.0
    d = sign * (b - a)  # positive means B is better
    rng = np.random.default_rng(o.seed)
    mean, sd = float(d.mean()), float(d.std(ddof=1))
    idx = rng.integers(0, n, size=(o.resamples, n))
    boots = d[idx].mean(axis=1)
    lo, hi = np.quantile(boots, [(1 - o.level) / 2, 1 - (1 - o.level) / 2])
    p, how = sign_flip_p(d, rng)
    se = sd / math.sqrt(n)
    out = {
        "n_units": n,
        "mean_a": float(a.mean()), "mean_b": float(b.mean()),
        "direction": "positive gain means B is better" + (" (lower is better)" if o.lower_is_better else ""),
        "mean_gain_b_over_a": mean, "sd_of_gain": sd,
        "bootstrap_interval": {"level": o.level, "low": float(lo), "high": float(hi)},
        "sign_flip_p": {"two_sided": p, "method": how},
        "b_better_on": int(np.sum(d > 0)), "a_better_on": int(np.sum(d < 0)), "tied": int(np.sum(d == 0)),
        "paired_effect_size_dz": float(mean / sd) if sd > 1e-12 else None,
        "smallest_gain_detectable_80pct_power": float((1.96 + 0.84) * se),
    }
    if o.cv_test_fraction is not None:
        ratio = o.cv_test_fraction / (1 - o.cv_test_fraction)
        se_c = math.sqrt(sd ** 2 * (1.0 / n + ratio))
        q = t_quantile(1 - (1 - o.level) / 2, n - 1)
        out["variance_corrected_t"] = {
            "se": se_c, "df": n - 1,
            "interval": {"level": o.level, "low": mean - q * se_c, "high": mean + q * se_c},
            "note": "allows for folds that share training data; this interval is wider than a plain paired t interval",
        }
    notes = []
    if n < 10:
        notes.append(f"only {n} units: the bootstrap interval is optimistic at this size; trust the sign-flip p and the wins count more")
    if sd <= 1e-12:
        notes.append("every unit shows the same gain; check that the two columns really come from independent runs")
    if notes:
        out["notes"] = notes
    pct = int(o.level * 100)
    if o.cv_test_fraction is not None:
        vc = out["variance_corrected_t"]
        ilo, ihi = vc["interval"]["low"], vc["interval"]["high"]
        label = f"{pct}% variance-corrected t interval (folds share training data)"
        detectable = (1.96 + 0.84) * vc["se"]
        vc["smallest_gain_detectable_80pct_power"] = float(detectable)
    else:
        ilo, ihi = float(lo), float(hi)
        label = f"{pct}% bootstrap interval"
        detectable = out["smallest_gain_detectable_80pct_power"]
    text = (f"B minus A (positive is better for B): {mean:+.4g}, {label} [{ilo:+.4g}, {ihi:+.4g}], "
            f"B better on {out['b_better_on']} of {n} units. ")
    if ilo <= 0 <= ihi:
        text += (f"The interval includes zero. The smallest gain these units could detect with about 80% power is "
                 f"{detectable:.4g}. ")
        if o.gain_of_interest is None:
            text += ("If the gain you care about is smaller than that, call this underpowered, not no difference; "
                     "if it is larger and the interval is narrow, no meaningful difference is supportable.")
        elif detectable > o.gain_of_interest:
            text += f"That is larger than the gain of interest ({o.gain_of_interest:.4g}), so call this underpowered, not no difference."
        else:
            text += f"That is no larger than the gain of interest ({o.gain_of_interest:.4g}), so no meaningful difference is supportable."
    else:
        text += "The interval excludes zero."
        if o.cv_test_fraction is not None:
            text += " The plain bootstrap interval is "
            text += (f"[{float(lo):+.4g}, {float(hi):+.4g}] and is too narrow for folds; judge by the corrected interval.")
    out["reading"] = text
    print(json.dumps(out, indent=1, allow_nan=False))


if __name__ == "__main__":
    main()

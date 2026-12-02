#!/usr/bin/env python3
"""Exact permutation statistics for single-person (n-of-1) and short time series.

Adapted for Biorouter from glebis/claude-skills, rigorous-experiments/scripts/perm_stats.py
at commit 6ad40256007c8085389440616fb3bfdc63cdbe61 (MIT, Copyright (c) 2025-2026 Gleb Kalinin;
licence text in the skill's LICENSE-UPSTREAM). Changes: the shift-universe guards are
parameters instead of constants; Benjamini-Hochberg gains the Yekutieli correction for
dependent tests; an AR(1) prewhitened correlation was added; the docstrings and the
self-check at the bottom were written for Biorouter.

Series are calendar-aligned lists with None for a day with no observation. The tests
enumerate EVERY circular shift of the full calendar and re-apply the joint missingness
mask at each shift. Two reasons, both learned the hard way: sampled shifts invent
precision a short series does not have, and shifting a series with the gaps squeezed
out breaks the timeline.

The smallest p a series of n days can give is 1 / n. If that is not small enough for the
claim, the series cannot support the claim, and the right output is "unpowered".

Run `python3 -I perm_stats.py` for a self-check on invented data.
"""

from __future__ import annotations

import numpy as np


def to_arr(series):
    return np.array([np.nan if v is None else v for v in series], float)


def masked_r(x, y, min_pairs=8):
    """Pearson r over jointly observed entries; (None, n) when too few or constant."""
    m = ~(np.isnan(x) | np.isnan(y))
    n = int(m.sum())
    if n < min_pairs:
        return None, n
    xs, ys = x[m], y[m]
    if xs.std() == 0 or ys.std() == 0:
        return None, n
    return float(np.corrcoef(xs, ys)[0, 1]), n


def exact_circ_p(x, y, min_shifts=12, min_pairs=8):
    """Correlation r and an exact circular-shift p over the full calendar.

    Returns (r, p, n_pairs). p is None when fewer than `min_shifts` usable shifts exist:
    the test is then unpowered and must be reported as such, not replaced by a sampled test.
    Pass the COMPLETE series as y so each series keeps its own missing days.
    """
    x, y = to_arr(x), to_arr(y)
    r_obs, n = masked_r(x, y, min_pairs)
    if r_obs is None:
        return None, None, n
    count = total = 0
    for k in range(1, len(y)):
        r, _ = masked_r(x, np.roll(y, k), min_pairs)
        if r is None:
            continue
        total += 1
        if abs(r) >= abs(r_obs) - 1e-12:
            count += 1
    if total < min_shifts:
        return r_obs, None, n
    return r_obs, (count + 1) / (total + 1), n


def exact_event_diff(indicator, values, step=1, min_group=5, min_shifts=20):
    """Mean(values | event) - mean(values | no event), in SD units, with an exact
    circular-shift p for the event indicator.

    `indicator` must be pure 0/1 over the whole calendar with no gaps: missing days live
    only in `values`, so shifting the indicator moves the labels without changing which
    days were observed. Use step=7 to shift in whole weeks when events follow a weekly
    pattern.
    """
    ind = np.asarray(indicator, float)
    if np.isnan(ind).any():
        raise ValueError("indicator must be 0/1 with no gaps")
    val = to_arr(values)
    obs = ~np.isnan(val)
    sd = float(val[obs].std()) or 1.0

    def diff(i):
        a, b = val[obs & (i == 1)], val[obs & (i == 0)]
        if len(a) < min_group or len(b) < min_group:
            return None, len(a)
        return float((a.mean() - b.mean()) / sd), len(a)

    d_obs, n_event = diff(ind)
    if d_obs is None:
        return None, None, n_event
    count = total = 0
    for k in range(step, len(ind), step):
        d, _ = diff(np.roll(ind, k))
        if d is None:
            continue
        total += 1
        if abs(d) >= abs(d_obs) - 1e-12:
            count += 1
    if total < min_shifts:
        return d_obs, None, n_event
    return d_obs, (count + 1) / (total + 1), n_event


def break_diff(values, cut_idx, min_side=30, min_cuts=20):
    """Level change at a known date: mean(after) - mean(before) in SD units, against the
    same difference at EVERY other cut point that leaves `min_side` observed days each side.

    Cut points never wrap around the calendar (a rolled before/after indicator would).
    The observed cut is one of the placebo cuts, so the smallest p is 1 / (number of cuts).
    """
    val = to_arr(values)
    obs = ~np.isnan(val)
    sd = float(val[obs].std()) or 1.0

    def diff(c):
        a, b = val[:c][obs[:c]], val[c:][obs[c:]]
        if len(a) < min_side or len(b) < min_side:
            return None
        return float((b.mean() - a.mean()) / sd)

    d_obs = diff(cut_idx)
    if d_obs is None:
        return None, None, 0
    placebo = [d for d in (diff(c) for c in range(len(val))) if d is not None]
    if len(placebo) < min_cuts:
        return d_obs, None, len(placebo)
    count = sum(1 for d in placebo if abs(d) >= abs(d_obs) - 1e-12)
    return d_obs, count / len(placebo), len(placebo)


def prewhitened_r(x, y):
    """Correlation of AR(1) residuals, the quick check that a shared trend or slow drift
    is not what the raw correlation is measuring. Returns (r, n) or (None, n)."""
    x, y = to_arr(x), to_arr(y)

    def resid(v):
        m = ~np.isnan(v)
        vv = v.copy()
        out = np.full_like(v, np.nan)
        idx = np.where(m)[0]
        pair = [i for i in idx if i > 0 and m[i - 1]]
        if len(pair) < 10:
            return out
        a = vv[pair]
        b = vv[[i - 1 for i in pair]]
        phi = float(np.corrcoef(a, b)[0, 1]) if a.std() and b.std() else 0.0
        out[pair] = a - phi * b
        return out

    return masked_r(resid(x), resid(y), min_pairs=10)


def bh(tests, m, dependent=False):
    """Benjamini-Hochberg q-values with a family size m that you declared in advance.

    `tests` is a list of dicts with a "p" key; "q" is added in place at full precision.
    m must be at least the number of tests that have a p: a smaller m is anti-conservative.
    Plain BH holds under independence or positive dependence; pass dependent=True for the
    Benjamini-Yekutieli correction (a harmonic-sum penalty) when tests are strongly and
    arbitrarily dependent, as lagged tests of one series are.
    """
    valid = [t for t in tests if t.get("p") is not None]
    if m < len(valid):
        raise ValueError(f"family size m={m} is smaller than the {len(valid)} tests with a p; declare the true family")
    pen = sum(1.0 / i for i in range(1, m + 1)) if dependent else 1.0
    order = sorted(valid, key=lambda t: t["p"])
    raw = [min(1.0, t["p"] * m * pen / rank) for rank, t in enumerate(order, 1)]
    prev = 1.0
    for t, q in zip(reversed(order), reversed(raw)):
        prev = min(prev, q)
        t["q"] = prev
    return tests


def _self_check():
    rng = np.random.default_rng(20261201)
    n = 120
    base = rng.standard_normal(n)
    x = [float(v) for v in base]
    y = [float(0.6 * b + rng.standard_normal()) for b in base]
    for i in rng.choice(n, 15, replace=False):
        y[i] = None
    r, p, pairs = exact_circ_p(x, y)
    assert r is not None and p is not None and p <= 0.02, (r, p)
    z = [float(v) for v in rng.standard_normal(n)]
    r0, p0, _ = exact_circ_p(x, z)
    assert p0 is not None and p0 > 0.02, (r0, p0)
    assert exact_circ_p(x[:10], y[:10])[1] is None  # a 10-day series cannot give an exact p
    tests = [{"p": 0.001}, {"p": 0.02}, {"p": 0.2}]
    bh(tests, m=3)
    assert abs(tests[0]["q"] - 0.003) < 1e-12 and abs(tests[1]["q"] - 0.03) < 1e-12 and abs(tests[2]["q"] - 0.2) < 1e-12
    try:
        bh([{"p": 0.01}, {"p": 0.02}], m=1)
        raise AssertionError("a family size below the number of tests must be refused")
    except ValueError:
        pass
    print(f"self-check ok: r = {r:.2f}, exact p = {p:.4f} over {pairs} paired days; null series p = {p0:.3f}")


if __name__ == "__main__":
    _self_check()

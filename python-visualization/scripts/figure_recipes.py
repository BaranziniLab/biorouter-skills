#!/usr/bin/env python3
"""Small, network-free statistics and colour helpers for comparison figures.

Adapted for Biorouter from the figures skill in synthetic-sciences/openscience
(assets/figstyle.py, Apache-2.0; see LICENSE-UPSTREAM). Changes: only the
helpers that compute what a comparison figure shows are kept; the style, audit
and save functions are dropped (use style_presets.style_context and
figure_export.export_figure instead, which refuse overwrites and never switch
the Matplotlib backend); the interval helpers count independent units, not
rows; a paired interval is added; the colour ramp is rewritten.

Nothing here reads or writes a file, and nothing imports Matplotlib.
"""

from __future__ import annotations

import math
import warnings
from typing import Iterable, Sequence

import numpy as np

# Two-sided 95 % Student t critical values. A degrees-of-freedom value between
# two keys uses the smaller key, which gives the larger t, so an interval from
# a handful of units errs wide rather than narrow.
_T95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365,
    8: 2.306, 9: 2.262, 10: 2.228, 12: 2.179, 15: 2.131, 20: 2.086, 30: 2.042,
    40: 2.021, 60: 2.000, 120: 1.980,
}


def t_critical_95(df: float) -> float:
    """Two-sided 95 % t critical value, rounded conservatively (see above)."""
    if not (df >= 1):
        raise ValueError("degrees of freedom must be at least 1")
    covered = [key for key in _T95 if key <= df]
    return _T95[max(covered)] if covered else _T95[1]


def aggregate_units(values: Sequence[float], units: Sequence[object]) -> np.ndarray:
    """Average repeated rows to one value per independent unit.

    Cells in a donor, wells in a plate, technical repeats of one animal and
    folds that share patients are not independent. Count the unit that was
    sampled, then pass the per-unit means to the interval helpers below.
    """
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or len(units) != values.size:
        raise ValueError("values and units must be one-dimensional and equally long")
    order: dict[object, list[float]] = {}
    for value, unit in zip(values, units):
        order.setdefault(unit, []).append(value)
    return np.array([np.mean(group) for group in order.values()])


def mean_ci(units: Iterable[Sequence[float]]):
    """Mean and 95 % t interval across independent units.

    ``units`` has shape (n_units, n_points): one row per independent unit
    (seed, donor, animal, resample), one column per x position. The rows must
    already be the independent unit; see ``aggregate_units``. Returns
    ``(mean, lo, hi)``. With one unit the interval is a point and a warning is
    raised: say "single unit" in the caption.
    """
    arr = np.asarray(list(units), dtype=float)
    if arr.ndim == 1:
        arr = arr[:, None]
    n = arr.shape[0]
    mean = arr.mean(axis=0)
    if n < 2:
        warnings.warn("one independent unit: there is no interval", stacklevel=2)
        return mean, mean.copy(), mean.copy()
    sem = arr.std(axis=0, ddof=1) / math.sqrt(n)
    half = t_critical_95(n - 1) * sem
    return mean, mean - half, mean + half


def welch_diff_ci(treatment: Sequence[float], baseline: Sequence[float]):
    """Difference of means (treatment - baseline) and a 95 % Welch interval.

    For arms of different independent units. When both arms were measured on
    the same units (same splits, seeds, donors, animals), use
    ``paired_diff_ci`` instead.
    """
    a = np.asarray(treatment, dtype=float)
    b = np.asarray(baseline, dtype=float)
    delta = float(a.mean() - b.mean())
    if a.size < 2 or b.size < 2:
        warnings.warn("one unit in an arm: the difference has no interval", stacklevel=2)
        return delta, delta, delta
    va, vb = a.var(ddof=1) / a.size, b.var(ddof=1) / b.size
    sem = math.sqrt(va + vb)
    if sem == 0:
        return delta, delta, delta
    df = (va + vb) ** 2 / (va**2 / (a.size - 1) + vb**2 / (b.size - 1))
    half = t_critical_95(max(df, 1.0)) * sem
    return delta, delta - half, delta + half


def paired_diff_ci(
    treatment: Sequence[float],
    baseline: Sequence[float],
    *,
    resample_sizes: tuple[int, int] | None = None,
):
    """Mean of paired differences and a 95 % t interval.

    ``treatment[i]`` and ``baseline[i]`` come from the same unit (the same
    split, seed or donor). The interval is of the per-unit differences.

    Scores from repeated random splits or cross-validation folds share data, so
    their differences are positively correlated and a plain interval is too
    narrow. Pass ``resample_sizes=(n_train, n_test)`` to widen the variance by
    the Nadeau-Bengio factor (1/k + n_test/n_train), where k is the number of
    resamples (Nadeau and Bengio, Machine Learning 52, 239-281, 2003).
    """
    a = np.asarray(treatment, dtype=float)
    b = np.asarray(baseline, dtype=float)
    if a.shape != b.shape or a.ndim != 1:
        raise ValueError("paired arms must be one-dimensional and equally long")
    diff = a - b
    k = diff.size
    delta = float(diff.mean())
    if k < 2:
        warnings.warn("one pair: the difference has no interval", stacklevel=2)
        return delta, delta, delta
    var = diff.var(ddof=1)
    factor = 1.0 / k
    if resample_sizes is not None:
        n_train, n_test = resample_sizes
        if n_train <= 0 or n_test <= 0:
            raise ValueError("resample sizes must be positive")
        factor += n_test / n_train
    sem = math.sqrt(var * factor)
    half = t_critical_95(k - 1) * sem
    return delta, delta - half, delta + half


def lightness_ramp(color: str, n: int, lightest: float = 0.55) -> list[str]:
    """``n`` tints of one hex colour, lightest first and the pure colour last.

    Use it when order means something (a dose, a number of components kept, a
    training budget): lighter is less. For unordered categories use distinct
    hues instead.
    """
    text = color.lstrip("#")
    if len(text) != 6 or not 0 <= lightest < 1 or n < 1:
        raise ValueError("expected a six-digit hex colour, n >= 1 and 0 <= lightest < 1")
    base = np.array([int(text[i : i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255
    if n == 1:
        steps = [0.0]
    else:
        steps = list(np.linspace(lightest, 0.0, n))
    out = []
    for step in steps:
        rgb = base + (1.0 - base) * step
        out.append("#" + "".join(f"{int(round(c * 255)):02X}" for c in rgb))
    return out


def pareto_front(x, y, *, minimize_x: bool = True, maximize_y: bool = True) -> np.ndarray:
    """Indices of the non-dominated points, ordered along the frontier.

    A point is on the frontier when no other point is at least as good on both
    axes and strictly better on one.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    cost_x = x if minimize_x else -x
    cost_y = -y if maximize_y else y
    best = np.inf
    front = []
    for i in np.lexsort((cost_y, cost_x)):
        if cost_y[i] < best:
            front.append(int(i))
            best = cost_y[i]
    return np.array(front, dtype=int)

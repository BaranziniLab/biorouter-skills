#!/usr/bin/env python3
"""Intermittent-demand forecasters and the demand-pattern classification (NumPy only).

croston   Croston (1972): smooth non-zero sizes and the gaps between them separately.
sba       Syntetos-Boylan approximation: Croston scaled by (1 - alpha/2) to remove its bias.
tsb       Teunter-Syntetos-Babai (2011): smooth the probability of demand every period, so the
          forecast decays when demand stops (Croston's does not).
All three return one flat value (a per-period rate). Intermittent demand has no seasonal
shape here; if it has one, model it before treating the remainder as intermittent.
"""
from __future__ import annotations

import numpy as np

ADI_CUTOFF = 1.32   # Syntetos and Boylan (2005): average demand interval
CV2_CUTOFF = 0.49   # squared coefficient of variation of the non-zero sizes


def _check(y):
    y = np.asarray(y, dtype=float)
    if y.ndim != 1 or len(y) == 0 or not np.all(np.isfinite(y)) or np.any(y < 0):
        raise ValueError("demand must be a non-empty 1-D array of finite, non-negative numbers")
    return y


def demand_class(y):
    """Return (ADI, CV2, class) with class in smooth, erratic, intermittent, lumpy."""
    y = _check(y)
    nz = y[y > 0]
    if len(nz) == 0:
        raise ValueError("no demand in the series")
    adi = len(y) / len(nz)
    cv2 = float(np.var(nz) / np.mean(nz) ** 2)
    cls = ("smooth" if adi < ADI_CUTOFF and cv2 < CV2_CUTOFF else
           "erratic" if adi < ADI_CUTOFF else
           "intermittent" if cv2 < CV2_CUTOFF else "lumpy")
    return float(adi), cv2, cls


def croston(y, alpha=0.1, variant="classic"):
    """Classic Croston or SBA ("sba"). Initialised on the first non-zero demand and first gap."""
    y = _check(y)
    if not 0 < alpha <= 1:
        raise ValueError("alpha must be in (0, 1]")
    nz = np.flatnonzero(y > 0)
    if len(nz) == 0:
        return 0.0
    z, p = float(y[nz[0]]), float(nz[0] + 1)
    gap = 1
    for t in range(nz[0] + 1, len(y)):
        if y[t] > 0:
            z += alpha * (y[t] - z)
            p += alpha * (gap - p)
            gap = 1
        else:
            gap += 1
    f = z / p
    return f * (1 - alpha / 2) if variant == "sba" else f


def sba(y, alpha=0.1):
    return croston(y, alpha, "sba")


def tsb(y, alpha=0.1, beta=0.1):
    """alpha smooths the demand size (updated only on demand periods), beta the demand probability."""
    y = _check(y)
    nz = np.flatnonzero(y > 0)
    if len(nz) == 0:
        return 0.0
    z = float(y[nz[0]])
    prob = len(nz) / len(y)
    for v in y:
        d = 1.0 if v > 0 else 0.0
        prob += beta * (d - prob)
        if v > 0:
            z += alpha * (v - z)
    return z * prob

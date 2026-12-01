#!/usr/bin/env python3
"""Validation comparison in the manner of ASME V&V 20-2009, and the PIV-versus-CFD field metrics.

Comparison error E = S - D (simulation minus experiment) with the validation uncertainty
    u_val = sqrt(u_num^2 + u_input^2 + u_D^2).
The modelling error then lies in E +/- k * u_val; with k = 2 this is about a 95 percent interval
when the combined uncertainty is roughly normal, an assumption to state. If |E| <= k * u_val the
comparison cannot resolve a model error beyond the noise; it does not show the model is right.
The numerical uncertainty u_num is not a free number: take it from a grid-convergence study
(gci.py). If you read the GCI (Fs = 1.25) as a 95 percent bound, u_num = GCI / 2; that reading
is an assumption you must write down, and it is the function's default divisor.
"""
from __future__ import annotations

import math

import numpy as np


def u_num_from_gci(gci: float, divisor: float = 2.0) -> float:
    if gci < 0 or divisor <= 0:
        raise ValueError("gci must be non-negative and divisor positive")
    return gci / divisor


def validation_comparison(S: float, D: float, u_num: float, u_input: float, u_D: float, k: float = 2.0) -> dict:
    for name, v in (("u_num", u_num), ("u_input", u_input), ("u_D", u_D)):
        if v < 0:
            raise ValueError(f"{name} must be non-negative")
    E = S - D
    u_val = math.sqrt(u_num ** 2 + u_input ** 2 + u_D ** 2)
    lo, hi = E - k * u_val, E + k * u_val
    resolved = abs(E) > k * u_val
    return {
        "E": E, "u_val": u_val, "k": k, "model_error_interval": [lo, hi],
        "model_error_resolved": resolved,
        "dominant_term": max((("u_num", u_num), ("u_input", u_input), ("u_D", u_D)), key=lambda t: t[1])[0],
        "reading": ("|E| exceeds k*u_val: a model error of at least the interval's nearer end is indicated; improve the model "
                    "before improving the uncertainty") if resolved else
                   ("|E| is within k*u_val: the comparison cannot separate model error from numerical, input and "
                    "experimental uncertainty; reduce the largest term before claiming agreement"),
    }


# ---------- field metrics for CFD versus PIV on a common grid ----------

def compare_fields(sim: np.ndarray, ref: np.ndarray, mask: np.ndarray | None = None) -> dict:
    """RMSE, bias, relative L2 error and Pearson correlation of two arrays on the same grid.

    mask: True where a point is valid. Points that are NaN in either field are always dropped.
    The reference (for example PIV) defines the relative norm.
    """
    a, b = np.asarray(sim, dtype=float), np.asarray(ref, dtype=float)
    if a.shape != b.shape:
        raise ValueError("fields must share a shape; interpolate one onto the other's grid first")
    ok = np.isfinite(a) & np.isfinite(b)
    if mask is not None:
        m = np.asarray(mask, dtype=bool)
        if m.shape != a.shape:
            raise ValueError("mask shape differs from the fields")
        ok &= m
    n = int(ok.sum())
    if n < 3:
        raise ValueError("fewer than three valid points")
    d = a[ok] - b[ok]
    ref_norm = float(np.linalg.norm(b[ok]))
    sa, sb = np.std(a[ok]), np.std(b[ok])
    return {
        "n_valid": n, "n_total": int(a.size),
        "rmse": float(math.sqrt(np.mean(d ** 2))),
        "bias": float(np.mean(d)),
        "relative_l2": float(np.linalg.norm(d) / ref_norm) if ref_norm > 0 else float("nan"),
        "pearson_r": float(np.corrcoef(a[ok], b[ok])[0, 1]) if sa > 0 and sb > 0 else float("nan"),
    }


def vorticity(u: np.ndarray, v: np.ndarray, dx: float, dy: float) -> np.ndarray:
    """w = dv/dx - du/dy by central differences. Arrays are indexed [row(y), column(x)]."""
    return np.gradient(v, dx, axis=1) - np.gradient(u, dy, axis=0)


def window_average(a: np.ndarray, n: int) -> np.ndarray:
    """Box average over an n by n window (n odd), NaN-aware, edge points use the part of the window that exists.

    PIV returns window-averaged velocity; compare a simulation against it only after averaging the
    simulation the same way, or small scales in the simulation will look like error.
    """
    if n < 1 or n % 2 == 0:
        raise ValueError("n must be a positive odd integer")
    a = np.asarray(a, dtype=float)
    r = n // 2
    out = np.full(a.shape, np.nan)
    for i in range(a.shape[0]):
        for j in range(a.shape[1]):
            w = a[max(0, i - r):i + r + 1, max(0, j - r):j + r + 1]
            if np.isfinite(w).any():
                out[i, j] = np.nanmean(w)
    return out

#!/usr/bin/env python3
"""Hierarchical forecast reconciliation: OLS, structural WLS and MinT (NumPy only).

A hierarchy is described by a summing matrix S with shape (n_all, n_bottom): row i
says which bottom-level series add up to series i. Base forecasts (one per series,
all levels, possibly incoherent) are mapped to coherent forecasts S @ P @ base.

Methods follow Wickramasuriya, Athanasopoulos and Hyndman (2019, JASA, "Optimal
forecast reconciliation for hierarchical and grouped time series through trace
minimization"), who call the covariance-based family MinT:
  ols         P = (S'S)^-1 S'
  wls_struct  W = diag(S @ 1)      (row sums of S: the number of bottom series under each node)
  mint_shrink W = shrinkage estimate of the in-sample one-step residual covariance
  mint_sample W = sample covariance of those residuals (needs far more rows than series)
and P = (S' W^-1 S)^-1 S' W^-1. Residuals must be in-sample, one step ahead, from the
same models that made the base forecasts, with shape (n_obs, n_all).
"""
from __future__ import annotations

import numpy as np


def summing_matrix(parents: dict[str, str | None]):
    """Build S from a child -> parent map. Leaves are the nodes that are nobody's parent.

    Returns (S, names, bottom_names): rows ordered with each node listed as given in
    `parents`, bottom columns in the order the leaves appear.
    """
    names = list(parents)
    kids = {n: [] for n in names}
    for c, p in parents.items():
        if p is not None:
            if p not in kids:
                raise ValueError(f"parent {p!r} of {c!r} is not a node")
            kids[p].append(c)
    leaves = [n for n in names if not kids[n]]
    col = {n: j for j, n in enumerate(leaves)}
    S = np.zeros((len(names), len(leaves)))

    def fill(node, seen=()):
        if node in seen:
            raise ValueError("cycle in hierarchy")
        if not kids[node]:
            return {col[node]}
        s = set()
        for k in kids[node]:
            s |= fill(k, seen + (node,))
        return s

    for i, n in enumerate(names):
        for j in fill(n):
            S[i, j] = 1.0
    return S, names, leaves


def shrink_covariance(resid: np.ndarray):
    """Schaefer-Strimmer style shrinkage of the residual covariance toward its diagonal.

    The target keeps the variances and zeroes the correlations. The intensity is the
    estimated sampling variance of the off-diagonal correlations over their squared sum,
    clipped to [0, 1]. Returns (covariance, intensity).
    """
    r = np.asarray(resid, dtype=float)
    n, k = r.shape
    if n < 3:
        raise ValueError("need at least three residual rows")
    r = r - r.mean(axis=0)
    sd = r.std(axis=0, ddof=1)
    if np.any(sd == 0):
        raise ValueError("a residual column is constant; its variance is zero and cannot be reconciled by covariance")
    z = r / sd
    corr = (z.T @ z) / (n - 1)
    # variance of each sample correlation, from the products of standardised residuals
    w = z[:, :, None] * z[:, None, :]
    var_corr = (n / (n - 1) ** 3) * np.sum((w - w.mean(axis=0)) ** 2, axis=0)
    off = ~np.eye(k, dtype=bool)
    denom = float(np.sum(corr[off] ** 2))
    lam = 1.0 if denom == 0 else float(np.clip(np.sum(var_corr[off]) / denom, 0.0, 1.0))
    shrunk_corr = corr.copy()
    shrunk_corr[off] *= 1.0 - lam
    cov = shrunk_corr * np.outer(sd, sd)
    return cov, lam


def projection(S: np.ndarray, method: str = "ols", resid: np.ndarray | None = None):
    """Return P (n_bottom x n_all) so that reconciled = S @ P @ base."""
    n_all = S.shape[0]
    if method == "ols":
        W = np.eye(n_all)
    elif method == "wls_struct":
        W = np.diag(S.sum(axis=1))
    elif method in ("mint_shrink", "mint_sample"):
        if resid is None:
            raise ValueError(f"{method} needs in-sample residuals")
        resid = np.asarray(resid, dtype=float)
        if resid.shape[1] != n_all:
            raise ValueError("residual columns must match the rows of S")
        if method == "mint_shrink":
            W, _ = shrink_covariance(resid)
        else:
            if resid.shape[0] <= n_all:
                raise ValueError("sample covariance is singular with so few rows; use mint_shrink")
            W = np.cov(resid, rowvar=False)
    else:
        raise ValueError(f"unknown method {method!r}")
    Winv = np.linalg.inv(W)
    return np.linalg.solve(S.T @ Winv @ S, S.T @ Winv)


def reconcile(S, base, method="ols", resid=None):
    """Reconciled forecasts for every node. base: (n_all,) or (horizon, n_all)."""
    P = projection(S, method, resid)
    b = np.asarray(base, dtype=float)
    return (S @ P @ b.T).T if b.ndim == 2 else S @ (P @ b)


def incoherence(S, forecasts):
    """Largest absolute gap between each node's forecast and the sum of the bottom forecasts it should equal."""
    f = np.asarray(forecasts, dtype=float)
    unit_rows = [i for i in range(S.shape[0]) if np.count_nonzero(S[i]) == 1]
    col_row = {int(np.argmax(S[i])): i for i in unit_rows}
    if len(col_row) != S.shape[1]:
        raise ValueError("S has no unit row for some bottom series")
    bottom = f[..., [col_row[j] for j in range(S.shape[1])]]
    return float(np.max(np.abs(f - bottom @ S.T)))

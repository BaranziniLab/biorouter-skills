#!/usr/bin/env python3
"""Missing-data check, multiple-imputation pooling and a delta tipping point.

Three commands, numpy and scipy only:

  pattern FILE.csv           missingness pattern table, percent missing per column,
                             and how the observed columns differ between rows where
                             a column is missing and rows where it is present
  pool FILE.csv              Rubin's rules for a CSV with columns estimate,se
                             (one row per imputed dataset)
  demo [--seed N]            invented trial-like data with missing outcomes: full data,
                             complete cases, multiple imputation, and a delta
                             tipping-point analysis

What this can and cannot tell you. The data can show that missingness depends on
observed values (so it is not MCAR). They cannot show that it is MAR rather than
MNAR, because the values that decide it are the ones you do not have. The
tipping-point analysis is how to say how wrong MAR would have to be to change
the conclusion. For confirmatory trial endpoints use the clinical-biostatistics
missing-data-sensitivity guide.

Rubin's rules: Rubin (1987), Multiple Imputation for Nonresponse in Surveys.
Degrees of freedom: Rubin (1987) with the small-sample correction of Barnard and
Rubin (1999), Biometrika 86:948-955.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys

import numpy as np
from scipy import stats


# ---------------------------------------------------------------- reading data
def read_numeric_csv(path):
    """Columns as float arrays; empty, NA, NaN and . count as missing."""
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        rows = list(reader)
    cols = {}
    for j, name in enumerate(header):
        vals = []
        for r in rows:
            cell = r[j].strip() if j < len(r) else ""
            if cell in ("", "NA", "NaN", "nan", "."):
                vals.append(np.nan)
            else:
                try:
                    vals.append(float(cell))
                except ValueError:
                    vals.append(np.nan)  # a non-numeric cell counts as missing here
        cols[name] = np.array(vals, float)
    return cols


# ------------------------------------------------------------ pattern command
def pattern_report(cols):
    names = list(cols)
    n = len(next(iter(cols.values())))
    miss = np.column_stack([np.isnan(cols[c]) for c in names])
    out = [f"{n} rows, {len(names)} columns", ""]
    out.append("Percent missing per column")
    for j, c in enumerate(names):
        out.append(f"  {c:<20}{100 * miss[:, j].mean():6.1f}%  ({int(miss[:, j].sum())} rows)")
    out.append("")
    out.append("Missingness patterns (1 = observed, 0 = missing)")
    keys, counts = np.unique((~miss).astype(int), axis=0, return_counts=True)
    order = np.argsort(-counts)
    out.append("  " + " ".join(f"{c[:8]:>8}" for c in names) + "     rows")
    for i in order:
        out.append("  " + " ".join(f"{k:>8}" for k in keys[i]) + f"  {counts[i]:>7}")
    out.append("")
    out.append("Do the observed columns differ where a column is missing? (standardised mean difference, Welch p)")
    any_flag = False
    for j, c in enumerate(names):
        if not miss[:, j].any() or miss[:, j].all():
            continue
        for k, d in enumerate(names):
            if k == j:
                continue
            a = cols[d][miss[:, j] & ~miss[:, k]]
            b = cols[d][~miss[:, j] & ~miss[:, k]]
            if len(a) < 5 or len(b) < 5:
                continue
            sd = math.sqrt((a.var(ddof=1) + b.var(ddof=1)) / 2)
            if sd == 0:
                continue
            smd = (a.mean() - b.mean()) / sd
            p = stats.ttest_ind(a, b, equal_var=False).pvalue
            if abs(smd) >= 0.2 and p < 0.05:
                any_flag = True
                out.append(f"  {c} missing vs observed, on {d}: SMD {smd:+.2f}, p = {p:.3g}, n = {len(a)} and {len(b)}")
    if not any_flag:
        out.append("  no difference with |SMD| >= 0.2 and p < 0.05 (this does not show the data are MCAR)")
    else:
        out.append("  missingness depends on observed values, so complete-case analysis is not safe; "
                   "MAR methods (multiple imputation, likelihood-based models) are the starting point")
    out.append("")
    out.append("Reminder: MAR versus MNAR cannot be tested from the data. Plan a sensitivity analysis.")
    return "\n".join(out)


# ------------------------------------------------------------ Rubin's rules
def rubin_pool(estimates, ses, level=0.95, n_complete=None):
    """Pool m estimates and standard errors with Rubin's rules; return a dict.

    Pass n_complete, the residual degrees of freedom of the model fitted to one complete
    dataset, to use the Barnard-Rubin small-sample degrees of freedom; leave it out for
    Rubin's original ones.
    """
    q = np.asarray(estimates, float)
    u = np.asarray(ses, float) ** 2
    m = len(q)
    if m < 2:
        raise ValueError("need at least two imputed datasets")
    qbar = q.mean()
    ubar = u.mean()
    b = q.var(ddof=1)
    total = ubar + (1 + 1 / m) * b
    if b == 0:
        df = math.inf
    else:
        r = (1 + 1 / m) * b / ubar
        df_old = (m - 1) * (1 + 1 / r) ** 2
        if n_complete is not None:
            lam = (1 + 1 / m) * b / total
            df_obs = (n_complete + 1) / (n_complete + 3) * n_complete * (1 - lam)
            df = 1 / (1 / df_old + 1 / df_obs)
        else:
            df = df_old
    se = math.sqrt(total)
    t = stats.t.ppf(0.5 + level / 2, df) if math.isfinite(df) else stats.norm.ppf(0.5 + level / 2)
    return {
        "m": m, "estimate": float(qbar), "se": se, "df": float(df),
        "lower": float(qbar - t * se), "upper": float(qbar + t * se),
        "within_var": float(ubar), "between_var": float(b),
        "fraction_missing_info": float((1 + 1 / m) * b / total),
    }


# ------------------------------------------------------- imputation and demo
def ols(X, y):
    xtx_inv = np.linalg.inv(X.T @ X)
    beta = xtx_inv @ X.T @ y
    resid = y - X @ beta
    df = len(y) - X.shape[1]
    s2 = float(resid @ resid) / df
    return beta, xtx_inv, s2, df


def impute_normal_linear(y, X, rng):
    """One proper imputation of the missing entries of y from a linear model.

    Draws sigma^2 and beta from their posterior (flat prior), then draws the
    missing values; skipping those two draws gives improper imputations that
    understate uncertainty.
    """
    miss = np.isnan(y)
    beta_hat, xtx_inv, s2, df = ols(X[~miss], y[~miss])
    sigma2 = df * s2 / rng.chisquare(df)
    beta = rng.multivariate_normal(beta_hat, sigma2 * xtx_inv)
    out = y.copy()
    out[miss] = X[miss] @ beta + rng.standard_normal(miss.sum()) * math.sqrt(sigma2)
    return out


def arm_effect(y, arm, z):
    """Treatment effect from y ~ arm + z, with its standard error."""
    X = np.column_stack([np.ones(len(y)), arm, z])
    beta, xtx_inv, s2, _ = ols(X, y)
    return float(beta[1]), math.sqrt(s2 * xtx_inv[1, 1])


def make_trial(rng, n=300, effect=0.4):
    """Invented trial: baseline z, 1:1 arms, outcome y; missingness depends on z (MAR)."""
    z = rng.standard_normal(n)
    arm = rng.integers(0, 2, n).astype(float)
    y = 0.6 * z + effect * arm + rng.standard_normal(n)
    p_miss = 1 / (1 + np.exp(-(-1.2 + 1.0 * z + 0.5 * arm)))
    y_obs = y.copy()
    y_obs[rng.random(n) < p_miss] = np.nan
    return z, arm, y, y_obs


def mi_effect(y_obs, arm, z, m, rng, delta=0.0, delta_arm=1.0):
    """Multiple imputation, then pooled arm effect.

    delta is added to imputed values in the arm whose indicator equals delta_arm,
    after imputation (a delta-adjusted, MNAR-style departure from MAR).
    """
    X = np.column_stack([np.ones(len(y_obs)), arm, z])
    miss = np.isnan(y_obs)
    ests, ses = [], []
    for _ in range(m):
        yi = impute_normal_linear(y_obs, X, rng)
        if delta:
            yi[miss & (arm == delta_arm)] += delta
        e, s = arm_effect(yi, arm, z)
        ests.append(e)
        ses.append(s)
    return rubin_pool(ests, ses, n_complete=len(y_obs) - 3)


def tipping_point(y_obs, arm, z, m, seed, deltas):
    """Smallest delta (searched on the given grid) at which the 95% interval reaches 0."""
    rows = []
    for d in deltas:
        rng = np.random.default_rng(seed)  # same draws at every delta: only delta moves
        r = mi_effect(y_obs, arm, z, m, rng, delta=d, delta_arm=1.0)
        rows.append((d, r))
        if r["lower"] <= 0 <= r["upper"] or r["upper"] < 0:
            return d, rows
    return None, rows


def demo(seed):
    rng = np.random.default_rng(seed)
    z, arm, y_full, y_obs = make_trial(rng)
    n_miss = int(np.isnan(y_obs).sum())
    print(f"Invented trial: n = {len(y_obs)}, missing outcomes {n_miss} ({100 * n_miss / len(y_obs):.0f}%), true effect 0.40, missingness depends on the baseline covariate z")
    e, s = arm_effect(y_full, arm, z)
    print(f"  all data (not observable in practice) effect {e:.3f} (SE {s:.3f})")
    cc = ~np.isnan(y_obs)
    e, s = arm_effect(y_obs[cc], arm[cc], z[cc])
    print(f"  complete cases                        effect {e:.3f} (SE {s:.3f})  n = {int(cc.sum())}")
    r = mi_effect(y_obs, arm, z, m=50, rng=np.random.default_rng(seed + 1))
    print(f"  multiple imputation (m = 50, MAR)     effect {r['estimate']:.3f} (SE {r['se']:.3f}), "
          f"95% CI {r['lower']:.3f} to {r['upper']:.3f}, missing information {100 * r['fraction_missing_info']:.0f}%")
    grid = [-round(0.1 * k, 1) for k in range(0, 21)]
    d, rows = tipping_point(y_obs, arm, z, 50, seed + 1, grid)
    print("  delta applied to imputed values in the treated arm (negative = worse outcomes among the missing treated):")
    for dd, rr in rows:
        print(f"    delta {dd + 0.0:+.1f}: effect {rr['estimate']:.3f}, 95% CI {rr['lower']:.3f} to {rr['upper']:.3f}")
    if d is None:
        print("  tipping point not reached within the grid")
    else:
        print(f"  tipping point: the 95% interval reaches 0 at delta = {d:+.1f} on the outcome's own scale")
    print("Say in the report what delta is plausible, who judged it, and what the conclusion becomes beyond it.")
    return 0


# ----------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pattern")
    p.add_argument("file")
    p = sub.add_parser("pool")
    p.add_argument("file")
    p.add_argument("--n", type=int, help="complete-data sample size, for the small-sample degrees of freedom")
    p = sub.add_parser("demo")
    p.add_argument("--seed", type=int, default=20261201)
    a = ap.parse_args(argv)
    if a.cmd == "pattern":
        print(pattern_report(read_numeric_csv(a.file)))
    elif a.cmd == "pool":
        cols = read_numeric_csv(a.file)
        r = rubin_pool(cols["estimate"], cols["se"], n_complete=a.n)
        print(f"m = {r['m']}, estimate {r['estimate']:.4f}, SE {r['se']:.4f}, df {r['df']:.1f}, "
              f"95% CI {r['lower']:.4f} to {r['upper']:.4f}, missing information {100 * r['fraction_missing_info']:.0f}%")
    else:
        return demo(a.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())

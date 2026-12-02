#!/usr/bin/env python3
"""Two small, offline checks for survey work. Needs numpy.

  python3 -I survey_checks.py pool     # Rubin pooling of plausible-value results
  python3 -I survey_checks.py demo     # why clustered, weighted data need design-based variances

`pool_rubin` is the function to import; the commands run on invented numbers to show the arithmetic.
"""
import sys
import numpy as np


def pool_rubin(estimates, variances):
    """Combine M analyses (one per plausible value or imputation).

    estimates: M point estimates. variances: M sampling variances (squared standard errors),
    each already computed with the survey design (replicate weights or linearisation).
    Returns pooled estimate, total variance, standard error, within, between, and the
    fraction of missing information, with M required to be at least 2.
    """
    q = np.asarray(estimates, dtype=float)
    u = np.asarray(variances, dtype=float)
    if q.ndim != 1 or q.shape != u.shape or q.size < 2:
        raise ValueError("need two or more estimates and one variance for each")
    if not (np.isfinite(q).all() and np.isfinite(u).all()) or (u < 0).any():
        raise ValueError("estimates and variances must be finite and variances non-negative")
    m = q.size
    qbar = q.mean()
    within = u.mean()
    between = q.var(ddof=1)
    total = within + (1 + 1 / m) * between
    fmi = ((1 + 1 / m) * between / total) if total > 0 else 0.0
    return {"estimate": qbar, "variance": total, "se": total ** 0.5,
            "within": within, "between": between, "fmi": fmi, "m": m}


def linearised_se_of_mean(y, w, stratum, psu):
    """Taylor-linearised SE of a weighted mean for a stratified, clustered design
    (with-replacement approximation, no finite population correction)."""
    y, w = np.asarray(y, float), np.asarray(w, float)
    ybar = (w * y).sum() / w.sum()
    z = w * (y - ybar) / w.sum()
    var = 0.0
    for h in np.unique(stratum):
        in_h = stratum == h
        ids = np.unique(psu[in_h])
        totals = np.array([z[in_h & (psu == j)].sum() for j in ids])
        n_h = len(ids)
        if n_h < 2:
            raise ValueError(f"stratum {h} has one PSU; collapse strata or adjust, do not ignore")
        var += n_h / (n_h - 1) * ((totals - totals.mean()) ** 2).sum()
    return ybar, var ** 0.5


def independent_rows_se_of_mean(y, w):
    """SE if every row were an independent draw: what a weighted regression on rows
    reports at best. Ignores strata and clusters."""
    y, w = np.asarray(y, float), np.asarray(w, float)
    ybar = (w * y).sum() / w.sum()
    z = w * (y - ybar) / w.sum()
    n = len(y)
    return ybar, (n / (n - 1) * (z ** 2).sum()) ** 0.5


def simulate(seed=7, strata=2, psus=20, per_psu=25, icc_sd=1.0):
    rng = np.random.default_rng(seed)
    ys, ws, ss, ps = [], [], [], []
    for h in range(strata):
        for j in range(psus):
            shift = rng.normal(0, icc_sd)            # shared within a cluster
            ys.append(rng.normal(10 + h + shift, 1.0, per_psu))
            ws.append(rng.uniform(0.5, 3.0, per_psu))
            ss.append(np.full(per_psu, h))
            ps.append(np.full(per_psu, h * psus + j))
    return map(np.concatenate, (ys, ws, ss, ps))


def cmd_pool():
    est = [0.52, 0.49, 0.55, 0.50, 0.53]        # invented: one estimate per plausible value
    var = [0.0016, 0.0015, 0.0017, 0.0016, 0.0016]
    r = pool_rubin(est, var)
    print(f"M={r['m']} pooled={r['estimate']:.4f} se={r['se']:.4f} "
          f"within={r['within']:.6f} between={r['between']:.6f} fmi={r['fmi']:.3f}")
    return r


def cmd_demo():
    y, w, s, p = simulate()
    m1, se_design = linearised_se_of_mean(y, w, s, p)
    m2, se_rows = independent_rows_se_of_mean(y, w)
    print(f"weighted mean {m1:.3f} (same as {m2:.3f})")
    print(f"design-based SE {se_design:.4f}; independent-rows SE {se_rows:.4f}; "
          f"design effect on the variance {(se_design / se_rows) ** 2:.2f}")
    return se_design, se_rows


if __name__ == "__main__":
    cmds = {"pool": cmd_pool, "demo": cmd_demo}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]]()

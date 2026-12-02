#!/usr/bin/env python3
"""Numerical checks for the two shrinkage priors in bayesian-workflow-guardrails.md.

Runs with numpy alone, on simulated prior draws, no sampler needed.

1. R2-D2: with the coefficient variance sigma^2 * W * phi_j, W = R2 / (1 - R2) and
   phi ~ Dirichlet, the coefficients' summed variance is sigma^2 * W, so the
   average of sum(beta^2) / sigma^2 equals W for every draw of R2. The check
   shows that, and shows what goes wrong if the variance uses a residual-scale
   parameter that is not the likelihood's own sigma.
2. Regularised horseshoe: the global scale tau0 = p0 / (D - p0) * sigma / sqrt(n)
   (Piironen and Vehtari 2017, Electronic Journal of Statistics 11:5018-5051) makes
   the prior mean of the effective number of non-zero coefficients equal p0 when
   the local scales are half-Cauchy and tau is held fixed at tau0. The check
   measures that, measures the value under half-Student-t(5) local scales, shows
   the cost of dropping sigma, and measures the guide's PyMC snippet as written,
   where tau is itself random, tau ~ HalfStudentT(nu=1, sigma=tau0).

Usage: python3 -I check_shrinkage_priors.py [--seed N]
Exit status 0 when every check holds.
"""

from __future__ import annotations

import argparse
import sys

import numpy as np


def r2d2_check(rng, D=20, draws=200_000, sigma=1.7):
    r2 = rng.beta(2.0, 2.0, draws)
    w = r2 / (1 - r2)
    phi = rng.dirichlet(np.ones(D), draws)
    beta = rng.standard_normal((draws, D)) * np.sqrt(sigma**2 * w[:, None] * phi)
    ratio = (beta**2).sum(axis=1) / sigma**2
    # compare in three strata of R2 so a wrong dependence on R2 cannot hide in the average
    ok = True
    lines = []
    for lo, hi in ((0.0, 0.3), (0.3, 0.7), (0.7, 1.0)):
        sel = (r2 >= lo) & (r2 < hi)
        got, want = ratio[sel].mean(), w[sel].mean()
        rel = abs(got - want) / want
        lines.append(f"  R2 in [{lo:.1f}, {hi:.1f}): mean sum(beta^2)/sigma^2 = {got:.3f}, mean W = {want:.3f}, relative gap {rel:.3f}")
        ok &= rel < 0.05
    # the mistake: a separate scale parameter that the likelihood does not use
    wrong = rng.standard_normal((draws, D)) * np.sqrt(1.0 * w[:, None] * phi)  # sigma fixed at 1, likelihood sigma is 1.7
    gap = (wrong**2).sum(axis=1).mean() / (sigma**2 * w.mean())
    lines.append(f"  with a prior scale of 1 while the likelihood sigma is {sigma}: implied signal is {gap:.2f} of what R2 promised")
    ok &= abs(gap - 1) > 0.5  # the mistake must be visible, otherwise this check is not discriminating
    return ok, lines


def horseshoe_check(rng, D=50, p0=5, n=200, sigma=2.0, draws=400_000):
    """Prior mean of the effective number of non-zero coefficients, m_eff = sum(1 - kappa_j)."""
    tau0 = p0 / (D - p0) * sigma / np.sqrt(n)
    a2 = n * tau0**2 / sigma**2  # = (p0 / (D - p0))^2

    def mean_m_eff(lam, tau):
        kappa = 1.0 / (1.0 + n * tau**2 * lam**2 / sigma**2)
        return D * float((1 - kappa).mean())

    cauchy = np.abs(rng.standard_cauchy(draws))          # half-Cauchy local scales, the published recipe
    t5 = np.abs(rng.standard_t(5, draws))                 # half-Student-t(5) local scales, as in the PyMC template
    m_cauchy = mean_m_eff(cauchy, tau0)
    m_t5 = mean_m_eff(t5, tau0)
    m_forgot_sigma = mean_m_eff(cauchy, p0 / (D - p0) / np.sqrt(n))

    # the PyMC snippet as written: tau = tau0 * |Cauchy| is random. For each tau, the expected m_eff over the
    # half-Cauchy local scales; the spread across tau shows what the prior implies.
    tau_rand = tau0 * np.abs(rng.standard_cauchy(5_000))
    lam_pool = np.abs(rng.standard_cauchy(20_000))
    m_by_tau = np.array([D * float((1 - 1.0 / (1.0 + n * t**2 * lam_pool**2 / sigma**2)).mean()) for t in tau_rand])
    m_rand_mean, m_rand_median = float(m_by_tau.mean()), float(np.median(m_by_tau))
    m_rand_lo, m_rand_hi = (float(x) for x in np.percentile(m_by_tau, [10, 90]))

    ok = abs(m_cauchy - p0) / p0 < 0.03          # the recipe gives p0 with half-Cauchy local scales
    ok &= abs(m_forgot_sigma - p0) / p0 > 0.25   # leaving sigma out must be visible
    ok &= m_rand_mean > 1.3 * p0 and m_rand_lo < p0 / 2 and m_rand_hi > 2 * p0  # a random tau inflates the mean and spreads it widely
    lines = [
        f"  D={D}, p0={p0}, n={n}, sigma={sigma}: tau0 = {tau0:.5f}",
        f"  half-Cauchy local scales: prior mean m_eff = {m_cauchy:.2f} (target {p0})",
        f"  half-Student-t(5) local scales: prior mean m_eff = {m_t5:.2f} (the recipe is exact only for half-Cauchy; "
        f"check the implied value, or tune p0, when you use nu = 5)",
        f"  random tau ~ HalfStudentT(nu=1, sigma=tau0), as in the PyMC snippet: prior mean m_eff = {m_rand_mean:.2f}, "
        f"median {m_rand_median:.2f}, 10th to 90th percentile {m_rand_lo:.1f} to {m_rand_hi:.1f} (target {p0}); "
        f"a random tau pulls the mean above p0 and spreads it widely",
        f"  tau0 without the sigma factor: m_eff = {m_forgot_sigma:.2f}; leave sigma out only when y is standardised to unit variance",
    ]
    return ok, lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed", type=int, default=20261201)
    a = ap.parse_args(argv)
    rng = np.random.default_rng(a.seed)
    all_ok = True
    for name, fn in (("R2-D2", lambda: r2d2_check(rng)), ("regularised horseshoe", lambda: horseshoe_check(rng))):
        ok, lines = fn()
        print(f"{name}: {'ok' if ok else 'FAILED'}")
        print("\n".join(lines))
        all_ok &= ok
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Small sensitivity calculators, standard library only.

Written for Biorouter from the published formulas. No upstream code is used.

  oster       Oster (2019, Journal of Business and Economic Statistics 37:187-204),
              the approximation to the bias-adjusted coefficient and to the
              delta that sets it to zero. The exact solution needs more
              inputs (use psacalc in Stata or robomit in R).
  rv          Cinelli and Hazlett (2020, JRSS B 82:39-67) robustness value RV_q
              from a t statistic and the residual degrees of freedom, and the
              bias that a confounder of stated partial R-squared would cause.
  rosenbaum   Rosenbaum (2002) upper bound on the sign-test p-value for matched
              pairs with a binary outcome, and the Gamma at which it crosses alpha.
  mde         Minimum detectable standardised effect, two equal arms.

    python3 confounding_bounds.py oster --beta-short 1.0 --r2-short 0.1 --beta-ctrl 0.6 --r2-ctrl 0.4
    python3 confounding_bounds.py rv --estimate 0.0973 --se 0.0233 --dof 783
    python3 confounding_bounds.py rosenbaum --pairs 10 --positive 9
    python3 confounding_bounds.py mde --n-total 400
"""

import argparse
import json
import math
import sys
from statistics import NormalDist


# ---- Oster -----------------------------------------------------------------

def oster_rmax_default(r2_ctrl):
    """Oster's suggested bound: 1.3 times the controlled R-squared, capped at 1."""
    return min(1.3 * r2_ctrl, 1.0)


def _oster_check(beta_short, r2_short, beta_ctrl, r2_ctrl, r2max):
    if r2_ctrl <= r2_short:
        raise ValueError("the controlled R-squared must exceed the short-model R-squared")
    if r2max <= r2_ctrl:
        raise ValueError("Rmax must exceed the controlled R-squared (it is 1 or less)")
    if r2max > 1:
        raise ValueError("Rmax cannot exceed 1")


def oster_beta_star(beta_short, r2_short, beta_ctrl, r2_ctrl, delta=1.0, r2max=None):
    """beta* = beta_ctrl - delta * (beta_short - beta_ctrl) * (Rmax - R_ctrl) / (R_ctrl - R_short)."""
    r2max = oster_rmax_default(r2_ctrl) if r2max is None else r2max
    _oster_check(beta_short, r2_short, beta_ctrl, r2_ctrl, r2max)
    return beta_ctrl - delta * (beta_short - beta_ctrl) * (r2max - r2_ctrl) / (r2_ctrl - r2_short)


def oster_delta_zero(beta_short, r2_short, beta_ctrl, r2_ctrl, r2max=None):
    """The delta that sets the approximate beta* to zero (None if the coefficient does not move)."""
    r2max = oster_rmax_default(r2_ctrl) if r2max is None else r2max
    _oster_check(beta_short, r2_short, beta_ctrl, r2_ctrl, r2max)
    move = (beta_short - beta_ctrl) * (r2max - r2_ctrl)
    if move == 0:
        return None
    return beta_ctrl * (r2_ctrl - r2_short) / move


# ---- Cinelli and Hazlett ---------------------------------------------------

def robustness_value(estimate, se, dof, q=1.0):
    """RV_q: partial R-squared a confounder needs with both treatment and outcome
    to reduce the estimate by the fraction q (q = 1 brings it to zero)."""
    if se <= 0 or dof <= 0 or q <= 0:
        raise ValueError("se, dof and q must be positive")
    fq = q * abs(estimate / se) / math.sqrt(dof)
    return 0.5 * (math.sqrt(fq ** 4 + 4 * fq ** 2) - fq ** 2)


def omitted_variable_bias(se, dof, r2_y, r2_d):
    """Absolute bias from a confounder with partial R-squared r2_y with the outcome
    (given treatment and covariates) and r2_d with the treatment (given covariates)."""
    if not (0 <= r2_y <= 1 and 0 <= r2_d < 1):
        raise ValueError("partial R-squared values must lie in [0, 1), r2_d below 1")
    return se * math.sqrt(dof) * math.sqrt(r2_y * r2_d / (1.0 - r2_d))


def adjusted_estimate(estimate, se, dof, r2_y, r2_d):
    """The estimate with the bias removed. If the bias exceeds the estimate the sign flips."""
    return estimate - math.copysign(omitted_variable_bias(se, dof, r2_y, r2_d), estimate)


# ---- Rosenbaum -------------------------------------------------------------

def _binom_upper_tail(n, k, p):
    return sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))


def rosenbaum_upper_p(pairs, positive, gamma):
    """Upper bound on the one-sided sign-test p-value at hidden-bias level gamma >= 1.
    pairs: number of discordant matched pairs. positive: pairs where the treated unit has the event."""
    if gamma < 1 or not (0 <= positive <= pairs) or pairs < 1:
        raise ValueError("need gamma >= 1 and 0 <= positive <= pairs")
    return _binom_upper_tail(pairs, positive, gamma / (1.0 + gamma))


def rosenbaum_gamma_at(pairs, positive, alpha=0.05, gamma_max=100.0):
    """Smallest Gamma at which the upper p-value exceeds alpha (bisection; the bound rises with Gamma)."""
    if rosenbaum_upper_p(pairs, positive, 1.0) > alpha:
        return 1.0
    if rosenbaum_upper_p(pairs, positive, gamma_max) <= alpha:
        return None
    lo, hi = 1.0, gamma_max
    for _ in range(80):
        mid = (lo + hi) / 2
        if rosenbaum_upper_p(pairs, positive, mid) > alpha:
            hi = mid
        else:
            lo = mid
    return hi


# ---- Minimum detectable effect ---------------------------------------------

def mde_two_arm(n_total, sd=1.0, alpha=0.05, power=0.80):
    """Two equal arms of n_total / 2 people each, two-sided test. The standard error of the
    difference in means is 2 * sd / sqrt(n_total), so the detectable effect is
    (z_(1-alpha/2) + z_power) * 2 * sd / sqrt(n_total), about 5.6 * sd / sqrt(n_total)
    at 5 percent and 80 percent power. The sum of the two z values, 2.8, is only the
    multiplier on the standard error; using 2.8 * sd / sqrt(n_total) halves the answer."""
    if n_total < 4:
        raise ValueError("n_total must be at least 4")
    nd = NormalDist()
    return (nd.inv_cdf(1 - alpha / 2) + nd.inv_cdf(power)) * sd * 2.0 / math.sqrt(n_total)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("oster")
    for name in ("beta-short", "r2-short", "beta-ctrl", "r2-ctrl"):
        o.add_argument("--" + name, type=float, required=True)
    o.add_argument("--r2max", type=float, help="default min(1.3 * r2-ctrl, 1)")
    o.add_argument("--delta", type=float, default=1.0)
    r = sub.add_parser("rv")
    r.add_argument("--estimate", type=float, required=True)
    r.add_argument("--se", type=float, required=True)
    r.add_argument("--dof", type=float, required=True)
    r.add_argument("--q", type=float, default=1.0)
    r.add_argument("--r2y", type=float, help="benchmark partial R-squared with the outcome")
    r.add_argument("--r2d", type=float, help="benchmark partial R-squared with the treatment")
    s = sub.add_parser("rosenbaum")
    s.add_argument("--pairs", type=int, required=True)
    s.add_argument("--positive", type=int, required=True)
    s.add_argument("--alpha", type=float, default=0.05)
    m = sub.add_parser("mde")
    m.add_argument("--n-total", type=int, required=True)
    m.add_argument("--sd", type=float, default=1.0)
    m.add_argument("--alpha", type=float, default=0.05)
    m.add_argument("--power", type=float, default=0.80)
    a = p.parse_args(argv)
    try:
        if a.cmd == "oster":
            rmax = oster_rmax_default(a.r2_ctrl) if a.r2max is None else a.r2max
            out = {"r2max": rmax,
                   "beta_star": oster_beta_star(a.beta_short, a.r2_short, a.beta_ctrl, a.r2_ctrl, a.delta, rmax),
                   "delta_for_zero": oster_delta_zero(a.beta_short, a.r2_short, a.beta_ctrl, a.r2_ctrl, rmax),
                   "note": "approximate formula; the exact solution needs psacalc or robomit"}
        elif a.cmd == "rv":
            out = {"rv_q": robustness_value(a.estimate, a.se, a.dof, a.q), "q": a.q}
            if a.r2y is not None and a.r2d is not None:
                out["bias"] = omitted_variable_bias(a.se, a.dof, a.r2y, a.r2d)
                out["adjusted_estimate"] = adjusted_estimate(a.estimate, a.se, a.dof, a.r2y, a.r2d)
        elif a.cmd == "rosenbaum":
            out = {"p_upper_gamma_1": rosenbaum_upper_p(a.pairs, a.positive, 1.0),
                   "gamma_where_p_upper_exceeds_alpha": rosenbaum_gamma_at(a.pairs, a.positive, a.alpha)}
        else:
            out = {"mde_in_sd_units": mde_two_arm(a.n_total, a.sd, a.alpha, a.power)}
    except ValueError as err:
        print("error: " + str(err), file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

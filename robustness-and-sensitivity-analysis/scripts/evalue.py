#!/usr/bin/env python3
"""E-values for unmeasured confounding, standard library only.

Written for Biorouter from the published definitions: VanderWeele and Ding
(2017, Annals of Internal Medicine 167:268-274) for the E-value and the
conversions, Ding and VanderWeele (2016, Epidemiology 27:368-377) for the bias
factor. No upstream code is used.

    python3 evalue.py evalue --measure rr  --est 3.9 --lo 1.8 --hi 8.7
    python3 evalue.py evalue --measure or  --est 0.70 --lo 0.55 --hi 0.89 --common
    python3 evalue.py evalue --measure hr  --est 1.6  --lo 1.1  --hi 2.3  --common
    python3 evalue.py evalue --measure smd --est 0.30 --lo 0.10 --hi 0.50
    python3 evalue.py evalue --measure rd  --est 0.05 --lo 0.01 --hi 0.09 --p0 0.20
    python3 evalue.py adjust --rr 2.0 --rr-eu 3 --rr-uy 3

Rules the code enforces:
  * The E-value is defined on the risk-ratio scale. An odds ratio or hazard
    ratio is first converted: unchanged when the outcome is rare (under about
    10 percent at the end of follow-up), otherwise by the published
    common-outcome approximations. A standardised mean difference d becomes
    RR = exp(0.91 d). A risk difference needs the risk in the unexposed (p0).
  * An estimate below 1 is inverted before the formula is applied, and for the
    confidence interval the limit nearer 1 is the one used (the upper limit for
    a protective estimate, the lower limit for a harmful one).
  * If the interval contains the null (1 on the ratio scale), the E-value for
    the interval is 1.
  * The bias factor B = RR_EU * RR_UY / (RR_EU + RR_UY - 1) is a ratio-scale
    quantity. It is never applied to a risk difference or a mean difference.
"""

import argparse
import json
import math
import sys


def evalue_point(rr):
    """E-value for a risk ratio (any positive value)."""
    if not (rr > 0 and math.isfinite(rr)):
        raise ValueError("risk ratio must be a finite positive number")
    r = rr if rr >= 1 else 1.0 / rr
    return r + math.sqrt(r * (r - 1.0))


def evalue_interval(est, lo, hi):
    """E-value for the confidence limit closest to the null, 1 if it crosses 1."""
    if not (0 < lo <= hi):
        raise ValueError("need 0 < lo <= hi on the risk-ratio scale")
    if not (lo <= est <= hi):
        raise ValueError("estimate must lie inside its interval")
    if lo <= 1.0 <= hi:
        return 1.0
    return evalue_point(lo if est >= 1.0 else hi)


def or_to_rr(odds_ratio, common):
    if odds_ratio <= 0:
        raise ValueError("odds ratio must be positive")
    return math.sqrt(odds_ratio) if common else odds_ratio


def hr_to_rr(hazard_ratio, common):
    if hazard_ratio <= 0:
        raise ValueError("hazard ratio must be positive")
    if not common:
        return hazard_ratio
    return (1.0 - 0.5 ** math.sqrt(hazard_ratio)) / (1.0 - 0.5 ** math.sqrt(1.0 / hazard_ratio))


def smd_to_rr(d):
    return math.exp(0.91 * d)


def rd_to_rr(rd, p0):
    """Risk difference to risk ratio, given the observed risk in the unexposed."""
    if not (0 < p0 < 1):
        raise ValueError("p0 must lie strictly between 0 and 1")
    p1 = p0 + rd
    if not (0 < p1 <= 1):
        raise ValueError("p0 + risk difference must lie in (0, 1]")
    return p1 / p0


def to_rr(measure, value, common=False, p0=None):
    if measure == "rr":
        return value
    if measure == "or":
        return or_to_rr(value, common)
    if measure == "hr":
        return hr_to_rr(value, common)
    if measure == "smd":
        return smd_to_rr(value)
    if measure == "rd":
        if p0 is None:
            raise ValueError("a risk difference needs --p0, the risk in the unexposed")
        return rd_to_rr(value, p0)
    raise ValueError("unknown measure " + measure)


def evalue_report(measure, est, lo=None, hi=None, common=False, p0=None):
    rr = to_rr(measure, est, common, p0)
    out = {"measure": measure, "estimate": est, "rr_used": rr,
           "evalue_point": evalue_point(rr)}
    if lo is not None and hi is not None:
        rr_lo, rr_hi = to_rr(measure, lo, common, p0), to_rr(measure, hi, common, p0)
        rr_lo, rr_hi = min(rr_lo, rr_hi), max(rr_lo, rr_hi)
        out["rr_interval_used"] = [rr_lo, rr_hi]
        out["evalue_interval"] = evalue_interval(rr, rr_lo, rr_hi)
    notes = []
    if measure in ("or", "hr"):
        notes.append("outcome treated as " + ("common" if common else "rare")
                     + "; the E-value depends on that choice")
    if measure == "rd":
        notes.append("converted with the observed unexposed risk p0 held fixed; the "
                     "uncertainty in p0 is not carried into the interval")
    if measure == "smd":
        notes.append("RR = exp(0.91 d) is an approximation for a roughly normal outcome")
    out["notes"] = notes
    return out


def bias_factor(rr_eu, rr_uy):
    if rr_eu < 1 or rr_uy < 1:
        raise ValueError("both confounder associations must be at least 1 (orient them so)")
    return rr_eu * rr_uy / (rr_eu + rr_uy - 1.0)


def adjust_rr(rr_obs, rr_eu, rr_uy):
    """Largest-bias-corrected risk ratio: the true RR is no closer to 1 than this."""
    b = bias_factor(rr_eu, rr_uy)
    return rr_obs / b if rr_obs >= 1 else rr_obs * b


def _round(x, nd=4):
    if isinstance(x, float):
        return round(x, nd)
    if isinstance(x, list):
        return [_round(v, nd) for v in x]
    if isinstance(x, dict):
        return {k: _round(v, nd) for k, v in x.items()}
    return x


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("evalue", help="E-value for an estimate and optional interval")
    e.add_argument("--measure", required=True, choices=["rr", "or", "hr", "smd", "rd"])
    e.add_argument("--est", type=float, required=True)
    e.add_argument("--lo", type=float)
    e.add_argument("--hi", type=float)
    e.add_argument("--common", action="store_true",
                   help="outcome is common (over about 10 percent); default is rare")
    e.add_argument("--p0", type=float, help="risk in the unexposed, for --measure rd")
    a = sub.add_parser("adjust", help="bias-adjust a risk ratio for a stated confounder")
    a.add_argument("--rr", type=float, required=True)
    a.add_argument("--rr-eu", type=float, required=True)
    a.add_argument("--rr-uy", type=float, required=True)
    args = p.parse_args(argv)
    try:
        if args.cmd == "evalue":
            if (args.lo is None) != (args.hi is None):
                raise ValueError("give both --lo and --hi, or neither")
            out = evalue_report(args.measure, args.est, args.lo, args.hi, args.common, args.p0)
        else:
            out = {"rr_observed": args.rr, "bias_factor": bias_factor(args.rr_eu, args.rr_uy),
                   "rr_adjusted": adjust_rr(args.rr, args.rr_eu, args.rr_uy)}
    except ValueError as err:
        print("error: " + str(err), file=sys.stderr)
        return 2
    print(json.dumps(_round(out), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

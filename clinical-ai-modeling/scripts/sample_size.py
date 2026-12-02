#!/usr/bin/env python3
"""Minimum sample size for a binary-outcome clinical prediction model.

Closed forms from Riley et al. (BMJ 2020;368:m441 and Stat Med 2019;38:1276),
written here from the published formulas, using only the standard library.
It covers the three criteria for a binary outcome:

  1. shrinkage: expected uniform shrinkage of at least 0.9
  2. optimism: apparent minus adjusted Nagelkerke R2 of at most 0.05
  3. precision: the overall outcome proportion known within +/- 0.05

For a time-to-event or continuous outcome, or for a final number to go in a
protocol, run the R package pmsampsize. This script is a planning check and a
teaching aid, and it needs no network and no data file.

Usage:
  python3 sample_size.py --prevalence 0.174 --parameters 30 --r2cs 0.288
  python3 sample_size.py --prevalence 0.1 --parameters 20
"""
import argparse
import json
import math
import sys


def max_r2cs(prevalence):
    """Largest possible Cox-Snell R2 for a binary outcome with this prevalence."""
    p = prevalence
    return 1.0 - (p ** p * (1.0 - p) ** (1.0 - p)) ** 2


def n_for_shrinkage(parameters, r2cs, shrinkage):
    """Criterion 1 form: n = P / ((S - 1) ln(1 - R2cs / S))."""
    return parameters / ((shrinkage - 1.0) * math.log(1.0 - r2cs / shrinkage))


def n_shrinkage(parameters, r2cs, shrinkage=0.9):
    return n_for_shrinkage(parameters, r2cs, shrinkage)


def n_optimism(parameters, r2cs, prevalence, delta=0.05):
    """Criterion 2: shrinkage that keeps optimism in Nagelkerke R2 at or below delta."""
    s = r2cs / (r2cs + delta * max_r2cs(prevalence))
    return n_for_shrinkage(parameters, r2cs, s), s


def n_precision(prevalence, margin=0.05, z=1.96):
    """Criterion 3: overall outcome proportion estimated within +/- margin."""
    return (z / margin) ** 2 * prevalence * (1.0 - prevalence)


def r2cs_from_nagelkerke_fraction(prevalence, fraction=0.15):
    """Default when nothing better is known: 15 percent of the maximum Cox-Snell R2.

    Riley et al. suggest this conservative value. A published model for the same
    outcome is better, and so is a value from pmsampsize's cstatistic argument.
    """
    return fraction * max_r2cs(prevalence)


def plan(prevalence, parameters, r2cs=None):
    if not 0.0 < prevalence < 1.0:
        raise ValueError("prevalence must be between 0 and 1 (exclusive)")
    if parameters < 1:
        raise ValueError("parameters must be at least 1")
    used_default = r2cs is None
    if used_default:
        r2cs = r2cs_from_nagelkerke_fraction(prevalence)
    if not 0.0 < r2cs < max_r2cs(prevalence):
        raise ValueError(
            "r2cs must be positive and below the maximum %.4f for this prevalence"
            % max_r2cs(prevalence)
        )
    n1 = n_shrinkage(parameters, r2cs)
    n2, s2 = n_optimism(parameters, r2cs, prevalence)
    n3 = n_precision(prevalence)
    n = max(n1, n2, n3)
    return {
        "prevalence": prevalence,
        "candidate_parameters": parameters,
        "r2_cox_snell_anticipated": round(r2cs, 4),
        "r2_cox_snell_is_default_15_percent_of_max": used_default,
        "max_r2_cox_snell": round(max_r2cs(prevalence), 4),
        "n_criterion_1_shrinkage_0.9": math.ceil(n1),
        "n_criterion_2_optimism_0.05": math.ceil(n2),
        "shrinkage_target_in_criterion_2": round(s2, 4),
        "n_criterion_3_precision_0.05": math.ceil(n3),
        "n_minimum": math.ceil(n),
        "events_minimum": math.ceil(n * prevalence),
        "events_per_candidate_parameter": round(n * prevalence / parameters, 1),
        "binding_criterion": ["1", "2", "3"][[n1, n2, n3].index(n)],
    }


def selftest():
    # Hand arithmetic: a prevalence of 0.5 needs (1.96/0.05)^2 * 0.25 = 384.16, so 385 rows.
    assert math.ceil(n_precision(0.5)) == 385
    # P=10, R2cs=0.2, S=0.9: 10 / (0.1 * -ln(1 - 0.2/0.9)) = 397.9, so 398 rows.
    assert math.ceil(n_shrinkage(10, 0.2)) == 398
    # More candidate parameters never lowers the requirement.
    assert plan(0.2, 20, 0.15)["n_minimum"] > plan(0.2, 10, 0.15)["n_minimum"]
    # With the default R2 (15 percent of its maximum), a rarer outcome needs more rows.
    assert plan(0.05, 10)["n_minimum"] > plan(0.3, 10)["n_minimum"]
    try:
        plan(0.2, 10, 0.9)
    except ValueError:
        pass
    else:
        raise AssertionError("an R2 above the maximum must be refused")
    print("sample_size selftest ok")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--prevalence", type=float, help="outcome proportion")
    ap.add_argument("--parameters", type=int,
                    help="candidate predictor parameters (a factor with k levels counts k-1)")
    ap.add_argument("--r2cs", type=float, help="anticipated Cox-Snell R2 of the final model")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if args.prevalence is None or args.parameters is None:
        ap.error("--prevalence and --parameters are required")
    try:
        result = plan(args.prevalence, args.parameters, args.r2cs)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

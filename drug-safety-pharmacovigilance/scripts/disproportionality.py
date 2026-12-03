#!/usr/bin/env python3
"""Disproportionality statistics for a spontaneous-report 2x2 table.

Standard library only. No network, no file access beyond what Python itself
needs. Run it as `python3 -I disproportionality.py <command> ...`.

Commands
  table   --a A --b B --c C --d D
  totals  --a A --drug-total X --event-total Y --total N
  ebgm    --a A --drug-total X --event-total Y --total N
          --alpha1 --beta1 --alpha2 --beta2 --p      (a fitted prior)
  selftest

The 2x2 table, with "the drug" and "the event" as the person defined them:

                     event      no event
    drug               a           b
    other drugs        c           d

Every result is a hypothesis-generating screening number. None of them is an
incidence, a risk, a relative risk in exposed people or evidence of causation.
The thresholds printed beside a result are conventions from the cited papers.
"""

import argparse
import json
import math
import sys
from statistics import NormalDist

MAX_COUNT = 10 ** 12
EULER_GAMMA = 0.5772156649015329


class Refusal(Exception):
    """The inputs cannot support the statistic. Nothing is guessed."""


# ---------------------------------------------------------------- inputs

def _count(name, value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise Refusal(f"{name} must be a whole number of reports, got {value!r}")
    if value < 0:
        raise Refusal(f"{name} cannot be negative ({value})")
    if value > MAX_COUNT:
        raise Refusal(f"{name} is larger than {MAX_COUNT}; check the units")
    return value


def cells_from_totals(a, drug_total, event_total, total):
    """Derive b, c and d from the four counts a person can usually retrieve."""
    a = _count("a", a)
    drug_total = _count("drug-total", drug_total)
    event_total = _count("event-total", event_total)
    total = _count("total", total)
    if a > drug_total:
        raise Refusal("a (reports with the drug and the event) exceeds the drug total")
    if a > event_total:
        raise Refusal("a (reports with the drug and the event) exceeds the event total")
    b = drug_total - a
    c = event_total - a
    d = total - drug_total - event_total + a
    if d < 0:
        raise Refusal(
            "the totals are inconsistent: drug total plus event total minus a is larger than the "
            "database total, so the cell for neither is negative. The counts were probably taken "
            "from different dates, filters or databases; retrieve all four the same way on the same day"
        )
    return a, b, c, d


# ---------------------------------------------------------------- 2x2 measures

def measures(a, b, c, d, level=0.95, haldane=False):
    a, b, c, d = (_count(n, v) for n, v in (("a", a), ("b", b), ("c", c), ("d", d)))
    if not 0.5 <= level < 1:
        raise Refusal("the confidence level must be at least 0.5 and below 1")
    if a == 0:
        raise Refusal("a is 0: no report has the drug and the event, so there is nothing to screen")
    notes = []
    zero = [n for n, v in (("b", b), ("c", c), ("d", d)) if v == 0]
    ca, cb, cc, cd = float(a), float(b), float(c), float(d)
    if zero:
        if not haldane:
            raise Refusal(
                f"cell(s) {', '.join(zero)} are 0, so PRR and ROR are undefined or unbounded. "
                "Check the counts first. If they are right, pass --haldane to add 0.5 to every cell "
                "(Haldane-Anscombe) and read the result as a rough guide only"
            )
        ca, cb, cc, cd = a + 0.5, b + 0.5, c + 0.5, d + 0.5
        notes.append("0.5 was added to every cell because a cell was 0; treat the interval as rough")
    n = a + b + c + d
    drug_total = a + b
    event_total = a + c
    z = NormalDist().inv_cdf(0.5 + level / 2)
    # proportional reporting ratio
    prr = (ca / (ca + cb)) / (cc / (cc + cd))
    # reporting odds ratio and its interval on the log scale
    ror = (ca * cd) / (cb * cc)
    se_log_ror = math.sqrt(1 / ca + 1 / cb + 1 / cc + 1 / cd)
    ror_lo = math.exp(math.log(ror) - z * se_log_ror)
    ror_hi = math.exp(math.log(ror) + z * se_log_ror)
    # PRR interval on the log scale (the usual large-sample form)
    se_log_prr = math.sqrt(1 / ca - 1 / (ca + cb) + 1 / cc - 1 / (cc + cd))
    prr_lo = math.exp(math.log(prr) - z * se_log_prr)
    prr_hi = math.exp(math.log(prr) + z * se_log_prr)
    # Pearson chi-square without and with Yates continuity correction
    nn = ca + cb + cc + cd
    den = (ca + cb) * (cc + cd) * (ca + cc) * (cb + cd)
    chi2 = nn * (ca * cd - cb * cc) ** 2 / den
    yates = nn * max(abs(ca * cd - cb * cc) - nn / 2, 0) ** 2 / den
    # information component, closed-form approximation (Noren 2006)
    expected = drug_total * event_total / n
    ic = math.log2((a + 0.5) / (expected + 0.5))
    ic_pad = 3.3 * (a + 0.5) ** -0.5 + 2.0 * (a + 0.5) ** -1.5
    if a < 3:
        notes.append("a is below 3; the usual screening rules ask for at least 3 reports")
    if n < 1000:
        notes.append("the database total is small; every ratio here is unstable")
    out = {
        "table": {"a": a, "b": b, "c": c, "d": d, "n": n, "drug_total": drug_total, "event_total": event_total},
        "expected_a_if_independent": expected,
        "prr": prr, "prr_ci": [prr_lo, prr_hi],
        "chi2_pearson": chi2, "chi2_yates": yates,
        "ror": ror, "ror_ci": [ror_lo, ror_hi],
        "ic": ic, "ic_lower": ic - ic_pad, "ic_upper": ic + ic_pad,
        "ci_level": level,
        "conventions_met": {
            "evans_2001_prr_ge_2_chi2_ge_4_a_ge_3": bool(prr >= 2 and chi2 >= 4 and a >= 3),
            "ror_lower_bound_gt_1_a_ge_3": bool(ror_lo > 1 and a >= 3),
            "ic_lower_bound_gt_0": bool(ic - ic_pad > 0),
        },
        "notes": notes,
        "meaning": "screening numbers for a hypothesis; not incidence, not risk, not causation",
    }
    return out


# ---------------------------------------------------------------- gamma functions

def digamma(x):
    if x <= 0:
        raise Refusal("digamma needs a positive argument")
    result = 0.0
    while x < 8.0:
        result -= 1.0 / x
        x += 1.0
    inv = 1.0 / x
    inv2 = inv * inv
    result += math.log(x) - 0.5 * inv - inv2 * (
        1.0 / 12 - inv2 * (1.0 / 120 - inv2 * (1.0 / 252 - inv2 * (1.0 / 240 - inv2 * (1.0 / 132))))
    )
    return result


def gamma_cdf(shape, rate, x):
    """Regularised lower incomplete gamma P(shape, rate * x)."""
    if x <= 0:
        return 0.0
    z = rate * x
    if z < shape + 1.0:
        term = 1.0 / shape
        total = term
        k = shape
        for _ in range(100000):
            k += 1.0
            term *= z / k
            total += term
            if abs(term) < abs(total) * 1e-16:
                break
        return min(1.0, total * math.exp(-z + shape * math.log(z) - math.lgamma(shape)))
    tiny = 1e-300
    b = z + 1.0 - shape
    c = 1.0 / tiny
    dd = 1.0 / b
    h = dd
    for i in range(1, 100000):
        an = -i * (i - shape)
        b += 2.0
        dd = an * dd + b
        if abs(dd) < tiny:
            dd = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        dd = 1.0 / dd
        delta = dd * c
        h *= delta
        if abs(delta - 1.0) < 1e-16:
            break
    upper = math.exp(-z + shape * math.log(z) - math.lgamma(shape)) * h
    return max(0.0, 1.0 - upper)


# ---------------------------------------------------------------- EBGM

def _check_prior(alpha1, beta1, alpha2, beta2, p):
    for name, v in (("alpha1", alpha1), ("beta1", beta1), ("alpha2", alpha2), ("beta2", beta2)):
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or v <= 0:
            raise Refusal(f"{name} must be a positive number from a prior fitted to a full report table")
    if not isinstance(p, (int, float)) or isinstance(p, bool) or not 0 <= p <= 1:
        raise Refusal("p must be between 0 and 1")


def _log_negbin(n, alpha, beta, expected):
    return (math.lgamma(alpha + n) - math.lgamma(alpha) - math.lgamma(n + 1)
            + alpha * math.log(beta / (beta + expected)) + n * math.log(expected / (beta + expected)))


def ebgm(a, drug_total, event_total, total, alpha1, beta1, alpha2, beta2, p):
    """Empirical Bayes geometric mean with a two-component gamma prior (MGPS form).

    The prior must have been fitted to the whole table of drug-event pairs. This
    function does not fit one, and a prior borrowed from another database or
    period gives a number that means nothing.
    """
    a = _count("a", a)
    drug_total = _count("drug-total", drug_total)
    event_total = _count("event-total", event_total)
    total = _count("total", total)
    if total == 0 or drug_total > total or event_total > total:
        raise Refusal("the totals are inconsistent with the database total")
    if a > min(drug_total, event_total):
        raise Refusal("a exceeds the drug total or the event total")
    _check_prior(alpha1, beta1, alpha2, beta2, p)
    expected = drug_total * event_total / total
    if expected <= 0:
        raise Refusal("the expected count is 0, so the ratio is undefined")
    if p in (0, 1):
        q = float(p)
    else:
        l1 = math.log(p) + _log_negbin(a, alpha1, beta1, expected)
        l2 = math.log(1 - p) + _log_negbin(a, alpha2, beta2, expected)
        m = max(l1, l2)
        q = math.exp(l1 - m) / (math.exp(l1 - m) + math.exp(l2 - m))
    s1, r1 = alpha1 + a, beta1 + expected
    s2, r2 = alpha2 + a, beta2 + expected
    e_log = q * (digamma(s1) - math.log(r1)) + (1 - q) * (digamma(s2) - math.log(r2))

    def cdf(x):
        return q * gamma_cdf(s1, r1, x) + (1 - q) * gamma_cdf(s2, r2, x)

    def quantile(prob):
        lo, hi = 0.0, 1.0
        while cdf(hi) < prob:
            hi *= 2.0
            if hi > 1e12:
                raise Refusal("the posterior is too wide to bound; check the prior")
        for _ in range(200):
            mid = (lo + hi) / 2
            if cdf(mid) < prob:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    return {
        "a": a, "expected": expected, "observed_over_expected": a / expected,
        "weight_of_component_1": q,
        "ebgm": math.exp(e_log), "eb05": quantile(0.05), "eb95": quantile(0.95),
        "conventions_met": {"eb05_gt_2": bool(quantile(0.05) > 2)},
        "notes": ["valid only if the prior was fitted to the whole table of drug-event pairs of this database and period"],
        "meaning": "a shrunken ratio of observed to expected reports; a screening number, not a risk",
    }


# ---------------------------------------------------------------- command line

def _fmt(x):
    return f"{x:.4f}" if isinstance(x, float) else str(x)


def print_measures(r):
    t = r["table"]
    print("Table: a={a} b={b} c={c} d={d} (database total {n}; drug total {drug_total}; event total {event_total})".format(**t))
    print(f"Expected a if the drug and the event were unrelated: {r['expected_a_if_independent']:.4f}")
    print(f"PRR  {_fmt(r['prr'])}  ({int(r['ci_level']*100)}% CI {_fmt(r['prr_ci'][0])} to {_fmt(r['prr_ci'][1])})")
    print(f"Chi-square (Pearson) {_fmt(r['chi2_pearson'])}; with Yates correction {_fmt(r['chi2_yates'])}")
    print(f"ROR  {_fmt(r['ror'])}  ({int(r['ci_level']*100)}% CI {_fmt(r['ror_ci'][0])} to {_fmt(r['ror_ci'][1])})")
    print(f"IC   {_fmt(r['ic'])}  (approximate interval {_fmt(r['ic_lower'])} to {_fmt(r['ic_upper'])})")
    print("Conventions (screening rules from the literature, not proof):")
    names = {
        "evans_2001_prr_ge_2_chi2_ge_4_a_ge_3": "PRR at least 2, chi-square at least 4, a at least 3 (Evans 2001)",
        "ror_lower_bound_gt_1_a_ge_3": "ROR lower bound above 1 with a at least 3 (van Puijenbroek 2002)",
        "ic_lower_bound_gt_0": "IC lower bound above 0 (Bate 1998; Noren 2006)",
    }
    for k, v in r["conventions_met"].items():
        print(f"  {'met' if v else 'not met'}: {names[k]}")
    for n in r["notes"]:
        print(f"Note: {n}")
    print("Meaning: " + r["meaning"] + ".")


def _selftest():
    r = measures(20, 80, 200, 9700)
    assert abs(r["prr"] - 9.9) < 1e-9
    assert abs(r["ror"] - 12.125) < 1e-9
    assert abs(digamma(1.0) + EULER_GAMMA) < 1e-12
    assert abs(gamma_cdf(1.0, 1.0, 2.0) - (1 - math.exp(-2.0))) < 1e-12
    print("selftest ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("table", "totals", "ebgm"):
        p = sub.add_parser(name)
        p.add_argument("--json", action="store_true", help="print JSON instead of text")
        if name == "table":
            for k in "abcd":
                p.add_argument(f"--{k}", type=int, required=True)
        else:
            p.add_argument("--a", type=int, required=True)
            p.add_argument("--drug-total", type=int, required=True)
            p.add_argument("--event-total", type=int, required=True)
            p.add_argument("--total", type=int, required=True)
        if name != "ebgm":
            p.add_argument("--level", type=float, default=0.95)
            p.add_argument("--haldane", action="store_true")
        else:
            for k in ("alpha1", "beta1", "alpha2", "beta2", "p"):
                p.add_argument(f"--{k.replace('_', '-')}", type=float, required=True)
    sub.add_parser("selftest")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "selftest":
            _selftest()
            return 0
        if args.cmd == "table":
            res = measures(args.a, args.b, args.c, args.d, args.level, args.haldane)
        elif args.cmd == "totals":
            a, b, c, d = cells_from_totals(args.a, args.drug_total, args.event_total, args.total)
            res = measures(a, b, c, d, args.level, args.haldane)
        else:
            res = ebgm(args.a, args.drug_total, args.event_total, args.total,
                       args.alpha1, args.beta1, args.alpha2, args.beta2, args.p)
    except Refusal as err:
        print(f"Refused: {err}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    elif args.cmd == "ebgm":
        print(f"a={res['a']}, expected {res['expected']:.4f}, observed over expected {res['observed_over_expected']:.4f}")
        print(f"EBGM {_fmt(res['ebgm'])}  EB05 {_fmt(res['eb05'])}  EB95 {_fmt(res['eb95'])}  (component 1 weight {_fmt(res['weight_of_component_1'])})")
        print("Convention (not proof): EB05 above 2 (Szarfman 2002): " + ("met" if res["conventions_met"]["eb05_gt_2"] else "not met"))
        for n in res["notes"]:
            print(f"Note: {n}")
        print("Meaning: " + res["meaning"] + ".")
    else:
        print_measures(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())

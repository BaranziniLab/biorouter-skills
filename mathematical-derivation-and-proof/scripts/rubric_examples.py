#!/usr/bin/env python3
"""Exact checks of the worked examples in references/proof-audit-rubric.md.

Standard library only; no network; no input files. Every number below is
invented or textbook, and the script prints each one with the value the rubric
quotes, then exits non-zero if any of them disagrees. Run it with
`python3 -I rubric_examples.py`.
"""

from fractions import Fraction
import math
import sys

failures = []


def check(label, got, want, tol=1e-9):
    ok = abs(float(got) - float(want)) <= tol
    print(f"{'ok  ' if ok else 'FAIL'} {label}: {float(got):.6g} (rubric says {float(want):.6g})")
    if not ok:
        failures.append(label)


# 1. Clustered variance. m observations per cluster, intra-class correlation rho.
# The variance of the mean of n = G*m observations is sigma^2 * deff / n with
# deff = 1 + (m - 1) * rho. A proof that treats the observations as independent
# reports sigma^2 / n and understates the variance by the factor deff.
m, rho = 20, Fraction(1, 20)
deff = 1 + (m - 1) * rho
check("design effect, m=20, rho=0.05", deff, Fraction(39, 20))

# 2. A parameter that enters only through a product is not identified.
# y = a * b * x. The pairs (a, b) = (2, 3) and (3, 2) give the same mean for
# every x, so no estimator can tell them apart from the distribution of y.
for x in (Fraction(1, 2), 1, 7):
    assert 2 * 3 * x == 3 * 2 * x
print("ok   (a, b) = (2, 3) and (3, 2) give identical means: only a*b = 6 is identified")

# 3. A likelihood ratio test of a single variance component at zero.
# The usual chi-square(1) reference is wrong on the boundary. The asymptotic
# null law is the 50:50 mixture of chi-square(0) and chi-square(1), so the tail
# probability above t > 0 is half the chi-square(1) tail.
def chi2_1_tail(t):
    return math.erfc(math.sqrt(t / 2.0))

t = 2.705543454095404  # the 90th percentile of chi-square(1)
check("chi2(1) tail at t=2.7055", chi2_1_tail(t), 0.10, tol=1e-6)
check("boundary mixture tail at t=2.7055", 0.5 * chi2_1_tail(t), 0.05, tol=1e-6)

# 4. Convergence in probability is not almost sure convergence.
# X_n independent Bernoulli(1/n). P(X_n = 1) -> 0, so X_n -> 0 in probability.
# The probability of no success among indices n+1..N is prod (1 - 1/k) = n / N,
# which tends to 0 as N grows, so a success occurs infinitely often almost
# surely (second Borel-Cantelli lemma) and X_n does not converge almost surely.
n, N = 1000, 100000
prod = Fraction(1)
for k in range(n + 1, N + 1):
    prod *= Fraction(k - 1, k)
check("P(no success among 1001..100000)", prod, Fraction(n, N))

# 5. The odds ratio is not collapsible.
# Randomized exposure, a binary prognostic covariate Z with P(Z=1)=1/2, and a
# conditional odds ratio of exactly 2 in both strata. The marginal odds ratio
# is smaller even though Z is balanced and there is no confounding.
def risk_from_odds(o):
    return o / (1 + o)

control = {0: Fraction(1, 10), 1: Fraction(1, 2)}
treated = {z: risk_from_odds(2 * (r / (1 - r))) for z, r in control.items()}
p_c = sum(control.values()) / 2
p_t = sum(treated.values()) / 2
marginal_or = (p_t / (1 - p_t)) / (p_c / (1 - p_c))
check("conditional odds ratio, stratum 0",
      (treated[0] / (1 - treated[0])) / (control[0] / (1 - control[0])), 2)
check("marginal odds ratio", marginal_or, 1.719, tol=5e-4)

# 6. Panel size for a pigeonhole stopping rule.
def panel_size(confirm, refute):
    return confirm + refute - 1

check("panel size for 4 to confirm and 2 to refute", panel_size(4, 2), 5)
check("panel size for 5 to confirm and 3 to refute", panel_size(5, 3), 7)

print("all checks agree" if not failures else f"{len(failures)} disagree: {failures}")
sys.exit(1 if failures else 0)

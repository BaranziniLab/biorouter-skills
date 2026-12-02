#!/usr/bin/env python3
"""Dry run of a registered analysis against simulated data.

Shows the pattern the preregistering-analysis skill asks for: the analysis
function and the decision rule are written and run on invented data BEFORE the
registration is frozen, so the rule is known to work and its error rates are
known. Replace analyse() and the simulator with your own; keep the structure.

Standard library only. Seeded, so every run prints the same numbers. Writes
nothing to disk. Not a power calculation for a real study: the data are invented.

    python3 dry_run_example.py
"""
import random
import statistics
from statistics import NormalDist

SEED = 20260101          # fixed in the registration
N_PER_GROUP = 200        # fixed in the registration
SESOI = 0.30             # smallest effect size of interest, in SD units (registered, with its reason)
ALPHA = 0.05             # two one-sided tests, each at ALPHA
N_SIMS = 400


def simulate(rng, true_effect):
    """Invented data: two groups, unit SD, a known true difference."""
    control = [rng.gauss(0.0, 1.0) for _ in range(N_PER_GROUP)]
    treated = [rng.gauss(true_effect, 1.0) for _ in range(N_PER_GROUP)]
    return control, treated


def analyse(control, treated):
    """The registered analysis: difference in means with a 1 - 2*ALPHA interval.

    Normal approximation to keep the example dependency free; a real plan names
    its exact model."""
    diff = statistics.fmean(treated) - statistics.fmean(control)
    se = (statistics.variance(treated) / len(treated) + statistics.variance(control) / len(control)) ** 0.5
    z = NormalDist().inv_cdf(1 - ALPHA)
    return diff, diff - z * se, diff + z * se  # 90% interval = two one-sided tests at 5%


def decide(diff, lo, hi):
    """The registered decision rule, written before any real outcome is seen.

    supported     the interval lies above zero and the estimate exceeds the SESOI
                  (a positive effect that is large enough to matter)
    falsified     the interval lies inside (-SESOI, +SESOI): equivalent to no effect of interest
    inconclusive  anything else: the data cannot tell the two apart
    """
    if lo > 0 and diff >= SESOI:
        return "supported"
    if lo > -SESOI and hi < SESOI:
        return "falsified"
    return "inconclusive"


def run(true_effect, label):
    rng = random.Random(SEED)
    counts = {"supported": 0, "falsified": 0, "inconclusive": 0}
    for _ in range(N_SIMS):
        counts[decide(*analyse(*simulate(rng, true_effect)))] += 1
    shares = {k: round(v / N_SIMS, 3) for k, v in counts.items()}
    print("%-34s %s" % (label, shares))
    return shares


if __name__ == "__main__":
    print("n per group %d, SESOI %.2f SD, %d simulated studies each" % (N_PER_GROUP, SESOI, N_SIMS))
    null = run(0.0, "true effect 0 (null)")
    at_sesoi = run(SESOI, "true effect = SESOI")
    large = run(0.6, "true effect 2 x SESOI")
    # The rule is acceptable only if these hold; if not, change the rule or the sample size
    # BEFORE freezing, not after.
    assert null["supported"] <= 0.05, "false 'supported' rate under the null is too high"
    assert large["supported"] >= 0.80, "too little power to support a large effect"
    print("dry run passed: the registered rule behaves as intended on invented data")

# Simulation-based recovery and coverage

Part of `research-code-hardening`. A fit that runs and returns numbers has not shown that it can recover a true value. Simulate data from a known truth, apply the real analysis code, and check what comes back. This tests the method and the code together, never the values the code gives on the real data, so those stay `UNVERIFIED` until a reference checks them.

## The loop

1. **Choose truths.** Parameter values that look like the real problem (sample size, effect size, noise, missingness), plus at least one setting that is harder than the real one.
2. **Generate data from the model the analysis assumes**, with a local generator and one independent stream per replication (`determinism.md`). Save the seed of each replication.
3. **Run the real analysis code**, unchanged, on each simulated data set. Do not write a second, simpler copy of the estimator for the test.
4. **Record, for every replication,** the estimate, its standard error or interval, whether it converged, and any warning. A replication that failed is data: count it, never drop it from the average.
5. **Summarise** with the measures below, each with its Monte Carlo error.

## Measures

| Measure | How | What a problem looks like |
|---|---|---|
| Bias | mean of (estimate minus truth) | consistently above or below zero beyond its Monte Carlo error |
| Spread and error | standard deviation of the estimates; root mean squared error | RMSE far above the spread means bias dominates |
| Coverage | share of replications whose interval contains the truth | below the nominal level means intervals that are too narrow |
| Interval width | mean width | very wide with exact coverage means a weak method; narrow with low coverage means overconfidence |
| Type I error | share of rejections when the null is true | above the nominal level inflates false positives |
| Power | share of rejections at a stated true effect | too low for the planned study |
| Convergence rate | share of replications that converged | failures concentrated in some settings |
| Bias in the standard error | mean estimated SE divided by the standard deviation of the estimates | a ratio far from 1 |

Every measure from a finite number of replications `R` has Monte Carlo error. For a proportion `p` (coverage, type I error) it is about `sqrt(p * (1 - p) / R)`: with `R = 1000` and `p = 0.95` that is about 0.007, and with `R = 10000` about 0.002. So with 1000 replications an observed coverage of 0.94 is within noise of 0.95, and 0.92 is not. Report the Monte Carlo error beside each number, and choose `R` so it is smaller than the departure you care about.

## Tests that follow from it

- **Recovery.** The mean of the estimates is within a derived multiple of the Monte Carlo error of the truth.
- **Calibration under the null.** Simulate with no effect: p-values should be close to uniform on [0, 1] and the rejection rate near the nominal level. A histogram is a diagnostic; a test of the rejection rate is the assertion.
- **Bayesian models.** Draw a parameter from the prior, simulate data, fit, and record the rank of the true value among the posterior draws; the ranks should be uniform across replications (simulation-based calibration). A pile-up at the ends means an overconfident posterior, a hump in the middle an underconfident one.
- **Misspecification.** Repeat with data from a model that breaks one assumption at a time (heavier tails, correlated errors, a batch effect, missing not at random). Report where the method stops working; that bracket is part of the result.
- **Identifiability edge.** Shrink the sample or the effect until the fit stops recovering the truth, and note the point. A method whose limits are unknown is not hardened.
- **Small samples.** Include the smallest sample size you would run in practice. Large-sample intervals are often too narrow there (the demo below shows it for a mean).

## A worked example

`scripts/recovery_demo.py` simulates the mean of a normal sample with a known truth, builds 95 percent intervals two ways (a normal quantile of 1.96 and the Student t quantile) and reports coverage with its Monte Carlo error. It uses only the Python standard library and invented numbers:

```
python3 -I scripts/recovery_demo.py --n 10 --reps 20000 --seed 7
```

With a sample of 10, the normal-quantile interval covers about 92 percent of the time and the t interval about 95 percent. The demo exits non-zero when a coverage lies further from its expected value than four Monte Carlo errors, which is the shape of a test you would put in CI.

## What to report

The truths and settings simulated, the number of replications, each measure with its Monte Carlo error, the replications that failed and why, the settings where the method breaks, and the seed that regenerates the study.

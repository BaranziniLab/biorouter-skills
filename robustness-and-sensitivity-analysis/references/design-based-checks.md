# Checks tied to the design

Pick the section for the design. Each check says what result would count as failure, because a
check that cannot fail does not belong in the report.

## Baseline first

Before any sensitivity analysis, write down the baseline: the target parameter, the point
estimate and its standard error method, the interval, the identification strategy, the controls,
the sample and N, the fixed effects and the clustering level. If it is unclear which result is
the main one, use the one the abstract states. Skip methods that do not apply to the design
rather than forcing them.

| Identification strategy | Primary check | Secondary |
|---|---|---|
| Selection on observables | E-value or robustness value, Oster delta | specification curve, negative controls |
| IV | exclusion violation bounds, weak-IV robust inference | specification curve over instrument sets and controls |
| Difference in differences, event study | HonestDiD bounds | pre-trend power, functional form, specification curve |
| RDD | bandwidth, polynomial and placebo cutoffs | donut hole, density test, covariate balance |
| Synthetic control | placebo in space and in time | leave-one-donor-out, pre-fit quality |
| Structural estimation | parameter perturbation | starting values, moment selection |

## Instrumental variables: exclusion violations

The exclusion restriction (the instrument affects the outcome only through the exposure) cannot be
tested; test how much a violation matters. Write the structural equation `Y = X*beta + Z*gamma + e`
and treat gamma, the direct effect of Z on Y, as the unknown that equals zero in the baseline.
Conley, Hansen and Rossi (2012) give three ways to relax it:

| Approach | Use when |
|---|---|
| Local to zero: gamma drawn from a normal with a variance you set | you have a prior on the violation size |
| Union of confidence intervals over a grid of gamma | no strong prior; map the whole sensitivity |
| Support restriction: gamma between stated bounds | you can bound the direct effect |

Stata: `plausexog`. In R or Python, loop over a grid of gamma and re-estimate.

For one instrument and one exposure there is a useful identity. With reduced-form coefficient rho
(Y on Z) and first-stage coefficient pi (X on Z), the IV estimate for a given gamma is
`beta(gamma) = (rho - gamma) / pi`. So a direct effect equal to 30 percent of the reduced form
moves the point estimate by 30 percent, and beta is zero exactly at gamma = rho. The breakdown
gamma for the **interval** is smaller; find it on the grid and state it as a share of rho.
There is no shared cutoff for a "large enough" share; judge it against what is known about direct
pathways.

Also report weak-instrument robust inference. Do not use "first-stage F above 10" as the rule:
use the effective F and Anderson-Rubin or tF-adjusted intervals (Lee, McCrary, Moreira and Porter 2022).

## Difference in differences and event studies

- **Do not treat an insignificant pre-trend test as proof of parallel trends.** Roth (2022) shows
  pretests have low power against trends that matter and that conditioning on passing them can
  distort the estimates. Report the power of the pretest against a stated trend (for example a
  trend that would explain the effect), using `pretrends`.
- **Bound the effect under a stated violation.** Rambachan and Roth (2023), `HonestDiD`: restrict
  how far post-treatment differences in trends can depart from the pre-treatment ones, either by
  relative magnitudes (post-trend deviation at most M-bar times the largest pre-period deviation)
  or by smoothness (bounded change of slope, M). Plot the robust interval across M or M-bar and
  report the **breakdown value** at which it first includes zero. M-bar = 1 reads "the post
  period may deviate as much as the worst pre-period did".
- **Staggered adoption.** The failure of two-way fixed effects is that already-treated units act
  as controls. Use a heterogeneity-robust estimator (Callaway and Sant'Anna, Sun and Abraham,
  stacked) before doing sensitivity work; estimator choice is in `econometrics-toolkit`.
- Also check anticipation (effects before treatment), composition changes, and a different
  functional form of the outcome (log or levels): parallel trends hold on one scale only.

## Regression discontinuity

- **Placebo cutoffs.** Re-estimate at fake thresholds away from the true one, using only data on
  one side of it. Effects there should be near zero; report how many of K placebo cutoffs are
  larger in magnitude than the real one (the smallest possible rank p-value is 1 / (K + 1)).
- **Bandwidth and polynomial.** Plot the estimate across a range of bandwidths and polynomial orders
  (the bandwidth should not be tuned to the answer). Report the data-driven bandwidth too.
- **Density and balance.** Test manipulation of the running variable (`rddensity`, McCrary) and
  covariate balance at the cutoff. Run a donut hole that drops observations nearest the cutoff.

## Synthetic control and interrupted time series

- **Placebo in space.** Apply the method to each untreated donor as if treated. Compare the
  treated unit's post-to-pre fit ratio with the donors' (Abadie, Diamond and Hainmueller 2010);
  the rank over J + 1 units is an exact-style p-value, never smaller than 1 / (J + 1).
- **Placebo in time.** Move the treatment date earlier, where nothing happened, and estimate the
  "effect". Repeat over K earlier dates to see what the method produces when the truth is zero,
  then ask whether the real effect lies outside that distribution. CausalPy implements a
  Bayesian version with a hierarchical model of the no-effect distribution (`PlaceboInTime`);
  a simple version counts the share of placebo effects at least as large in magnitude as the real one.
  A placebo run with too few pre-period points has no power; say so.
- **Leave-one-out.** Drop each donor in turn; large swings show dependence on one unit.
- **Pre-treatment fit.** A poor pre-period fit makes any post-period effect uninterpretable.

## Partial identification and breakdown frontiers

When the point-identifying assumptions are doubtful, report what survives without them.

- **Manski bounds.** With an outcome known to lie in [a, b], the no-assumption bounds on an
  average treatment effect always have width b - a. Add one assumption at a time (monotone
  treatment response, monotone selection, a bound on the selection effect) and show how the
  bounds narrow.
- **Breakdown frontier** (Masten and Poirier 2020). Find the weakest assumption under which the
  conclusion still holds, in two or more dimensions together (for example confounding strength
  and exclusion violation). A point on the frontier says "the conclusion fails if confounding is
  this strong and the instrument is this invalid together". Single-parameter checks (E-value,
  Oster delta, Conley breakdown) are one-dimensional breakdown points.
- State the conclusion first (sign, significance, a magnitude threshold) and compute the frontier
  for that conclusion.

## References

- Conley TG, Hansen CB, Rossi PE. Plausibly exogenous. Rev Econ Stat 2012;94:260-272.
- Lee DS, McCrary J, Moreira MJ, Porter J. Valid t-ratio inference for IV. Am Econ Rev 2022;112:3260-3290.
- Roth J. Pretest with caution: event-study estimates after testing for parallel trends. Am Econ Rev Insights 2022;4:305-322.
- Rambachan A, Roth J. A more credible approach to parallel trends. Rev Econ Stud 2023;90:2555-2591.
- Abadie A, Diamond A, Hainmueller J. Synthetic control methods for comparative case studies. J Am Stat Assoc 2010;105:493-505.
- Lee DS, Lemieux T. Regression discontinuity designs in economics. J Econ Lit 2010;48:281-355.
- Manski CF. Partial Identification of Probability Distributions. Springer, 2003.
- Masten MA, Poirier A. Inference on breakdown frontiers. Quant Econ 2020;11:41-111.
- CausalPy documentation, `PlaceboInTime`, PyMC Labs.

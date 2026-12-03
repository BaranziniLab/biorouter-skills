# Design checklists

One checklist per design, in the order to run them. Each design has an id in `scripts/gate_record.py`;
the item ids below are the ones that script accepts. Phases run in order: phase 1 (the claim is well
posed) for every design, then phase 2 (the core assumption), then phase 3 (diagnostics and robustness).
Stop at the first phase with a failed item. A failed phase 2 item makes the phase 3 diagnostics beside
the point: do not tune bandwidths for a design whose cutoff can be gamed, and do not run balance
tables for an instrument that fails exclusion.

This file says what to check and what counts as a failure. It does not name estimators package by
package; for the model, the standard errors and the software, go to `econometrics-toolkit`.

## Phase 1 for every design

Estimand, source of variation, timing, comparison group with overlap, unit of inference, and every
identifying assumption written down and marked testable or untestable (the six universal items). If the
estimand cannot be said in one sentence, there is a dataset and no causal question yet.

## `rct`

- Phase 2: the allocation record matches the arms analysed; the primary analysis follows assignment
  (intention to treat). A per-protocol or complier estimate is a different, observational-style
  estimand and is labelled so.
- Phase 3: missing outcomes counted by arm with reasons; outcome, covariates and analysis fixed before
  outcomes were seen, with departures listed.
- A baseline balance table does not test whether randomisation worked; chance imbalance is expected,
  and a significant baseline p-value is a prompt to check the allocation process, not a verdict.
- Trial protocols and clinical-trial statistics belong to `clinical-biostatistics`.

## `observational`

- Phase 2: a causal graph or written rationale for the adjustment set, drawn before estimates are seen
  (see `dag-in-code.md`); no mediator, collider or descendant of the exposure in the set unless a direct
  effect is the estimand (see `biases.md`).
- Phase 3: overlap shown and the estimand restated for the population with support; sensitivity to
  unmeasured confounding quantified. Quantitative bounds belong to `robustness-and-sensitivity-analysis`.
- Adjustment for measured confounders only removes measured confounding. Treat "we controlled for
  everything available" as a description of the data, not an identification argument.
- Treatment comparisons from health records or registries go to `target-trial-emulation`, which fixes
  eligibility, time zero and treatment strategies before the data are touched.

## `iv`

- Phase 2, exclusion: the instrument affects the outcome only through the exposure. Argue it from how
  the instrument works, and write at least two stories under which it would fail. Exclusion is never
  testable with one instrument.
- Phase 2, independence: as good as random given the controls. Check balance of pre-instrument
  covariates across instrument values.
- Phase 3, relevance: report the first-stage strength as an effective F statistic that matches the error
  structure in use (heteroskedasticity or clustering), not the classical F. F above 10 is a historical
  rule of thumb (Staiger and Stock, 1997) tied to bias and size distortion under conditions that
  often fail, and it is never the rule for valid inference. For
  the just-identified case, a conventional 5 percent t test has the right size only when the first-stage
  F is very large: about 104.7 (Lee, McCrary, Moreira and Porter, 2022, who propose the tF procedure
  that adjusts the critical value to the observed F). Anderson-Rubin confidence sets stay valid at any
  instrument strength and are the safe default when strength is uncertain.
- Phase 3, monotonicity: for a local average treatment effect reading, argue that no one is pushed the
  wrong way by the instrument, and describe who the compliers are. An IV estimate is not the average
  effect for everyone.
- Many instruments, or instruments that are lags or functions of the regressors, need extra care: say
  what makes each one separately defensible.

## `did`

- Phase 2, parallel trends: argue that treated units would have followed the comparison units' path
  without treatment, from the setting, and on the scale of the outcome (parallel in levels is not
  parallel in logs). The assumption concerns an unseen counterfactual and cannot be tested. A
  non-significant pre-trend test does not establish parallel trends: such tests have low power against
  violations that matter, and conditioning on passing them biases the estimate (Roth, 2022).
- Phase 2, no anticipation: nothing changed before the treatment date. If behaviour moved early, drop
  the anticipation window from the pre-period.
- Phase 3: stable composition of units, or the repeated cross-section stated; event-study leads shown
  with intervals together with the power to detect a violation of a size that would change the
  conclusion; where leads are not flat or power is low, report how large a trend violation the result
  tolerates (a bounded-violation sensitivity analysis, Rambachan and Roth, 2023).
- Clustering follows the level at which treatment varies. With few clusters, or few treated clusters,
  ordinary cluster-robust errors over-reject; use small-sample methods (wild cluster bootstrap) and
  say how many clusters there are. There is no single safe count, so report it.

## `staggered_did`

- Phase 2, estimator: when units start treatment at different dates, plain two-way fixed effects
  compares later-treated units with already-treated units. If effects change over time or differ by
  cohort, those already-treated controls carry their own treatment effects, the weights on some
  comparisons turn negative and the estimate can have the wrong sign (Goodman-Bacon, 2021; de
  Chaisemartin and D'Haultfoeuille, 2020). Use an estimator that avoids it: group-time effects with
  clean controls (Callaway and Sant'Anna, 2021), interaction-weighted (Sun and Abraham, 2021),
  imputation (Borusyak, Jaravel and Spiess, 2024), or stacked comparisons. Show two-way fixed effects
  only as a comparison, with its decomposition.
- Phase 2, control group: never-treated versus not-yet-treated controls changes the assumption and the
  estimand; choose and defend one.
- Phase 3: state how group-time effects are aggregated (by cohort, calendar time or event time) and
  why; event-study estimates by relative time use a heterogeneity-robust method, with leads and
  intervals, and the same pre-trend cautions as `did`.
- A treatment that switches on and off, or has dose, needs an estimator built for it; say which.

## `rdd`

- Phase 2, no sorting: units cannot precisely steer the running variable across the cutoff. Run a
  density test at the cutoff and read it with the story: a clean test with an obvious way to manipulate
  the score is still a concern, and a significant test can reflect heaping in rounded scores.
- Phase 2, local fit: estimate near the cutoff with local linear or low-order fits, not a global
  high-order polynomial, whose weights concentrate far from the cutoff (Gelman and Imbens, 2019).
- Phase 3: pre-determined covariates smooth through the cutoff; results across bandwidths, placebo
  cutoffs where nothing should happen, and a donut around the cutoff. The estimate is local to units
  at the cutoff; do not state it for the whole population. Fuzzy designs are instrumental-variable
  problems and also take the `iv` items.

## `scm`

- Phase 2: donor pool justified, and without units hit by the same shock or by spillover from the
  treated unit; pre-treatment fit close relative to the size of the effect, over a pre-period long
  enough to constrain the weights. A poor fit means no valid synthetic control, so consider an
  augmented or synthetic difference-in-differences variant instead of reading the gap.
- Phase 3: inference by placebo-in-space (apply the method to each donor and compare), placebo-in-time,
  and leave-one-donor-out. Look at the weights: one odd donor carrying the result is a finding.

## `its`

- Phase 2: enough pre-intervention points to estimate trend and seasonality, and an intervention date
  fixed before looking at the series; other events at the same date listed and addressed, with a
  comparison series wherever one exists. A single series with no control cannot tell an intervention
  from anything else that happened then.
- Phase 3: autocorrelation modelled or inference robust to it; effect shape (level, slope, temporary or
  lasting) chosen in advance. A regression kink design is the same idea with a change in slope at a
  threshold: its core assumption is smoothness of everything else through the kink, and it needs a
  density and covariate-smoothness check like `rdd`.

## `matching`

- Phase 2: balance after matching or weighting is shown for every covariate, with the balance rule
  stated beforehand (standardised differences are a diagnostic, not a pass mark); trimmed and unmatched
  units counted and the estimand restated for the retained population.
- Phase 3: standard errors account for the matching or weighting step (an ordinary bootstrap is not
  generally valid for nearest-neighbour matching with replacement; Abadie and Imbens, 2008); matching
  on observables removes only measured confounding, so state that and quantify the unmeasured case.
- Matching is the weakest of the quasi-experimental routes: choose it when no design with an
  identifying story is available, and say so.

## `shift_share`

- Phase 2: identification comes either from exogenous shares or from exogenous shocks. Say which, and
  argue it (Goldsmith-Pinkham, Sorkin and Swift, 2020; Borusyak, Hull and Jaravel, 2022).
- Phase 3: standard errors that account for units sharing the same shock exposure (exposure-robust, as
  in Adao, Kolesar and Morales, 2019), not only clustering by region; shares or shocks checked against
  predetermined characteristics and pre-trends; the few shocks or shares that carry the estimate named.

## `dml`

- Phase 2: a causal contrast and an identification argument first, then a learner. Flexible machine
  learning estimates nuisance functions; it does not supply identification.
- Phase 3: cross-fitting so nuisance models are fitted on other folds; held-out diagnostics for each
  nuisance model; estimated propensities away from 0 and 1 and the share trimmed reported. Estimation
  itself goes to `causal-heterogeneity-policy-learning`.

## `survival`

- Phase 2: time zero is the same for every unit and is the moment eligibility, assignment and the start
  of follow-up line up; any gap between them is immortal time (see `biases.md`). Censoring argued as
  non-informative given covariates, or handled with weights.
- Phase 3: a hazard ratio mixes the effect with who remains at risk over time, so it is not a causal
  effect on its own; report a risk or survival difference at a stated horizon next to it. Time-varying
  exposure and confounders call for a method built for them (inverse probability weighting of marginal
  structural models, or the parametric g-formula), which `target-trial-emulation` lays out.

## Mediation, Mendelian randomisation and genetic instruments

Mediation analysis and Mendelian randomisation have their own assumptions (sequential ignorability,
instrument validity from genetic variants, pleiotropy). Run this gate for the exposure-outcome claim,
then send those parts to `causal-genomics`.

## Early stopping in practice

1. Run the six universal items. A failure here (no estimand, outcome as the source of variation,
   covariate measured after exposure and adjusted for) ends the review: say so and stop.
2. Run the design's phase 2 items. A failure here is a design failure; list it as the required
   remediation, offer a different design if one fits, and stop.
3. Only then run phase 3. Report caveats beside the claim; none of them is a reason to say "robust".

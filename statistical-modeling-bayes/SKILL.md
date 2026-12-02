---
name: statistical-modeling-bayes
description: Choose, fit, check and report statistical models: group comparisons and GLMs, mixed models and time series in R and Python, Bayesian models in PyMC or brms with workflow guardrails, MRP and blavaan, a missing-data check, simulation studies and power planning, and a review mode for an existing analysis. Survival and trial analyses are handed to clinical-biostatistics. Use when someone wants to compare groups, test a hypothesis, pick a model or test, check assumptions, plan how many samples they need, fit a hierarchical or Bayesian model, handle missing data, design a simulation study, analyse a single-person time series, or have an analysis checked, even if they never name the method.
user-invocable: true
license: Apache-2.0 AND MIT AND BSD-3-Clause
metadata:
  version: "1.2.0"
  origin: "adapted"
  upstream: "K-Dense-AI/scientific-agent-skills@ec59a29a03d5c40f73ab40878df04860bc00e876 (skills/statistical-analysis, skills/statistical-power, skills/statsmodels, skills/pymc); ab604/claude-code-r-skills@529de4fcfe68fcc7c30cc56388bb625e8ddf37f0 (.claude/skills/r-bayes)"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT, BSD-3-Clause, Apache-2.0) and 7 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Statistical Modeling and Bayes

This skill turns a research question into the right statistical model, fits it, checks it and
reports it honestly. It holds the decisions; the guides under `references/` hold the code and the
detail. Five of them are adapted from K-Dense Scientific Agent Skills and ab604/claude-code-r-skills,
and the others from the sources named in `PROVENANCE.md`, with licences in `LICENSE-UPSTREAM`.

## Before any model

Write these down with the person, in their words, before touching data:

- **The question as a contrast.** "Is the mean of X different between A and B", "how much does
  Y change per unit of Z", "what is the probability that the effect exceeds a clinically useful
  size". The contrast decides the estimand, and the estimand decides the model.
- **The unit of analysis and the independent unit.** Repeated measures on one animal, cells
  within a donor, students within schools, or time points within a patient are not independent.
  Name the level at which replication happened; it sets the sample size and the random effects.
- **Outcome type.** Continuous, binary, count, proportion, ordinal, time to event, or
  compositional. Each has a family; a log transform is not a substitute for a count model.
- **Design.** Experiment or observational; randomised or not; paired, blocked, crossed or
  nested. If someone asks whether X causes Y in observational data, run `causal-identification-gates`
  first.
- **Planned versus exploratory.** Which comparisons were planned before seeing the data. Only
  those get confirmatory language; everything else is labelled exploratory.
- **What is missing.** Count missing values per variable and look at the pattern before choosing a
  route (next section). A model that silently drops rows answers a different question.
- **Facts nobody supplied.** Sample sizes, thresholds, units and software versions come from the
  person's data or output. Leave a placeholder and ask rather than inventing one.

## Missing-data check

Between the design questions and the route choice, run one check: how much is missing, where,
and why. `python3 -I scripts/missing_data_tools.py pattern data.csv` prints the percent missing, the
pattern table and which observed columns differ where a value is missing.

- Missing values that depend on observed variables rule out MCAR, so complete-case analysis is
  not the safe default. MAR versus MNAR cannot be tested from the data; the reason for the missingness
  comes from the person.
- Pick the primary approach on `references/missing-data.md` (complete cases only when plausibly MCAR,
  a mixed model for missing repeated outcomes, multiple imputation, weighting, or a censored model for
  values below a detection limit) and plan a delta-adjusted sensitivity analysis with a tipping point.
- Clinical-trial endpoints go to `clinical-biostatistics` (`missing-data-sensitivity`).

## Choose the route

| Situation | Route | Guide |
| --- | --- | --- |
| Compare two or more groups, test association, pick a test, check assumptions, report in APA style | Classical tests with effect sizes and confidence intervals | `references/statistical-analysis.md` |
| How many samples, replicates or participants; minimum detectable effect; power curve; justify a sample size for a grant or IRB | Closed-form power, or simulation when the design is complex | `references/statistical-power.md` |
| Regression with coefficients and inference in Python: OLS, GLM, logistic, Poisson and negative binomial, mixed models, ARIMA | statsmodels | `references/statsmodels.md` |
| Hierarchical models, small samples with informative priors, measurement-error models, full posterior uncertainty in Python | PyMC with ArviZ | `references/pymc.md` |
| The same in R, with multilevel formulas, DAG-based adjustment sets and marginal effects | brms with dagitty, tidybayes and marginaleffects | `references/r-bayes-brms.md` |
| Mixed, count, zero-inflated or smooth models in R with p-values, contrasts and residual checks | lme4, glmmTMB, mgcv, emmeans, marginaleffects, DHARMa | `references/r-frequentist-models.md` |
| Population or small-area estimates from a sample that does not match the population | Multilevel regression and poststratification | `references/mrp-and-blavaan.md` |
| Latent-variable or SEM models with small samples, boundary estimates or real prior information | blavaan | `references/mrp-and-blavaan.md` |
| Sparse regression, prior sensitivity, calibration, identifiability, a report for non-specialists | Bayesian workflow guardrails | `references/bayesian-workflow-guardrails.md` |
| Missing values in the data | Missing-data check and multiple imputation | `references/missing-data.md` |
| Does a method behave as it should (bias, coverage, power) | A simulation study in ADEMP form | `references/simulation-studies-ademp.md` |
| One person or a few, followed over time (self-tracking, wearables, ABAB, N-of-1 crossover) | Exact permutation tests and pre-registered families | `references/n-of-1-time-series.md` |
| An existing analysis that someone wants checked | Review mode | `references/reviewing-an-analysis.md` |
| What to quote from a fitted model | Quantity, grid, aggregation, uncertainty, test | `references/interpreting-a-fitted-model.md` |
| How to report tests, effect sizes, multiplicity and p-values | Reporting conventions | `references/reporting-conventions.md` |

Hand off rather than stretch:

- Clinical trials, survival endpoints, randomisation and interim analyses: the
  `clinical-biostatistics` bundle. Survival analysis is not covered here.
- Panel data, event studies, difference in differences and clustered standard errors for
  policy questions: `econometrics-toolkit`.
- Survey weights, strata and clusters: `survey-weights-complex-samples`.
- Latent variables, factor analysis and SEM: `psychometrics-sem-measurement`.
- Differential expression and other omics count models: the matching bio bundle
  (`differential-expression`, `single-cell`), whose tools model dispersion properly.
- Power and sample size for omics counts, batches and randomisation: `experimental-design`
  (`power-analysis`), where dispersion and depth set the answer. This skill's power guide covers
  the closed-form and simulation cases for ordinary outcomes.
- Whether an observational association can be read causally: `causal-identification-gates`.

## Frequentist or Bayesian

Either is defensible; the choice should follow the question, not habit.

- Use **frequentist** models when the field expects p-values and intervals, the model is
  standard, the sample is reasonable, and priors would be hard to justify to reviewers.
- Use **Bayesian** models when the question is a probability statement about the effect, the
  structure is hierarchical with few units per group (partial pooling helps), the likelihood
  is custom, or prior information is real and documented.
- In a Bayesian model, priors are part of the model: run prior predictive checks, report the
  priors, and show a sensitivity analysis with a weaker prior when the result depends on it.

## Checks that make the result trustworthy

1. **Assumptions against the data, not by ritual.** Look at residuals against fitted values,
   residual distributions and leverage for linear models; dispersion for counts; separation for
   logistic models. Prefer robust standard errors or a better family over a test of normality.
2. **Convergence and fit.** For mixed models, check for singular fits and warnings. For MCMC,
   R-hat at or below 1.01, adequate effective sample size for every reported quantity, no
   divergences, and posterior predictive checks that resemble the data.
3. **Effect sizes with intervals.** Report the estimate and its 95% interval (confidence or
   credible) in the outcome's units, then the standardised size if the field uses one. A
   p-value alone is never the result.
4. **Multiplicity.** Count the tests. Adjust within families of related comparisons (Holm,
   Benjamini-Hochberg) or pre-specify one primary comparison.
5. **Sensitivity.** Show the result under the most plausible alternative choice: outlier
   handling, covariate set, family, or prior.
6. **Power is for planning.** Never compute "observed power" after the fact; report the
   interval and, if useful, the smallest effect the study could have detected.

## Reporting

State, in order: the model and its family, the outcome and predictors, how the independent
unit was handled, the software and version, the estimate with its interval, and any deviation
from the plan. The guides carry APA-style templates (`references/statistical-analysis/references/reporting_standards.md`)
and a sample-size justification template (`references/statistical-power.md`). Plots of
estimates go through `ggplot-visualization` or `python-visualization`.

## Interpreting a fitted model

Before quoting a number from a fit, settle five things in order: the **quantity** (and its scale), the
**grid** of covariate values, the **aggregation** (a point, a contrast, an average, and marginal or
conditional for a mixed model), the **uncertainty** (the interval for the quantity itself) and the **test**
(a null stated on the same scale). `references/interpreting-a-fitted-model.md` has the detail, and
`marginaleffects` in R computes all five from one interface.

## MRP and Bayesian SEM

- **Multilevel regression and poststratification (MRP)** gives population or small-area estimates from a
  sample that does not match the population: model the outcome by cell with partial pooling (brms or
  rstanarm; lme4 for a quick version), predict every cell of a poststratification frame with its true
  population count, and take the count-weighted mean of each posterior draw. Name the frame's source and year,
  check thin cells, compare with the raw and a design-weighted estimate, and say what it cannot fix (nonresponse
  explained by variables outside the frame). `survey-weights-complex-samples` is the design-based alternative.
- **blavaan** fits lavaan-syntax SEM by MCMC for small samples, boundary estimates and real prior information.
  Priors are part of the model, convergence comes before any estimate, and the posterior predictive p-value is a
  coarse check. The measurement questions stay with `psychometrics-sem-measurement`.
- Both are in `references/mrp-and-blavaan.md`; `scripts/mrp_demo.R` runs the MRP arithmetic on invented data.

## Reviewing an existing analysis

When asked whether someone's statistics hold up, work in this order: the question and estimand; how units
entered; independence and clustering; the model and its assumptions; multiplicity and selection; effect sizes
and intervals; diagnostics and sensitivity; power and precision; claims against results. Recompute the key
numbers, and end with one verdict in these words: **invalid for the claim**, **valid but fragile or
underpowered**, or **sound for the claim as scoped**. Findings go in severity order with the location, failure
mode, effect on the conclusion and a fix. Do not edit the person's files unless asked, and keep the data on
this machine. Full procedure: `references/reviewing-an-analysis.md`.

## Simulation studies and single-subject series

- To learn how a method behaves, plan the study as ADEMP (aims, data-generating mechanisms, estimands, methods,
  performance measures), report every measure with its Monte Carlo standard error, choose the number of
  replications from the precision wanted, and seed one spawned stream per replication.
  `scripts/ademp_simulation.py` is a runnable example. See `references/simulation-studies-ademp.md`.
- For one person followed over time, pre-register the tests and the family size, use exact circular-shift
  permutation on the full calendar series, correct with a declared `m`, and check trends by prewhitening.
  See `references/n-of-1-time-series.md` and `scripts/n_of_1/`.

## In Biorouter

- Run Python with the Developer shell in a project environment; the guides pin versions and
  ship runnable helpers (`references/statistical-analysis/scripts/assumption_checks.py`,
  `references/statistical-power/scripts/power.py`, `references/pymc/scripts/model_diagnostics.py`).
- When the person has an R session open and the gptr extension is installed, fit brms or lme4 models in
  that session instead of a fresh one; R code style follows `r-scripting`.
- Statistics on person-level or patient data stay on this machine. Set-level (pathway) readings of gene lists
  run locally against a named annotation release, only after the person agrees; never paste cohort gene
  lists into an online service.
- Scripts that ran on invented data, and the tests that pin them, are in `scripts/` and `tests/`
  (`python3 -I -m unittest discover -s tests` from the skill folder). Code in a guide marked "not run here"
  needs a first run on invented data before it is trusted.
- Before results go into a manuscript, `claim-evidence-integrity` checks every number against
  its source output.

## Guides in this skill

| Guide | Covers |
| --- | --- |
| `references/statistical-analysis.md` | Test selection, assumption checks, effect sizes, Bayesian alternatives, APA reporting |
| `references/statistical-power.md` | Closed-form and simulation power, minimum detectable effects, sample-size justification |
| `references/statsmodels.md` | Linear models, GLMs, discrete choice, mixed models, time series, diagnostics |
| `references/pymc.md` | PyMC workflow, distributions, sampling and variational inference, diagnostics, LOO comparison |
| `references/r-bayes-brms.md` | brms formulas and priors, multilevel models, DAGs with dagitty, marginal effects, diagnostics |
| `references/r-frequentist-models.md` | lme4, glmmTMB, mgcv, emmeans, marginaleffects, DHARMa |
| `references/missing-data.md` | Mechanisms, multiple imputation, Rubin's rules, delta tipping-point sensitivity |
| `references/mrp-and-blavaan.md` | Poststratification stages and checks; Bayesian SEM with blavaan |
| `references/interpreting-a-fitted-model.md` | The five questions before quoting a number from a model |
| `references/bayesian-workflow-guardrails.md` | Power-scaling sensitivity, LOO-PIT, R2-D2 and horseshoe priors, identifiability, plain-language report |
| `references/simulation-studies-ademp.md` | ADEMP design, performance measures with MCSE, replication counts, seeding |
| `references/reporting-conventions.md` | Test choice, multiplicity, effect sizes, error bars, report sentences with placeholders |
| `references/reviewing-an-analysis.md` | Critique order, three-way verdict, finding format |
| `references/n-of-1-time-series.md` | Single-person and wearable series: designs, exact permutation, validation, triage |

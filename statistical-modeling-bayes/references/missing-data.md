# Missing data: check it between design and route choice

Missing values change which estimand a model answers, so look at them before choosing a
model, not after the first fit drops rows without a word. This guide is written for Biorouter.
The script `scripts/missing_data_tools.py` runs every command below on invented data.

Clinical trial endpoints (primary or key secondary analyses, regulatory use, estimands under
ICH E9(R1), reference-based imputation) go to `clinical-biostatistics`, whose
`missing-data-sensitivity` guide owns them. This page is for research analyses that are not
confirmatory trials.

## 1. Count, locate, ask why

1. **How much, and where.** Percent missing per variable, and the pattern table (which
   variables are missing together). `python3 -I scripts/missing_data_tools.py pattern data.csv`
   prints both, and R's `mice::md.pattern()` gives the same table.
2. **Why.** Ask the person how the data were collected. Dropout, a skipped question, an assay
   that reports nothing below a detection limit, a sample that failed, a record not linked:
   each has a different mechanism. The reason decides everything below, and no test can supply it.
3. **What is missing.** Missing outcomes, missing exposures and missing covariates are handled
   differently. A missing value that is a real zero, or "below the limit of detection", is not
   missing at all; code it as what it is (a censored value: brms `cens()`, `survival::survreg`, or a Tobit model), because treating it as missing at random throws away the information that it
   is small.
4. **The rows that would be dropped.** State how many rows a complete-case fit would use, out of
   how many, before fitting anything.

## 2. The three mechanisms, in plain words

| Mechanism | Whether a value is missing depends on | What you can check | Consequence |
| --- | --- | --- | --- |
| MCAR, missing completely at random | nothing related to the data | Observed variables do not differ between rows with and without the value | Complete cases lose power but are not biased |
| MAR, missing at random | observed values only (age, arm, an earlier measurement) | Observed variables do differ, which rules out MCAR; nothing rules out MNAR | Methods that use the observed data properly (multiple imputation, likelihood-based models, weighting) are valid when the model is right |
| MNAR, missing not at random | the missing value itself, or something unobserved | Nothing, from these data alone | No method is valid without an assumption you cannot test; run a sensitivity analysis |

Two points people get wrong. First, data can show that missingness depends on observed
variables, so MCAR is testable and often false. They cannot show MAR rather than MNAR, because
the values that would decide it are the missing ones. Second, if missingness depends only on
covariates that are in the model, a complete-case regression of the outcome on those
covariates is still valid; the trouble starts when it depends on the outcome itself, or on a
variable left out of the model.

## 3. Choose the primary approach

| Situation | Default approach |
| --- | --- |
| A few percent missing, plausibly MCAR, many rows | Complete cases, stated as such, with a sensitivity run |
| Missing outcome, repeated measures, model-based analysis | A mixed model fitted to all available observations (valid under MAR for the outcome), `references/r-frequentist-models.md` |
| Missing covariates or outcomes in a cross-sectional analysis | Multiple imputation, section 4 |
| Bayesian model | Impute inside the model (brms `mi()` terms) or multiply impute outside it and combine the posteriors |
| Missingness strongly predicted by observed variables and few variables missing | Inverse-probability weighting, with the weight model reported |
| Values below a detection limit | A censored-data model, not imputation as if missing at random |

Not defaults: replacing a value by its mean (shrinks variance and distorts correlations), last
observation carried forward (assumes nothing changes after dropout), and the missing-indicator
method for a covariate (biased in general). If someone insists on one, run it as a labelled
sensitivity analysis beside the primary.

## 4. Multiple imputation, done properly

1. **Congenial imputation model.** Include every variable in the analysis model, the outcome
   among them, plus interactions or non-linear terms the analysis uses, plus auxiliary variables
   that predict the missing values or their missingness. Leaving the outcome out of the model
   that imputes a covariate biases the analysis toward no effect.
2. **Proper draws.** Imputed values must come from the posterior predictive distribution,
   with draws of the model parameters too. Filling in a regression prediction plus noise from
   fixed parameters understates uncertainty. `impute_normal_linear` in the script shows the
   draws for a continuous variable.
3. **How many imputations.** A rough rule: at least as many as the percent of cases that are
   incomplete (White, Royston and Wood 2011), and at least 20; more when the fraction of missing
   information is large. The pooled output reports that fraction.
4. **Analyse each, then pool by Rubin's rules.** The pooled estimate is the mean of the estimates.
   The total variance is the mean within-imputation variance plus (1 + 1/m) times the
   between-imputation variance, with t degrees of freedom from Rubin (1987) and the small-sample
   correction of Barnard and Rubin (1999). `scripts/missing_data_tools.py pool` pools a CSV of
   `estimate,se` rows; use pooled likelihood-ratio or Wald tests for multi-parameter hypotheses
   (`mice::pool()` and `mitml` do this), never an average of p-values.
5. **R route** (not run in this build because `mice` was not installed offline; the same steps are
   run in Python by the script):

   ```r
   library(mice)
   imp <- mice(dat, m = 30, method = "pmm", seed = 20261201, printFlag = FALSE)
   fit <- with(imp, lm(y ~ arm + z))
   summary(pool(fit))
   ```

   Look at `plot(imp)` for convergence of the chains and `densityplot(imp)` for imputed values
   that look unlike the observed ones.
6. **Report**: the variables and their percent missing, the mechanism you assumed and why, the
   imputation method and software, m, the auxiliary variables, and the sensitivity analysis.

## 5. Sensitivity analysis: how wrong would MAR have to be?

Because MAR cannot be checked, say how much the conclusion moves when it is wrong.

- **Delta adjustment and tipping point.** After imputing under MAR, shift the imputed values for
  one group by an amount delta (for example, people who dropped out of the treated arm do worse than
  their observed peers by delta), re-analyse, pool, and find the delta at which the interval first
  reaches the null. `python3 -I scripts/missing_data_tools.py demo` does this on an invented trial
  and prints the tipping point. In your report say what delta values are plausible, who judged them
  (the person with subject knowledge, not the analyst alone), and what the conclusion becomes beyond
  the tipping point. The shift is applied only to imputed values, on the outcome's own scale.
- **Pattern-mixture and selection models.** When the person has a specific MNAR story, model it
  directly and report that model next to the MAR one.
- **A worst-case bound** (impute the least and most favourable values) is the outer limit and is
  usually too wide to be useful, but it is the honest answer when the stakes are high.

## 6. Hand-offs

- Confirmatory trials and regulatory work: `clinical-biostatistics`, guide `missing-data-sensitivity`.
- Survey nonresponse with a design (weights, strata, clusters): `survey-weights-complex-samples`.
- Missingness in omics matrices (values below detection, batch-specific absences): the matching
  bio skill, which knows the assay.

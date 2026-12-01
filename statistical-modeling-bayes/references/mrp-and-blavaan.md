# Multilevel regression and poststratification, and Bayesian SEM with blavaan

Two short methods sections. Both are Bayesian-first tools that other skills in this collection
point to: `survey-weights-complex-samples` for small-area estimates, and
`psychometrics-sem-measurement` for Bayesian structural equation models. Written natively for
Biorouter. The MRP arithmetic runs in `scripts/mrp_demo.R` (lme4 stands in for the Bayesian model
stage). The brms, rstanarm and blavaan code below was not run in this build: those packages and the
Stan toolchain they need were not installed and nothing may be downloaded here. Run it once on invented
data before trusting it on real data.

## MRP: estimates for a population from a sample that does not look like it

Use it when you want a population or small-area (state, clinic catchment, age by sex by region cell)
estimate from a sample that over- or under-represents some groups, and you know how many people are in
each group of the population. It is not a cure for a sample that missed a group entirely.

### The two stages

1. **Model the outcome by cell.** Fit a multilevel regression to the survey or study data with the
   poststratification variables as predictors. Group-level terms (age band, region, their interaction)
   are partially pooled, which lets thin cells borrow strength from similar cells instead of swinging
   wildly.
2. **Poststratify.** Predict the outcome for every cell of the population frame, then take the
   weighted mean of the cell predictions, weights being the cell population counts.

### What you need

- A **poststratification frame**: one row for every combination of the variables, with the population
  count. Take it from a census, registry or administrative source; name the source and its year. Every
  variable in the model must be in the frame, coded identically.
- A model whose predictors are the frame's variables (plus any that can be added to the frame from
  group-level data, such as area deprivation).

### In brms (not run here)

```r
library(brms)
fit <- brm(y ~ sex + (1 | age) + (1 | region) + (1 | age:region),
           family = bernoulli(), data = survey, seed = 20261201,
           prior = c(prior(normal(0, 1.5), class = "Intercept"),
                     prior(normal(0, 1), class = "b"),
                     prior(exponential(1), class = "sd")))
draws <- posterior_epred(fit, newdata = frame, allow_new_levels = TRUE)   # draws x cells
est <- as.vector(draws %*% frame$N / sum(frame$N))                         # one value per posterior draw
quantile(est, c(0.025, 0.5, 0.975))
```

`rstanarm::stan_glmer()` with `posterior_epred()` follows the same two steps. Poststratifying every
draw, not the averaged prediction, is what carries uncertainty through to the final estimate. Check
the same model with the grouping you chose against alternatives by LOO (`references/pymc.md` and
`references/bayesian-workflow-guardrails.md` describe the checks), and run prior predictive checks
for the group standard deviations.

### Checks and limits

- **Compare** the MRP estimate with the raw mean and with a design-weighted estimate. Large gaps
  are the point of the method, and they are also what a reader will ask you to defend.
- **Validate** against any known benchmark: a registry total, an election result, a census figure for a
  variable not used in the model.
- **Thin cells.** Report the number of respondents in the smallest cells and how much of the answer
  comes from cells with few or none. An estimate dominated by empty cells is the model, not the data.
- **What it cannot fix.** Nonresponse that depends on something outside the frame (political interest,
  health status, trust in the study) stays biased however good the model. Adding a variable to the
  model needs its population distribution.
- **Privacy.** Population frames are aggregate counts; cells with very few people can identify them in
  small areas. Apply the disclosure rule of the data source before publishing small-area estimates.
- A design-based alternative (weights, strata, clusters) is in `survey-weights-complex-samples`;
  say why you chose the model-based route.

## Bayesian SEM with blavaan

blavaan fits the lavaan model syntax by MCMC. Use it when the sample is small for the number of
parameters, when frequentist estimation gives Heywood cases or non-convergent fits, when you have
genuine prior information (for example loadings from a published scale), or when you want full
posterior uncertainty for functions of parameters such as indirect effects. It does not repair a poor
measurement model: the factor structure, identification and invariance questions are the same, and
`psychometrics-sem-measurement` owns them.

### A minimal fit (not run here)

```r
library(blavaan)
model <- '
  f1 =~ x1 + x2 + x3
  f2 =~ x4 + x5 + x6
  f2 ~ f1
'
fit <- bsem(model, data = d, n.chains = 4, burnin = 1000, sample = 1000,
            dp = dpriors(lambda = "normal(0.7, 0.3)"),   # example prior on loadings; justify any you set
            seed = 20261201)
summary(fit, standardized = TRUE, rsquare = TRUE)
blavInspect(fit, "rhat")                 # all near 1.00; look at the largest, not the average
fitMeasures(fit)                         # includes the posterior predictive p-value
blavFitIndices(fit)                      # Bayesian RMSEA, CFI and TLI analogues
```

### Rules for using it well

1. **Priors are part of the model.** Report the default priors (`dpriors()` shows them), change them only
   with a reason, and rerun with a different prior set to show the conclusion does not hinge on the choice.
   Priors on loadings and variances matter most in small samples.
2. **Convergence first.** R-hat near 1.00 for every parameter, enough effective samples for the quantities
   you report, and no warnings from the sampler, before reading any estimate. Use `n.chains >= 4`.
3. **Fit.** The posterior predictive p-value (PPP) is a coarse check that a model reproduces the data. A PPP near
   0.5 is not proof of fit, and one near zero is a clear misfit. Use the Bayesian fit indices and the same
   cutoffs-with-caution as in the frequentist guide, and inspect residual correlations.
4. **Compare models** with `blavCompare()` (leave-one-out cross-validation or WAIC), or with Bayes factors
   only when the priors were chosen with the comparison in mind.
5. **Ordinal items and missing data.** Ordered categorical items are fitted with `ordered =`; missing values
   under MAR are handled in the likelihood by default (full-information), but say so and see
   `references/missing-data.md`.
6. **Report** the estimator and sampler settings, the priors, convergence and fit evidence, standardised
   estimates with credible intervals, and software versions.

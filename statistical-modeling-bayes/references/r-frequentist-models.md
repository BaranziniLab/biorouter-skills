# Frequentist models in R: lme4, glmmTMB, mgcv, emmeans, marginaleffects, DHARMa

Written natively for Biorouter. The upstream R skill this skill adapts (ab604/claude-code-r-skills,
at commit 529de4f) holds Bayesian notes only and no frequentist mixed-model material, so nothing
here is taken from it. Code that ran is in `scripts/r_models_demo.R` (lme4, lmerTest, emmeans,
mgcv, DHARMa on invented data) and `scripts/mrp_demo.R`. Snippets below that name `glmmTMB` or
`marginaleffects` were not run in this build, because those packages were not installed and
nothing may be downloaded here; they use the packages' documented interfaces, so run them once
before relying on them.

When the person has an R session open and the gptr extension is installed, fit in that
session. Style follows `r-scripting`.

## Which package for which job

| Job | Package | Notes |
| --- | --- | --- |
| Linear mixed model, normal errors | `lme4::lmer` with `lmerTest` for p-values | The default for repeated measures and clustered data |
| Generalised mixed model: binary, Poisson, binomial counts | `lme4::glmer` | Add `nAGQ` above 1 for a single scalar random effect when accuracy matters |
| Zero inflation, negative binomial, beta, dispersion models, spatial or autoregressive random effects | `glmmTMB` | Faster and more flexible than `glmer` for these; formulas for `ziformula` and `dispformula` |
| Smooth, non-linear effects of time, age or dose; smooths varying by group | `mgcv::gam` / `bam` | `bs = "re"` makes a random effect; always `method = "REML"` |
| Correlated residuals or unequal variances in a Gaussian model | `nlme::lme` / `gls` | `corAR1`, `varIdent` and kin |
| Estimated means, contrasts, trends, multiplicity adjustment | `emmeans` | Works on all of the above |
| Predictions, comparisons and slopes on the response scale with delta-method or bootstrap intervals | `marginaleffects` | See `references/interpreting-a-fitted-model.md` |
| Residual checks that work for any of the above | `DHARMa` | Simulated, scaled residuals |

## lme4: random effects follow the design

1. **Write the structure from the design, not from the p-values.** Observations repeated within an
   animal, donor, school or site need a random intercept for that unit. If the effect of time (or
   dose, or condition) can differ by unit, add a random slope: `(1 + time | animal)`. If two grouping
   factors cross (subjects and items), include both: `(1 | subject) + (1 | item)`. A random-effects
   term with fewer than about five or six levels cannot estimate its own variance well; treat that
   factor as fixed.
2. **Start from the model the design justifies, and simplify only on evidence.** A fit that is
   `isSingular()` (a variance at zero, or a correlation at plus or minus one) says the data cannot
   support that random-effects structure. Drop the correlation (`(1 + time || animal)`, which is
   `(1 | animal) + (0 + time | animal)` only for numeric predictors), then the slope, and report
   that you did. Do not ignore the warning, and do not drop the intercept for the unit.
3. **Convergence warnings.** Rescale numeric predictors (centre and divide by an SD), try
   `control = lmerControl(optimizer = "bobyqa")`, compare optimizers with `allFit(fit)`, and trust a
   model when different optimizers agree to a few decimals.
4. **REML or ML.** Fit by REML (the default) to report estimates and compare random-effects
   structures; refit by ML to compare models with different fixed effects (likelihood-ratio tests,
   AIC).
5. **p-values and intervals.** `lme4` prints none on purpose. Load `lmerTest` for Satterthwaite
   degrees of freedom, or use `emmeans` with Kenward-Roger (`pbkrtest`), or a parametric bootstrap
   (`confint(fit, method = "boot")`, `pbkrtest::PBmodcomp`) when n is small or the model is
   non-linear. Confidence intervals from `confint(method = "profile")` suit variance components.
6. **Generalised models.** `glmer(y ~ x + (1 | g), family = binomial)` for binary and binomial data
   (use `cbind(successes, failures)` for aggregated counts), `family = poisson` for counts. A
   Poisson model with overdispersion gives intervals that are too narrow: check dispersion with
   DHARMa, then move to negative binomial (`glmer.nb` or glmmTMB's `nbinom2`) or add an
   observation-level random effect.
7. **The run.** `scripts/r_models_demo.R` fits a random-intercept and random-slope model to
   invented repeated measures, tests the difference in slopes with `emtrends`, checks residuals with
   DHARMa and fits a Poisson count model.

## glmmTMB (not run here)

```r
library(glmmTMB)
fit <- glmmTMB(count ~ treatment * time + (1 | subject),
               ziformula = ~ treatment,           # a separate model for excess zeros
               dispformula = ~ 1,                 # or a formula, for a dispersion that varies
               family = nbinom2, data = d)
# serial correlation within subject over equally spaced visits
fit_ar <- glmmTMB(y ~ treatment * visit + ar1(0 + visit | subject), data = d)  # visit must be a factor
```

Use `diagnose(fit)` for convergence problems. Compare a zero-inflated model with a plain negative
binomial through DHARMa's `testZeroInflation()`, not by assuming zero inflation exists because zeros
are common: a Poisson with a low mean has many zeros and no inflation.

## mgcv: let the data draw the curve

- Use `s(time)` for one smooth, `s(time, by = group)` for a smooth per group (include `group` as a
  fixed effect too), `s(subject, bs = "re")` for a random intercept and `s(time, subject, bs = "fs")`
  for subject-specific smooths. `te()` suits interacting variables on different scales.
- `method = "REML"`. Check the basis dimension with `k.check(g)` or `gam.check(g)`: a small
  `edf` close to `k'` and a low k-index with a small p says `k` is too small. With only four time
  points a smooth cannot be rich, so keep `k` at or below the number of distinct values.
- `concurvity(g)` warns when smooths of correlated predictors can trade off against each other.
- Report the shape in words and in a plot with a band, and the edf, not a p-value for "non-linearity".

## emmeans: means and contrasts on the scale people read

- `emmeans(fit, ~ diet | time)` for estimated means, `pairs()` or `contrast()` for differences,
  `emtrends(fit, ~ diet, var = "time")` for slopes, `summary(..., infer = TRUE)` for intervals and
  tests, and `adjust = "tukey"`, `"holm"` or `"mvt"` for a family of comparisons (state which).
- On a link scale (log, logit) use `type = "response"` to back-transform, and keep in mind that a
  back-transformed log contrast is a ratio. `regrid()` first to average on the response scale.
- Weights matter in unbalanced designs: `weights = "proportional"` or `"equal"` give different
  marginal means; say which you used.

## marginaleffects (not run here)

```r
library(marginaleffects)
avg_comparisons(fit, variables = "treatment")                   # average treated minus control, response scale
predictions(fit, newdata = datagrid(time = 0:3, treatment = c("control", "treated")))
avg_slopes(fit, variables = "time", by = "treatment")
hypotheses(avg_slopes(fit, variables = "time", by = "treatment"), hypothesis = "b2 - b1 = 0")
```

The five questions to settle first (quantity, grid, aggregation, uncertainty, test) are in
`references/interpreting-a-fitted-model.md`.

## DHARMa: residuals that mean something for any family

```r
sim <- simulateResiduals(fit, n = 1000, seed = 1)       # a seed makes the check repeatable
plot(sim)                                                # QQ plot and residual against fitted
testUniformity(sim); testDispersion(sim); testZeroInflation(sim); testOutliers(sim)
plotResiduals(sim, d$time)                               # structure against a predictor
sim_g <- recalculateResiduals(sim, group = d$animal)     # residuals aggregated to the unit
```

The residuals of a correct model are uniform on 0 to 1. A significant test in a very large dataset
can mean a trivial departure: look at the plot, and judge the size of the problem as well as its
p-value. Random effects and hierarchical residuals need `recalculateResiduals(..., group = )` for
unit-level questions.

## What to report

Software and package versions (`sessionInfo()`), the model formula as fitted, the random-effects
structure and why, the estimation method, how p-values or intervals were obtained, the number of
units at each level, any singular or non-converged fit and what was done, residual checks, and
the estimates on the scale the question uses. When many small groups make frequentist fits unstable,
a Bayesian multilevel model (`references/r-bayes-brms.md`) is the alternative to a simpler model.

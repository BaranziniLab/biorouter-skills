# Mediation and moderation models in lavaan (PROCESS numbers)

Use this guide for a model a researcher names by number ("Model 4", "Model 14") or describes
as mediation, moderation or moderated mediation of observed variables. Each model is written
out as lavaan syntax that can be read, changed and reported, with defined indirect and
conditional effects and a percentile bootstrap. For mediation or moderation of latent
variables, see the latent interaction and multi-group parts of `SKILL.md`.

Adapted from the **process-model** skill of phdemotions/research-methods (Josh Gonzales, Opus
Vita, MIT): the idea of mapping Hayes model numbers to explicit lavaan syntax, the checklist
of what to report, and the verification habit. Corrected and extended for Biorouter (see
"What differs from the source" below). The model numbering is from Hayes,
*Introduction to Mediation, Moderation, and Conditional Process Analysis* (3rd ed., 2022);
this skill is not the PROCESS macro and does not copy it. See `LICENSE-UPSTREAM`.

## The script

`scripts/process_models.R` builds the syntax, fits the model and returns the effects:

```r
source("scripts/process_models.R")
res <- fit_process(dat, model = 14, x = "X", y = "Y", m = "M", w = "W",
                   covs = "age", R = 10000, seed = 20261)
res$effects        # estimate, bootstrap SE and percentile interval for every defined effect
cat(res$syntax)    # the exact lavaan syntax that was fitted
```

Supported numbers: 1 (moderation), 4 (simple mediation), 6 (serial mediation, two mediators),
7, 8, 14, 15 (moderated mediation, one moderator) and 21 (two moderators on the two
stages). Run `Rscript scripts/process_models.R` for a demo on invented data.

## Steps

1. **Name the model in words and numbers**, and confirm X, Y, the mediator or mediators, the
   moderators and the covariates with the person. If a pre-registration or analysis plan
   exists, read the planned model from it; say when the fitted model departs from it.
2. **Centre continuous moderators** on their mean (the script does this). Do not centre X or
   the mediator unless there is a reason. Centring changes what the lower-order coefficients
   mean (the effect at the moderator's mean) and reduces collinearity with the product term;
   it does not change the test of the interaction.
3. **Make the product terms as columns first.** lavaan does not form products from `X:W` for
   observed variables; the script creates `XW`, `MW` and so on in the data it passes in.
4. **Choose the estimator.** Maximum likelihood with a bootstrap for the effects is the
   default. Use `estimator = "MLR"` for non-normal continuous variables when you read the
   regression coefficients, and a categorical estimator (WLSMV) only for an ordinal outcome or
   mediator, where products and bootstraps need a different approach and a person who knows
   it. Say what you used.
5. **Bootstrap the effects.** 5,000 draws to explore, 10,000 or more for a reported result,
   with a seed. Read the percentile interval; an indirect effect is supported when its interval
   excludes zero. Do not use the Sobel test: the sampling distribution of a product of
   coefficients is skewed.
6. **Test moderated mediation with the index**, not with separate significance of each
   conditional indirect effect. The index of moderated mediation (Hayes, 2015) is the product
   that says how fast the indirect effect changes per unit of the moderator (`a3*b` for the
   models that moderate the first stage, `a*b3` for the second stage). If its interval
   excludes zero the indirect effect depends on the moderator. In model 21 both paths are
   moderated, so there is one index per moderator and each depends on the other moderator:
   `a3*(b1 + b3*z)` for W at a chosen z, and `(a1 + a3*w)*b3` for Z at a chosen w. The script
   reports each at the probe values. `a3*b3` alone is only the interaction term of the
   indirect effect; its interval can include zero while an index does not, so do not use it
   as the test.
7. **Report conditional effects at stated values** of the moderator (mean and plus or minus
   one SD of the moderator, or percentiles), and for a continuous moderator add the
   Johnson-Neyman region where the effect is and is not distinguishable from zero
   (`johnson_neyman()` for model 1).
8. **Report every path** (a, b, the direct effect, the indirect effect, the total), not only
   the product. A significant indirect effect with a negligible a path tells a different story
   from one with a large a path. Add R-squared for each equation.
9. **Say what the claim is.** Mediation is a causal claim; with cross-sectional or
   observational data it needs the assumptions of `causal-identification-gates` (no
   unmeasured confounding of X, M and Y, correct temporal order), not just a significant
   product.

## Syntax for each model

X causes Y; M is a mediator; W and Z are moderators; `cv` stands for covariates added to each
equation. Product terms are columns of the data (`XW = X*W`, `MW = M*W`).

```r
# Model 1: moderation of X on Y by W
Y ~ b1*X + b2*W + b3*XW + cv
effect_low := b1 + b3*(-sdW)     # conditional effect of X at W = -1 SD (on the centred scale)
effect_mean := b1
effect_high := b1 + b3*(sdW)

# Model 4: simple mediation
M ~ a*X + cv
Y ~ b*M + cp*X + cv
indirect := a*b
total := cp + a*b

# Model 6: serial mediation, X -> M1 -> M2 -> Y
M1 ~ a1*X + cv
M2 ~ a2*X + d21*M1 + cv
Y ~ b1*M1 + b2*M2 + cp*X + cv
ind_X_M1_Y := a1*b1
ind_X_M2_Y := a2*b2
ind_X_M1_M2_Y := a1*d21*b2
total_indirect := a1*b1 + a2*b2 + a1*d21*b2

# Model 7: W moderates the a path
M ~ a1*X + a2*W + a3*XW + cv
Y ~ b*M + cp*X + cv
indirect_at_w := (a1 + a3*w)*b          # one line per chosen w
index_mod_med := a3*b

# Model 8: W moderates the a path and the direct effect
M ~ a1*X + a2*W + a3*XW + cv
Y ~ b*M + cp1*X + cp2*W + cp3*XW + cv
indirect_at_w := (a1 + a3*w)*b
direct_at_w := cp1 + cp3*w
index_mod_med := a3*b

# Model 14: W moderates the b path
M ~ a*X + cv
Y ~ b1*M + b2*W + b3*MW + cp*X + cv
indirect_at_w := a*(b1 + b3*w)
index_mod_med := a*b3

# Model 15: W moderates the b path and the direct effect
M ~ a*X + cv
Y ~ b1*M + b2*W + b3*MW + cp1*X + cp3*XW + cv
indirect_at_w := a*(b1 + b3*w)
direct_at_w := cp1 + cp3*w
index_mod_med := a*b3

# Model 21: W moderates the a path, Z moderates the b path
M ~ a1*X + a2*W + a3*XW + cv
Y ~ b1*M + b2*Z + b3*MZ + cp*X + cv
indirect_at_w_z := (a1 + a3*w)*(b1 + b3*z)
index_W_at_z := a3*(b1 + b3*z)       # change in the indirect effect per unit of W, at one z
index_Z_at_w := (a1 + a3*w)*b3       # change in the indirect effect per unit of Z, at one w
interaction_a3b3 := a3*b3            # the W by Z product term of the indirect effect, not an index
```

Defined effects with `:=` can contain numbers, so a conditional effect at a chosen moderator
value is just a line of syntax. That is why conditional indirect effects need no second tool.

## Johnson-Neyman region

For model 1 the effect of X is `b1 + b3*W` with variance `v11 + 2*W*v13 + W^2*v33`.
Setting the squared effect equal to the critical t squared times that variance gives a
quadratic in W; its roots are the moderator values where the conditional effect changes
between distinguishable from zero and not. `johnson_neyman(fit)` solves it from the
least squares covariance of the coefficients and the residual degrees of freedom (the
function refits the outcome equation on the fitted data, covariates included), because the
covariance stored in a bootstrapped lavaan fit is the bootstrap one. It is therefore a
different interval from the percentile bootstrap one: say which you report. Read it as a region, and as a statement about the
observed range of W; do not extrapolate outside the data. When the quadratic has no real
root, the effect is distinguishable from zero everywhere or nowhere.

## Check the numbers

Do two checks before reporting.

1. Rebuild the point estimates from ordinary regressions: the a path is the coefficient of X
   in `lm(M ~ X + covariates)`, the b path the coefficient of M in
   `lm(Y ~ M + X + covariates)`, and the indirect effect is their product. The values from
   the lavaan fit must match to rounding.
2. Where the person has an independent implementation (the bruceR package's `PROCESS()`, the
   PROCESS macro, or the mediation package), run the same model through it and compare
   estimates and intervals. Small differences are expected when the programs use different
   standard-error defaults or interval types; investigate larger ones. This skill's own
   check against `lm` was run on invented data; no second PROCESS implementation was run.

### What differs from the source

- The source prefers a bias-corrected and accelerated (BCa) interval. The interval types
  lavaan offers are normal, basic, percentile and a bias-only variant (`bca.simple`, spelled
  `bca_simple` in lavaan 0.7).
  The bias-only variant has no acceleration correction, so it is not a full BCa. Percentile
  intervals are the default here, as in recent PROCESS versions; say which type you report.
- The source says lavaan cannot compute conditional indirect effects at moderator values.
  It can, by writing the formula in a `:=` line, as above.
- The source writes `X:W` inside the lavaan model, which lavaan does not expand for observed
  variables. Here the product is a data column.
- The source's step to save APA-formatted tables is left to the reporting skills of the
  project; this skill makes no claim about a table format.

## Matching numbers from other programs

- **SPSS PROCESS macro.** Recent versions use percentile bootstrap intervals by default and
  can use heteroscedasticity-consistent standard errors for the regression coefficients, which
  a plain lavaan fit does not. Seeds differ, so bootstrap limits differ in the third decimal.
  Match the point estimates first, then the intervals.
- **AMOS.** Reports bias-corrected and percentile intervals separately and uses its own
  default for missing data; make sure the same cases are used before comparing.
- **Chi-square and degrees of freedom.** Programs differ in whether the likelihood divides by
  N or N minus 1 (`likelihood = "wishart"` in lavaan gives the second). A small chi-square
  difference between programs with the same model is usually this.
These are notes for explaining differences; read the manual of the program in front of you
for its defaults, and treat the notes as things to check, not as facts about every version.

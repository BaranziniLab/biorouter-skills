# Dynamic panels, Mundlak, shift-share designs and zero-heavy outcomes

Written for Biorouter from standard econometrics (the papers named in each
section); no upstream text is used. `scripts/scale_dependence_demo.py` runs
offline and backs the last section.

## Dynamic panels

With a lagged outcome and unit fixed effects, the within estimator is biased
(Nickell bias, of order 1/T), because the demeaned lag is correlated with the
demeaned error. It matters when T is small.

| Situation | Route |
| --- | --- |
| Small T, large N, lagged outcome as regressor | Difference GMM (Arellano and Bond) or system GMM (Blundell and Bond); Stata `xtabond2` or `xtdpdgmm`, R `plm::pgmm` or `pdynmc` |
| Large T (roughly 30 or more) | Fixed effects with the bias small, or a bias-corrected estimator |
| Persistent outcome, weak lagged-level instruments | Prefer difference-in-differences-style designs with exogenous variation to dynamic GMM |

Bracketing check: a pooled OLS coefficient on the lagged outcome is biased up and
the fixed-effects coefficient is biased down, so a credible GMM estimate sits
between them. Outside that range, suspect weak or invalid instruments.

Always report: the number of instruments (and keep it well below the number of
groups: collapse or limit the lags, because many instruments weaken the Hansen
test while leaving it looking fine), the AR(1) and AR(2) tests of the
differenced residuals (AR(2) should not reject), the Hansen J test, and a
difference-in-Hansen test for the system's extra moment conditions. Use
two-step errors with Windmeijer's correction. Treat predetermined and endogenous
regressors differently from strictly exogenous ones when choosing instruments.

## Mundlak and correlated random effects

Random effects assumes unit effects are uncorrelated with regressors. Mundlak's
fix adds the unit means of the time-varying regressors as controls:

`y_it = x_it b + xbar_i g + c_i + e_it`

The coefficient on `x_it` equals the fixed-effects (within) estimate in a linear
model, while the model still estimates effects of time-invariant regressors, and
`g` tests whether the unit effects correlate with the regressors (a Hausman-style
test that stays valid with clustered errors). Use it when you need time-invariant
coefficients, or nonlinear panel models (probit, Poisson) where incidental
parameters make unit dummies unattractive. Cluster standard errors by unit. For
unbalanced panels compute the means over the observed periods, and say that the
approach assumes the unit effect is a linear function of those means.

## Shift-share (Bartik) designs

A shift-share instrument or regressor combines unit-level exposure shares with
common shocks, so what identifies the effect is either the shares or the shocks.
Name which, because the checks and the inference differ.

| Identifying assumption | What to check | Inference and tools |
| --- | --- | --- |
| Shares are exogenous (Goldsmith-Pinkham, Sorkin and Swift 2020) | Balance of shares on pre-determined variables, which shares carry the weight (Rotemberg weights) | Report the top weight shares; standard errors clustered at the level where shares are correlated |
| Shocks are exogenous (Borusyak, Hull and Jaravel 2022) | Many independent shocks, no single shock dominating; shocks balanced on observables; equivalent shock-level regression | Shock-level regression and exposure-weighted inference; R `ShiftShareSE`, Stata `ssaggregate` |
| Either, with correlated errors across units exposed to the same shocks | Residuals correlated across regions with similar industry mix | Exposure-robust standard errors (Adao, Kolesar and Morales 2019); conventional clustered errors can badly over-reject |

Do not report conventional standard errors alone. Report the first stage with
its effective statistic if the shift-share is an instrument, and one of the two
tests above.

## `log(1 + y)` and `asinh(y)` for outcomes with zeros

Neither transformation gives a percent effect when the outcome has many zeros.
Their coefficients change with the unit the outcome is measured in: rescale `y`
by ten and the estimate moves, because the added constant matters more or less
(Chen and Roth 2024 formalize this: there is no scale-free interpretation of
these coefficients as percent changes). The demo script shows it on invented
data: the same effect, estimated after rescaling the outcome by 1, 10 and 1000,
gives log(1 + y) and asinh coefficients that move several-fold, while the Poisson
pseudo-maximum-likelihood coefficient does not move.

What to do instead:

- If the question is a proportional effect, use Poisson pseudo-maximum likelihood
  (`pyfixest.fepois`, `fixest::fepois`, Stata `ppmlhdfe`). It handles zeros,
  is scale-invariant, and interprets the coefficient as a log change in the
  expected outcome; it needs the outcome non-negative, not a count.
- If the question separates whether something happens from how much, model the
  extensive margin (a binary outcome) and the intensive margin among positives
  separately, and say that the intensive margin is conditioned on a post-treatment
  variable; bounds (Lee 2009) address that selection.
- If you do use `log(1 + y)` or `asinh`, define the unit, show results at two
  units, and do not read the coefficient as a percentage.

Also: logging a ratio, an outcome with a floor, or a share bounded in [0, 1]
changes the question; say which.

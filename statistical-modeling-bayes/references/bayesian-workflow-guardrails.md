<!-- Adapted for Biorouter from Learning-Bayesian-Statistics/baygent-skills, bayesian-workflow/ (SKILL.md and references/priors.md,
     sensitivity.md, model-criticism.md, reporting.md) at commit 18ab0de9b63b5bb03caa96146235e8f1534d45d4. Licence: MIT,
     Copyright (c) 2026 Learning Bayesian Statistics; author Alexandre Andorra; no other commit author touched this folder at the pin. Licence text is in
     LICENSE-UPSTREAM at the skill root. Changes: rewritten in Biorouter's words, with the R route added next to the Python one;
     upstream recipes were corrected or qualified after checking them numerically (see "What was corrected"); the report template for a
     non-technical reader was written for Biorouter. -->

# Bayesian workflow guardrails

The guides `references/pymc.md` and `references/r-bayes-brms.md` show how to write and sample a
model. This page holds the checks people skip and models do not warn about. Run them on every model
you will interpret, in this order, after the sampler has converged.

Status of the code: PyMC, ArviZ, nutpie, brms and priorsense were not installed in this build and
nothing may be downloaded, so the sampler snippets below were not run. The numerical claims about the
two shrinkage priors were run with `scripts/check_shrinkage_priors.py` (numpy only). Run the sampler
snippets once on invented data before relying on them.

## The order

1. Prior predictive check: do the priors imply data that could exist?
2. Fit; convergence diagnostics (R-hat, effective sample size, divergences, tree depth, E-BFMI).
3. Posterior predictive check: can the fitted model reproduce the data?
4. Calibration: LOO-PIT, and coverage of intervals.
5. Prior (power-scaling) sensitivity.
6. Identifiability: are the parts you want to interpret separately identified?
7. Compare models, if you must, by cross-validated predictive accuracy.
8. Report, with the intervals, the checks and the priors.

## Power-scaling sensitivity: how much do the priors and the likelihood drive the answer?

Power-scaling raises the prior (or the likelihood) to a power slightly below and above one and
re-weights the existing posterior draws by importance sampling, so it needs no refit. A posterior that
moves a lot when the prior is nudged is prior-dominated; one that moves when the likelihood is nudged
is data-dominated.

- R: `priorsense::powerscale_sensitivity(fit)` on a brms fit (the package comes from the same
  authors as the method, Kallioinen and others, 2024). Plot with `powerscale_plot_dens()`.
- Python: `arviz_stats.psense_summary(idata)` and `arviz_plots.plot_psense_dist(idata)`. The
  InferenceData must hold `log_likelihood` and `log_prior`.
- **A gotcha that silently ruins it.** nutpie ignores `idata_kwargs={"log_likelihood": True}` and the
  matching `log_prior` request. After sampling, compute them yourself:
  `pm.compute_log_likelihood(idata, model=model)` and `pm.compute_log_prior(idata, model=model)`, and
  assert both groups are present before you run the check or LOO. The same missing group makes
  `az.loo` fail or, worse, use the wrong thing.

How to read the per-parameter sensitivity measure (cumulative Jensen-Shannon distance, flagged above
0.05, roughly a 0.3 posterior-SD shift in the mean):

| Prior sensitivity | Likelihood sensitivity | Reading | Do |
| --- | --- | --- | --- |
| below 0.05 | below 0.05 | Robust either way | Nothing |
| above 0.05 | above 0.05 | Prior-data conflict | Ask whether the prior reflects real knowledge or was a guess; consider a prior scaled to the data |
| above 0.05 | below 0.05 | The prior dominates | Intended (a firm constraint)? If not, weaken it or collect data |
| below 0.05 | above 0.05 | Data dominate | Usually fine; say so |

Check what you interpret: effects, predictions, derived quantities. In a hierarchical model check the
hyperpriors, not each group's effect. A flag on a deliberately informative prior is expected: document it,
justify the prior, and report the sensitivity. Do not loosen a prior just to silence the flag; a vague prior
that passes every check but encodes nothing is not better science.

## LOO-PIT: is the model calibrated for new observations?

The leave-one-out probability integral transform asks, for each observation, where it falls in the
predictive distribution fitted without it. For a calibrated model the values are uniform on 0 to 1.

- R: `pp_check(fit, type = "loo_pit_overlay")` in brms, or `bayesplot::ppc_loo_pit_overlay()`.
- Python: `arviz_plots.plot_loo_pit(idata)`; `plot_ppc_pit(idata)` compares without leaving out, which is
  less strict. For binary and count data the transform is randomised internally; use the library, not
  hand-written code.

Read the shape: a U shape means the predictive distribution is too narrow (overconfident), a hump means too
wide, a slope means a bias in location. Pair it with the Pareto-k values from LOO: observations above 0.7
make that leave-one-out estimate unreliable (use moment matching or refit without them), and many of them
mean the model is misspecified or the priors too weak. Compare `p_loo` with the actual number of
parameters; far above it also says misspecification.

## Sparse regression priors: R2-D2 and the regularised horseshoe

Use them when there are many predictors and you expect few to matter. For fewer than about ten plausible
predictors a plain normal prior is enough.

**R2-D2** puts a prior on the share of variance the predictors explain, so you state a belief about the model
rather than about each coefficient. Coefficient j has variance `sigma^2 * W * phi_j`, where
`W = R2 / (1 - R2)`, `R2 ~ Beta(a, b)` and `phi ~ Dirichlet(c, ..., c)`. A small `c` is sparser.

- brms: `set_prior("R2D2(mean_R2 = 0.3, prec_R2 = 5)", class = "b")`.
- PyMC (not run), standardised predictors:

  ```python
  sigma = pm.HalfNormal("sigma", 1.0)                 # THE likelihood scale, used below and in the likelihood
  r2 = pm.Beta("r2", 2.0, 4.0)
  phi = pm.Dirichlet("phi", a=np.full(D, 0.5))
  beta = pm.Normal("beta", 0.0, sigma * pt.sqrt(r2 / (1 - r2) * phi), dims="feature")
  pm.Normal("y", mu=intercept + pm.math.dot(X, beta), sigma=sigma, observed=y)
  ```

**Regularised (Finnish) horseshoe** (Piironen and Vehtari 2017) shrinks irrelevant coefficients hard and
leaves large ones nearly alone, with a slab that keeps big coefficients from wandering. Use the regularised
form; the original has a funnel that causes divergences.

- brms: `set_prior(horseshoe(df = 1, scale_global = 1, par_ratio = p0 / (D - p0)), class = "b")`, with
  `autoscale = TRUE` (the default) so the global scale follows the residual SD. Raise `adapt_delta` to 0.95
  or higher.
- PyMC (not run):

  ```python
  # sigma is the likelihood scale, defined in the model as above
  p0 = 5                                                       # honest guess at the number of relevant predictors
  tau = pm.HalfStudentT("tau", nu=1, sigma=p0 / (D - p0) * sigma / np.sqrt(N))
  lam = pm.HalfStudentT("lam", nu=1, shape=D)                  # half-Cauchy local scales
  c2 = pm.InverseGamma("c2", alpha=2.0, beta=8.0)              # slab: df 4, scale 2 on the coefficient scale
  lam_tilde = pt.sqrt(c2 * lam**2 / (c2 + tau**2 * lam**2))
  beta = pm.Deterministic("beta", pm.Normal("beta_raw", 0, 1, shape=D) * tau * lam_tilde, dims="feature")
  # pm.sample(..., target_accept=0.95)
  ```

### What was corrected

Checked with `scripts/check_shrinkage_priors.py` (numpy, prior draws only; the figures below are for D = 50, p0 = 5, N = 200, sigma = 2):

1. **The R2-D2 variance must use the likelihood's own sigma.** A free-standing "residual variance"
   parameter that the likelihood does not share makes the implied signal share wrong; with a scale of 1 in
   the prior and a likelihood sigma of 1.7, the signal came out at 0.35 of what the R2 prior promised. The
   check also shows that with the shared sigma, the summed coefficient variance matches `W` in every band of R2.
2. **The horseshoe's global scale needs sigma.** The recipe `p0 / (D - p0) * sigma / sqrt(N)` is the
   Piironen and Vehtari anchor. With tau held fixed at that value and half-Cauchy local scales it gives a prior
   mean of about `p0` effective non-zero coefficients (4.97 against a target of 5 in the check). Dropping
   `sigma` gave 2.6 in the same setting; leave it out only when the outcome is standardised to unit variance.
3. **The `p0` rule is exact only for half-Cauchy local scales.** With half-Student-t(5) local scales (a common
   choice in templates, and the upstream's) the same global scale implied about 0.9 effective non-zero
   coefficients in the check, far below `p0`. The snippet above uses `nu = 1` for the local scales for this reason.
4. **The snippet's random tau implies more than `p0`.** The anchor above treats tau as fixed. In the PyMC
   snippet tau is itself drawn, `HalfStudentT(nu=1, sigma=tau0)` (the upstream used `nu=2`; `nu=1` is a
   deliberate change here). The check measures that prior directly: the mean number of effective coefficients
   is about 8 against `p0 = 5`, with a median near 5 and a 10th to 90th percentile range of roughly 1 to 21.
   So `p0` is the centre of a wide prior, not a tight claim. If you want the mean to land near `p0`, lower the
   scale of tau, or fix tau at `tau0`, then simulate the implied number of effective coefficients for your own `D`,
   `N` and `sigma` before fitting.

Expected relevant effects can be ranked after fitting by the posterior probability that a coefficient
exceeds a practically relevant size, not by whether its interval excludes zero.

## Identifiability: look at the pair plot

If two parameters always enter the likelihood together (a league intercept and a home-advantage term when
every row is a home game), the data pin down only their sum, and each posterior mostly echoes its prior.
Plot the pairs of components (`az.plot_pair`, or `pairs(fit)` in brms). A correlation near plus or minus
one means: merge the terms, change the data structure, or do not interpret them separately. A divergence
cluster at the neck of a funnel in the pair plot also points here, or at a centred parameterisation that
should be non-centred.

## Reproducibility habits that matter

- Seed everything from a named source, not a magic number, and pass one generator to prior predictive,
  sampling and posterior predictive calls. Save the draws to disk immediately after sampling, before any
  post-processing, so a late crash does not destroy them.
- Average predictive probabilities over draws (the posterior mean of the probability), never the median:
  the median of draws does not give a coherent predictive distribution and can break probabilities that must
  sum to one.
- Marginalise discrete latent variables rather than plugging in a soft relaxation of them, and make sure the
  pieces of a likelihood built from data subsets do not overlap (an observation in two terms counts twice).
- Standardise predictors before fitting with shared priors, and back-transform for interpretation.

## A report a non-specialist can use

Keep the technical report as the audit trail (model, priors with reasons, diagnostics, checks, the
intervals). When the reader is a clinic lead, a board or a collaborator new to Bayesian methods, add a
plain-language version with these parts, in this order, each no more than a few sentences:

1. **The question** in the reader's own words.
2. **The answer**, as a probability statement they can act on: "<probability> that the effect is above
   <meaningful size>", with the range, in the units they use.
3. **How sure we are**, using natural frequencies where they help ("about <k> in <n>"), and the main reason
   the answer could be wrong.
4. **What we assumed**, as a short list: what the model treats as given (the prior information and where it
   came from, the groups treated as similar).
5. **What we checked**, in one line each: the model reproduces the data, the answer does not move much when the
   assumptions are loosened (the power-scaling result), the sampler behaved.
6. **What would change the conclusion**, and what to do next.
7. **A glossary** of any term used (credible interval, prior, posterior).

Intervals are credible intervals: say "the probability that the effect lies in this range is
<probability>", and name the probability honestly; do not convert a 94% interval into "19 in 20".
Facts the person has not given you, such as sample sizes, units or a minimum meaningful effect, stay
as placeholders until supplied.

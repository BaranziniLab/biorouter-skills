# Python: pyfixest, and what linearmodels and statsmodels cover

Adapted for Biorouter from the skill that ships inside the pyfixest package
(py-econometrics/pyfixest, MIT, pyfixest/skills/pyfixest at commit 53349e6;
see `LICENSE-UPSTREAM`). The wording, the tables and the corrections below are
Biorouter's; the facts about the package's behaviour come from that skill.

**Not run here.** pyfixest is not installed in the build environment and no
third-party package was executed to write this guide. Every call below follows
the signatures documented at the pinned commit. Before relying on one, run it on
a small invented panel with the installed version, and prefer the skill folder
that ships inside the installed package (`pyfixest/skills/pyfixest/`), because
it matches the installed version exactly. The standard-library and NumPy demos
in `scripts/` do run offline and check the statistical claims.

## First rules

1. **Always state `vcov`.** The default is `vcov="iid"` for `feols`, `fepois`
   and `feglm`, with or without fixed effects. Tutorials, and releases of
   pyfixest and R `fixest` from before the default changed, clustered on the first
   fixed effect when a model had fixed effects (confirm in the changelog of the
   version in use), so a table copied from old output can disagree with a rerun
   today. Read what the installed version used from `fit.variance_covariance.spec`
   and write the choice into the code.
2. **Cluster at the level treatment is assigned**, pass the column as a string:
   `vcov={"CRV1": "state"}`. Two-way: `{"CRV1": "state + year"}`. There is no
   `cluster=` or `se=` argument, and a list, `"twoway"` or `"~state"` is rejected.
3. **Singletons are dropped.** Rows in fixed-effect groups with one observation
   are removed with a warning (`fixef_rm="singleton"`, the default). Report the
   estimation sample size (`fit.sample_info.n_obs`) rather than the data frame's
   length, and `fit.sample_info.dropped_by_stage` for the reasons.
4. **Missing and infinite values are dropped silently apart from a warning.**
   `log()` of zero gives minus infinity and the row goes. Say how many.
5. **Small-sample corrections are an option, so state them.** `pf.ssc()` has
   `k_adj`, `k_fixef`, `G_adj` and `G_df`; compare with Stata and R only after
   matching them (`inference.md` in the package skill lists the mapping).

## Estimation functions

| Function | Model | Notes |
| --- | --- | --- |
| `pf.feols(fml, data, vcov=..., weights=...)` | OLS, WLS, 2SLS with fixed effects | One endogenous regressor per IV model |
| `pf.fepois(fml, data, vcov=..., offset=...)` | Poisson pseudo-maximum likelihood with fixed effects | Counts, trade flows, any non-negative outcome with zeros |
| `pf.feglm(fml, data, family=...)` | `"logit"`, `"probit"`, `"gaussian"`, `"poisson"` | Offset only with the Poisson family |
| `pf.quantreg(fml, data, quantile=0.5)` | Quantile regression, experimental | No fixed effects or IV; default `vcov="nid"` |

Formula shape: `"Y ~ X1 + X2 | f1 + f2"` puts fixed effects after the bar;
`"Y ~ X1 + [X2 ~ Z1 + Z2] | f1"` makes `X2` endogenous with instruments `Z1`
and `Z2`. Powers are `I(X1**2)` (`^` is not a power). `i(f, ref=0)` gives dummies
with a reference level; `i(f, X1)` gives one `X1` slope per level of `f`;
`sw()`, `csw()`, `sw0()`, `csw0()` and `mvsw()` fit several formulas at once.

```python
import pyfixest as pf

data = pf.get_data()  # bundled example data: Y, X1, X2, Z1, f1, f2, ...
fit = pf.feols("Y ~ X1 + X2 | f1 + f2", data, vcov={"CRV1": "f1"})
fit.tidy()                 # estimates, standard errors, intervals
fit.sample_info.n_obs      # the estimation sample, after singleton and NaN drops
fit.fitstat.r2_within      # fit statistics live in fit.fitstat
```

## Inference menu

| `vcov=` | Estimator | Notes |
| --- | --- | --- |
| `"iid"` | homoskedastic | The default; rarely right for panels |
| `"hetero"` (same as `"HC1"`) | heteroskedasticity-robust | `"HC2"` and `"HC3"` only without fixed effects or IV |
| `{"CRV1": "g"}` | cluster-robust | Multiway with `"g1 + g2"` |
| `{"CRV3": "g"}` | leave-one-cluster-out jackknife | Refits per cluster; not for IV or varying slopes |
| `"NW"` and `"DK"` | Newey-West and Driscoll-Kraay | Need `vcov_kwargs={"time_id": ..., "panel_id": ..., "lag": ...}` |

Cluster columns must have no missing values in the estimation sample. To cluster
on an interaction, build the column first. After fitting, `fit.vcov(...)`
recomputes inference in place and returns the fit, but it needs the stored data
(fits made with `lean=True` fail).

Few clusters (roughly under 40) or few treated clusters: report a wild cluster
bootstrap, `fit.wildboottest(reps=999, param="X1", cluster="f1", seed=1)`, which
needs the optional `wildboottest` package and an unweighted `feols` fit without
IV. For designs where assignment is the randomness, `fit.ritest(resampvar="X1",
reps=999, rng=...)` gives randomization inference. For several outcomes,
`pf.rwolf(models, param="X1", reps=999, seed=1)` (Romano-Wolf) and
`pf.bonferroni` adjust p-values; the family of outcomes is defined before
looking, not after.

## Weak instruments

`iv.first_stage.diagnostics.f_stat` reports the first-stage statistic. Treat it
as a diagnostic, not as a pass mark: use an effective F statistic (Montiel Olea
and Pflueger) for heteroskedastic or clustered errors, and Anderson-Rubin
confidence sets when the instrument may be weak. See `review-checklist.md`.

## Difference in differences and event studies

`pf.event_study(data, yname, idname, tname, gname, estimator="twfe")` also takes
`"did2s"` and `"saturated"` (the Sun and Abraham form), and `pf.did2s` and
`pf.lpdid` are available. Use `"twfe"` only for a single adoption date or as a
comparison; staggered adoption needs a robust estimator
(`event-studies-r.md` explains why and gives the R routes; the same logic
applies here). Plot with `pf.iplot(fit)` for models built with `i()` terms.

## Tables

`pf.etable([fit1, fit2], type="md")` takes one list; passing `fit1, fit2` as two
arguments fails because the second positional argument is `type`. Types: `"gt"`,
`"md"`, `"df"`, `"tex"`, `"html"`, `"typst"`, `"docx"`. `keep=`, `drop=`,
`labels=`, `felabels=`, `model_heads=` and `notes=` shape the output; see
`exhibits.md` for what a table must say.

## Porting code

| From | To pyfixest |
| --- | --- |
| R `feols(y ~ x \| f1 + f2, cluster = ~f1)` | `pf.feols("y ~ x \| f1 + f2", data, vcov={"CRV1": "f1"})` |
| R `fixest` `sunab(cohort, period)` | `pf.event_study(..., estimator="saturated")` |
| Stata `reghdfe y x, absorb(f1 f2) vce(cluster f1)` | the same call as the first row |
| Stata `robust` | `vcov="hetero"` |
| R `factor(x)`, Stata `i.x` | `C(x)` or `i(x)` |
| statsmodels `fit.params`, `fit.bse`, `fit.nobs` | `fit.coef()`, `fit.se()`, `fit.sample_info.n_obs` |
| old `fit._se`, `fit._N` and other private attributes | `fit.coeftable.se`, `fit.sample_info.n_obs`; private attributes now raise `AttributeError` |

`pf.etable(fit1, fit2)`, `X1^2`, `| f1^f2`, `Y ~ X1 | f1 | X2 ~ Z1` and
`Y1 + Y2 ~ X1` are the commonest slips from older code. To find deprecated calls
in a script, run it with `python -W error::DeprecationWarning`.

Not in pyfixest at the pinned version: Conley standard errors, `fenegbin`, and
more than one endogenous regressor per IV model. Use another package for those
and say so.

## linearmodels: what it covers and where it stops

`linearmodels` is the usual Python route for panel and IV estimators that
pyfixest does not offer: `PanelOLS` (entity, time and other effects),
`PooledOLS`, `BetweenOLS`, `FirstDifferenceOLS`, `RandomEffects`, `FamaMacBeth`,
`AbsorbingLS` for many absorbed effects, and `IV2SLS`, `IVLIML`, `IVGMM` and
`IV3SLS` (system) with weak-instrument diagnostics. Points that cause wrong
answers:

- Panel data must be indexed by (entity, time) in a pandas `MultiIndex`.
- Choose the covariance explicitly: `fit(cov_type="clustered", cluster_entity=True)`
  (also `cluster_time=True` for two-way), or `cov_type="kernel"` for
  Driscoll-Kraay style errors. The default `unadjusted` is not what a panel needs.
- `PanelOLS` with `entity_effects=True` drops time-invariant regressors; random
  effects keep them but need the strong assumption that unit effects are
  uncorrelated with regressors (Mundlak in `panel-models-and-functional-forms.md`
  relaxes it).
- It has no staggered-adoption DiD estimators, no generalized linear panel models
  with high-dimensional fixed effects, no wild cluster bootstrap and no
  discrete-choice panel models. Use pyfixest (`fepois`, `feglm`) or an R or Stata
  route.
- Warnings about rank (`check_rank`) mean regressors are collinear; fix the model.

## statsmodels

The general-purpose models (OLS with `cov_type`, GLM, discrete choice, mixed
models, time series, diagnostics) are covered by `statistical-modeling-bayes`
(`references/statsmodels.md` in that skill), and `references/statsmodels.md` here
is a pointer to it. For econometric work, always set `cov_type` on `fit`; the
default standard errors assume homoskedasticity. A clustered fit is
`sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": state_id})`.

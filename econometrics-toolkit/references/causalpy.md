# CausalPy: the Bayesian route for quasi-experiments

Adapted for Biorouter from the user-facing skills in CausalPy (pymc-labs/CausalPy,
Apache-2.0, `causalpy/skills/` at commit 70104ad; see `LICENSE-UPSTREAM`, which
carries the licence text and states the changes). The repository's licence file
names no copyright holder and the repository has no NOTICE file, so none is
carried. Credit: PyMC Labs and Ben Vincent as the package's author.

**Not run here.** CausalPy needs PyMC and MCMC sampling, is not installed in the
build environment, and no third-party package was executed to write this guide.
Constructor signatures are those documented at the pinned commit; check them
against the installed version (`help(cp.DifferenceInDifferences)`). The
installed package or its repository also carries the maintainers' own skills
under `causalpy/skills/`; read those for the installed version.

## When to reach for it

Use CausalPy when you want a posterior over the effect rather than a point
estimate and standard error, when the sample is small enough that priors matter,
or when the design is an interrupted time series, synthetic control, regression
discontinuity or a similar design with a clear pre-period and you want credible
intervals for the counterfactual. Use the frequentist routes in this skill
(`fixest`, `did`, `rdrobust`, `pyfixest`) when you need heterogeneity-robust
staggered estimators with their published asymptotics, large panels, or speed.
A Bayesian interval is only as good as the model and priors behind it, and it
does not repair a design that is not identified.

## Choose the experiment class

Settle four things first: the estimand, how treatment was assigned, the data
layout and what serves as control. Then pick one class; if two fit, ask the one
question that separates them instead of guessing.

| Experiment | Data layout | Backends | Caution |
| --- | --- | --- | --- |
| `InterruptedTimeSeries` | one outcome series, known intervention date | Bayesian, sklearn | Counterfactual is a forecast from the pre-period |
| `PiecewiseITS` | one series, known level or slope changes | Bayesian, sklearn | Known interruptions only, not change-point discovery |
| `DifferenceInDifferences` | long treated and control pre/post data, one date | Bayesian, sklearn | Not for staggered adoption |
| `StaggeredDifferenceInDifferences` | long unit-time panel, different dates | Bayesian, sklearn | Treatment must be absorbing; imputes untreated outcomes |
| `SyntheticControl` | wide unit-by-time panel with donors | Bayesian, sklearn | Needs donor support and a good pre-period fit |
| `SyntheticDifferenceInDifferences` | wide panel with donors | Bayesian in practice | Use when time weights are part of the design |
| `PanelRegression` | long panel with unit and time ids | Bayesian, sklearn | Not a causal design by itself; no `effect_summary()` |
| `PrePostNEGD` | pretest and posttest, non-equivalent groups | Bayesian only | One pre and one post outcome |
| `RegressionDiscontinuity` | running variable, sharp cutoff | Bayesian, sklearn | Sharp only; fuzzy RD is not implemented |
| `RegressionKink` | running variable, slope change | Bayesian only | Slope change, not level jump |
| `InstrumentalVariable` | outcome, treatment and instrument data | Bayesian only | No unified `summary()` or `plot()`; inspect both stages |
| `InversePropensityWeighting` | observational binary treatment | Bayesian only | Needs overlap; use `plot_ate()` and `plot_balance_ecdf()` |

Gates: if sklearn or ordinary least squares is required, do not route to the
Bayesian-only classes. If a decision-ready `effect_summary()` is required, warn
before routing to `PanelRegression`, `InstrumentalVariable` or
`InversePropensityWeighting`. If none of the classes matches the assignment
mechanism (fuzzy RD, continuous treatment with no design, interference between
units), say CausalPy does not cover it and use another method rather than forcing
the closest class.

## Workflow

1. Load a pandas data frame in the layout the class needs and validate it.
2. Choose a backend. PyMC models give posteriors and priors; sklearn regressors
   give least squares where the class supports it.
3. Set the model before construction. Pass `sample_kwargs` (draws, chains,
   `random_seed`, `target_accept`), and scale-aware `priors` when outcomes or
   predictors are not standardized: diffuse default priors on very different
   scales mislead. Synthetic-control weight models regularize donor weights;
   propensity models need standardized confounders or priors that imply plausible
   log-odds shifts.
4. Construction is lazy. Nothing is sampled until `.fit()`, which returns the
   fitted experiment.
5. Run a prior predictive check before paying for sampling:
   `exp.sample_prior_predictive()` then `exp.plot(group="prior")`.
6. After fitting, read posterior diagnostics (R-hat, effective sample size,
   divergences), the pre-period counterfactual fit, coefficient magnitudes, and
   whether `effect_summary()` is stable under reasonable alternative priors.
7. Run sensitivity checks (below) and report them.

```python
import causalpy as cp

df = cp.load_data("did")   # example data shipped with the package
result = cp.DifferenceInDifferences(
    df,
    formula="y ~ 1 + group * post_treatment",
    time_variable_name="t",
    group_variable_name="group",
    model=cp.pymc_models.LinearRegression(sample_kwargs={"target_accept": 0.95}),
).fit()
result.summary()
summary = result.effect_summary(direction="increase")
result.plot()
```

```python
result = cp.SyntheticControl(
    df_sc,                       # wide: one column per unit, rows are time
    treatment_time,              # same type as the index
    control_units=["a", "b", "c"],
    treated_units=["actual"],
    model=cp.pymc_models.WeightedSumFitter(sample_kwargs={"target_accept": 0.95}),
).fit()
```

Reading the output: the interaction coefficient or `effect_summary()` is causal
only if the control group or the pre-period forecast is a credible counterfactual,
so inspect pre-trends and donor weights before the effect. Some outputs are not
implemented for some classes (for example no `effect_summary()` for panel,
instrumental-variable or inverse-propensity fits); read the capability table
rather than calling methods and hoping.

## Sensitivity checks

CausalPy ships checks that run through a pipeline:

```python
import pandas as pd

result = cp.Pipeline(
    data=df,
    steps=[
        cp.EstimateEffect(method=cp.InterruptedTimeSeries,
                          treatment_time=pd.Timestamp("2020-03-01"),
                          formula="y ~ 1 + t",
                          model=cp.pymc_models.LinearRegression(
                              sample_kwargs={"draws": 1000, "random_seed": 42})),
        cp.SensitivityAnalysis(checks=[cp.checks.PlaceboInTime(n_folds=4)]),
    ],
).run()
```

- `PlaceboInTime` moves the treatment date earlier to learn what the method
  returns when nothing happened, builds a null distribution, and reports how far
  the real effect sits from it.
- `PlaceboInSpace` and `LeaveOneOut` (donors) and `ConvexHullCheck` (support)
  suit synthetic control.
- `PreTreatmentPlaceboCheck` inspects pre-treatment event-study effects for the
  staggered design.

Choosing among sensitivity families, sensitivity curves and breakdown values for
the whole estimate (E-values, honest bounds, specification curves) is the job of
`robustness-and-sensitivity-analysis`; use this section only for the checks that
belong to the CausalPy workflow.

## Reporting

State the class and why it fits, the priors (or that defaults were kept and why
they are scale-appropriate), the sampler settings and seed, the diagnostics, the
posterior summary of the effect with its interval and the probability statement
you are making, the checks run and what they showed, and the assumptions the
design needs. Do not describe a credible interval as a confidence interval.

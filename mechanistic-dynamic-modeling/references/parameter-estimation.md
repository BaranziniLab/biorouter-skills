# Parameter estimation

Fitting a dynamic model is an optimisation over a surface with ridges, flat regions and local minima. The fit is only as believable as the evidence that the optimiser found the best point, that the model follows the data, and that the answer holds up on data it did not see.

## Write the problem down first

A PEtab-style definition (Schmiester and colleagues, PEtab, the community format for estimation problems) keeps four tables, and you can keep them as plain text or CSV even when you do not use the tools:

| Table | Holds |
| --- | --- |
| Observables | how each measured quantity is computed from the states (a sum, a scale factor, a delay), and its noise model |
| Measurements | each observation: observable, time, value, the experimental condition it belongs to |
| Conditions | the settings that differ between experiments (an initial amount, a dose, an intervention) |
| Parameters | each parameter's scale (log is usual for rates), lower and upper bound, nominal value, and whether it is estimated or fixed |

Decide the noise model before fitting. Constant-variance Gaussian errors fit continuous measurements on a stable scale; proportional errors suit assay data whose spread grows with the signal (fit on a log scale or use a multiplicative model); counts want Poisson or negative binomial, not least squares. The wrong noise model gives wrong intervals even when the point estimate looks fine. `profile_likelihood.py` assumes constant-variance Gaussian errors and says so in its output; change its residual function for other noise models.

## Search

1. **Work on a log scale** for positive parameters, with bounds from outside knowledge. Bounds are assumptions; an estimate on a bound is a finding, not a result.
2. **Use many starts.** Draw starting points across the bounds (log-uniform), fit each, and report how many reached the best objective value. A single start can sit in a local minimum. The script fits from a seeded set of starts and prints "starts reaching best"; if only a few do, raise the number or narrow the bounds from a coarse scan. A rule of thumb is 20 to 100 starts for a model with a handful of parameters; more for a larger one.
3. **Use a local optimiser that fits the problem.** Least squares with a trust-region method for sums of squares; gradient-based with sensitivities (forward or adjoint) for larger ODE models; a global method or a population method only when the surface defeats multi-start. Never trust a fit that stopped on the iteration limit.
4. **Report the objective at the optimum and across starts**, not only the best. A waterfall plot of sorted objective values shows plateaus (many starts reaching the same value, good) and scatter (rugged or flat).
5. **Check residuals.** Long runs of one sign mean the model does not follow the data. Plot residuals against time, against the state, and against the fitted value.

## Separate fitting from validating

Do not fit a model to all of a time series and then judge it on the same period. Fit on an early window and score the later one (`fit_until` in `profile_likelihood.py`), or hold out whole experiments or subjects. For time series use rolling-origin evaluation: fit up to a time, predict ahead, move the origin, repeat. A model that fits the window and fails the held-out part has been tuned, not tested. Say which data the choices of model structure used.

When the choice among models is part of the work, compare held-out predictive performance or an information criterion with the right assumptions. Do not choose by the training objective, which always rewards a larger model, and do not choose a number of states or compartments by the best training likelihood.

## Uncertainty

- **Profile likelihood intervals** (see `identifiability.md`) behave better than Wald intervals for nonlinear models and show non-identifiability that Wald intervals hide.
- **Bayesian posteriors** (MCMC, or simulation-based inference when the likelihood is out of reach) need priors that are stated and checked, convergence diagnostics, and prior predictive checks.
- **Bootstrap** the data (a parametric bootstrap through the fitted model, or a residual bootstrap) when the noise model is in doubt; report how many bootstrap fits failed.
- Report intervals for the quantities you will use (a peak, R0, a half-life), propagated through the model, not only for parameters.

## Things that quietly break estimation

- Fitting a rate and a duration that are the same quantity inverted, or two scale factors that multiply.
- Stiffness: an explicit solver fails on a trial parameter set, returns garbage, and the optimiser reads it as a good or terrible fit. Use a stiff-capable solver inside the loop and treat solver failure as a distinct outcome, not as a large number.
- Loose solver tolerances inside the loop. Numerical noise makes the objective rugged and the finite-difference gradient wrong. Tighten tolerances until the objective is smooth to the precision the optimiser needs.
- Interpolating missing data before fitting, or standardising count data under a Poisson model. Use the model's own handling of missing values (a mask), and the right likelihood.
- Reusing one seed for every restart. Derive distinct seeds from one master seed and record it.
- Changing bounds or priors after seeing the fit. If it is done, log it, say why, and rerun everything from the changed starting point.

## What `profile_likelihood.py` covers

One model at a time from a small list (decay, a scaled decay, a two-exponential sum, an SIR infected-count curve), with the CSV format `t,y`. It is a worked, tested example of the multi-start, held-out and profile steps, and a template for the person's own model: copy the model function and its parameter list into a new entry and keep the rest. For larger models use a dedicated estimation package and keep the same reporting.

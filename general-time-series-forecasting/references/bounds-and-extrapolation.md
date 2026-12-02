# Bounds, transformations and extrapolation

## Declare the bounds before modelling

Write down what the target can and cannot be, and why:

- **Physical bounds.** Counts and concentrations are at least zero; a proportion is between 0 and 1; a tank, a bed count or a sensor has a capacity; a body temperature has a survivable range.
- **Logical bounds.** A cumulative total cannot fall; a part cannot exceed its whole; hierarchical totals must equal the sum of their parts.
- **Operational bounds.** A scheduler cannot run more jobs than there are nodes.

Say whether each bound is hard (no observation will ever violate it) or soft (a planning limit). Check the history against the bounds first: an observation that violates a hard bound is a unit error, a sensor fault or a wrong bound, and is a finding in itself. `backtest.py --lower --upper` flags such observations and clips interval limits to the bounds.

## Let the model respect them

Clipping after the fact is the weakest option, since it leaves the model believing an impossible thing. In order of preference:

1. **Transform to an unconstrained scale.** Log (or log1p) for positive values, logit for proportions, then forecast and transform back. Back-transformed means are biased low if you take the exponent of a mean on the log scale; back-transform the quantiles instead, which transform exactly.
2. **Use an appropriate distribution.** Poisson or negative binomial for counts, beta for proportions, gamma or lognormal for positive continuous values.
3. **Constrain the model.** Positive-only flags exist in several packages; turn one on only for a target that truly cannot be negative. A temperature anomaly or a return or a residual can be negative even if the observed window never was.
4. **Clip the output** to the bound, and report that you did, because clipping the lower limit of an interval raises coverage and clipping a point forecast adds bias.

## Extrapolation warnings

Any forecast is an extrapolation in time. It becomes dangerous when the forecast leaves the region the model has seen. Flag these cases in the report:

- **Level.** Forecast values far outside the range of the history. `backtest.extrapolation_flags(train, forecast)` lists the steps outside the history's range widened by half its width. The 0.5 is a heuristic, exposed as `range_factor`; change it and say so. Trends fitted by linear or polynomial terms leave the observed range fastest.
- **Horizon.** A horizon that is a large fraction of the history length. `backtest.py` warns when the horizon is more than half the number of observations. Seasonal shape cannot be estimated from fewer than two full cycles, and a yearly pattern from three years is thin.
- **Covariates.** A covariate whose future values are outside the training range, or a categorical level the model never saw, makes the model extrapolate in feature space as well as in time.
- **Regime.** A known change (a new instrument, a policy, a pandemic) means the history may not describe the future at all. Backtests that straddle the change measure how the method copes with surprise, not how it forecasts within a regime; report both if you can.
- **Trend damping.** For long horizons prefer damped trends over linear ones, and say so.

## Words to use

State what the forecast does not say: it assumes the process continues as it has, within the stated bounds, and does not account for interventions that have not happened. A forecast that extrapolates beyond the observed range or beyond the longest horizon actually backtested should carry that sentence.

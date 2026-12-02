# Hierarchies and intermittent demand

## Hierarchical and grouped series

Series often add up: bed counts by ward sum to a hospital, product sales sum to a category, regional totals sum to a national figure. Forecasts made separately for each node will not add up. Reconciliation adjusts them so that they do, and often makes every level more accurate.

### Set-up

Describe the hierarchy with a summing matrix S (rows: every node, columns: bottom-level series, entry 1 when a bottom series belongs to a node). `scripts/reconcile.py` builds it from a child-to-parent map (`summing_matrix`) and checks any forecast set for incoherence (`incoherence`).

Make base forecasts for every node with the same cutoffs and method family you would otherwise use. Keep the in-sample one-step residuals of the same models (n observations by n_all nodes); MinT needs them.

### Methods

Every method has the form reconciled = S P base, with P chosen differently:

| Method | Weights | Needs | Notes |
|---|---|---|---|
| bottom-up | P picks the bottom forecasts | bottom forecasts | simple; noisy when bottom series are noisy |
| `ols` | identity | nothing | ignores differences in forecast error between levels |
| `wls_struct` | number of bottom series under each node | nothing | cheap stand-in when residuals are unavailable |
| `mint_shrink` | shrunk residual covariance | residuals | the usual default for MinT (Wickramasuriya, Athanasopoulos and Hyndman, 2019, JASA) |
| `mint_sample` | sample residual covariance | residuals with many more rows than nodes | breaks down for large hierarchies |

The MinT result: among projections that keep unbiased forecasts coherent, the choice P = (S' W^-1 S)^-1 S' W^-1, with W the covariance of the base forecast errors, minimises the total variance of the reconciled errors. Unbiasedness holds when P S = I, which the test file checks. Because W is estimated, the gain is empirical: evaluate it on the backtest origins against the unreconciled base forecasts and bottom-up, level by level.

Cautions:

- Reconciliation can produce negative values for a nonnegative target. Clip afterwards (which breaks coherence slightly) or use a nonnegative reconciliation, and say which.
- It reconciles point forecasts. Probabilistic reconciliation (sampling-based, or reconciled quantile forecasts with a copula) is a separate method; do not apply the point formula to quantile columns one at a time and call the result calibrated.
- Temporal aggregation (daily to weekly to monthly) is also a hierarchy and the same maths applies.
- A constant residual column (a node that never changed in training) leaves a zero variance; the script refuses rather than invert a singular matrix. Use `wls_struct` or drop the node from the covariance step.

## Intermittent demand

Series that are mostly zero with occasional positive values (spare parts, rare events, a reagent used a few times a month) break ordinary methods: ETS and ARIMA forecast a smooth positive level that is never the realised value, and MAE rewards forecasting zero.

### Classify first

`intermittent.demand_class` computes the average demand interval (ADI) and the squared coefficient of variation of the non-zero sizes (CV2), and applies the Syntetos and Boylan cut-offs, ADI 1.32 and CV2 0.49:

| | CV2 below 0.49 | CV2 at or above 0.49 |
|---|---|---|
| ADI below 1.32 | smooth | erratic |
| ADI at or above 1.32 | intermittent | lumpy |

Smooth series can use ordinary methods. The cut-offs are conventions from one study of when Croston-type methods beat simple smoothing, not laws of nature; treat a series near a cut-off as ambiguous.

### Methods in `scripts/intermittent.py`

- **Croston** (1972): smooth the non-zero sizes and the gaps between non-zero demands separately, forecast size divided by gap. Biased upward.
- **SBA** (Syntetos-Boylan approximation): Croston times (1 - alpha / 2), which removes most of that bias.
- **TSB** (Teunter, Syntetos and Babai, 2011): smooth the probability of demand every period, and the size on demand periods. Unlike Croston, its forecast decays when demand stops, so it suits obsolescence.

Each returns one flat rate per period. Smoothing constants of 0.05 to 0.2 are typical, but choose them on a time-ordered validation split, not on the full series. For a replenishment decision the object that matters is the demand distribution over the lead time, not the rate, so produce quantiles (a count model, simulation from the fitted rates, or empirical lead-time sums) and score them with pinball loss.

### Scoring

Use RMSSE, scaled pinball loss, or a service-level cost. Do not use MAE, MASE or MAPE to pick between intermittent methods; MAE prefers the all-zero forecast, and MAPE is undefined. When actuals are zero, sMAPE counts a zero forecast against a zero actual as no error, and any positive forecast against a zero actual as the maximum, 200 percent.

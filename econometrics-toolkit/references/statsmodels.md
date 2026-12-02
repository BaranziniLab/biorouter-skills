# statsmodels

The statsmodels guide (linear models, GLMs, discrete choice, mixed models, time
series, diagnostics, model selection) lives in the `statistical-modeling-bayes`
skill, at `references/statsmodels.md` there. It is not duplicated here: two
copies drift apart, and the catalog keeps one.

For econometric work the points to carry over are:

- Set `cov_type` on every `fit`. The default assumes homoskedastic errors. A
  clustered fit is `sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": ids})`
  and a heteroskedasticity-robust one `fit(cov_type="HC1")`; for a single time
  series use `cov_type="HAC"` with a stated lag.
- For panels with fixed effects, instruments or staggered adoption, use the
  estimators in `python-pyfixest.md` (pyfixest and linearmodels), not a dummy
  variable regression in statsmodels.
- Time series (ARIMA, VAR, cointegration) from statsmodels belong with
  `general-time-series-forecasting` when the goal is forecasting; this skill
  covers them as estimation of a relationship.

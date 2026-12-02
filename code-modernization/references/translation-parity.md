<!-- Written for Biorouter. Its difference classes follow the cross-language replication protocol of James-Traina/compound-science (commit 1ddb81fffbd9, MIT), and its starting tolerances follow the replication tolerances of hsantanna88/clo-author (commit 142c9f7d5e71, MIT). See LICENSE-UPSTREAM. -->

# Translation parity

Part of `code-modernization`. Use it when one analysis exists in two languages or two packages (Stata and R, R and Python, an old script and its port) and the numbers must agree. Statistical code differs in what each tool assumes when you do not say: how missing values compare, which variance estimator is "robust", which level is the base of a factor. This guide lists the traps between Stata, R and Python and says what to deliver: a **parity table** of sample sizes, coefficients, standard errors and fit statistics, each within a tolerance stated beforehand.

Agreement between two implementations rules out defects in the code. It does not show that the model is right, that a shared cleaned data file is correct, or that both read the protocol the same wrong way (`research-code-hardening`, `references/cross-implementation.md`).

## The deliverable

1. **Name the estimand and the specification** in words: outcome, exposure, covariates, sample restriction, weights, fixed effects, clustering, estimator.
2. **Run both implementations on the same cleaned data file**, and print the same quantities from each.
3. **Fill the parity table**, one row per quantity:

| Quantity | Side A | Side B | Difference | Tolerance | Class |
|---|---|---|---|---|---|
| N used in the model | | | | exact | |
| Coefficient of each term | | | | relative 1e-6 | |
| Standard error of each term | | | | relative 1e-4 | |
| p-value of each term | | | | agree on 0.01, 0.05 and 0.10; flag a straddle | |
| Fit: R squared, adjusted R squared, log-likelihood, AIC and BIC, residual degrees of freedom, F | | | | relative 1e-6 | |

   The tolerances above are starting points. State your own, with the reason, before you look at the differences, and never loosen one to make a row pass. For an iterative estimator, they cannot be tighter than its own convergence tolerance; for a simulation, than its Monte Carlo error.
4. **Classify each row**: `EXACT`, `NUMERICAL` (within tolerance), `EQUIVALENT` (a named convention explains it and the numbers agree once it is aligned), or `DISCREPANT` (unexplained: stop and find it).
5. **Report** the table, the options each side used (the variance estimator, the missing-data rule, the reference levels), and every `EQUIVALENT` row with its convention.

`scripts/parity_table.py` builds the table and the classes from two CSV files of `quantity,value` rows, enforces exact counts, marks a p-value pair that lies either side of a conventional threshold `DISCREPANT`, refuses a relative tolerance above 1 percent (the `--equivalent-rtol` excuse bound included) or an absolute one above 1e-6, treats a count or coefficient missing on both sides as a discrepancy, and exits 2 when the files share no quantity or hold no `n:` row. Run `python3 scripts/parity_table.py --help` for the options.

## Traps

### Missing values

- **Stata** stores a missing number as a very large value that sorts after every number. So `x > 5` is **true** for a missing `x`, `x < 5` is false, `count if x > 5` counts the missing rows, and `drop if x < 5` **keeps** them. Extended missing codes `.a` to `.z` exist, and many readers collapse them all into one `NA`.
- **R** propagates `NA`: `NA > 5` is `NA`. `dplyr::filter(x > 5)` drops those rows, base `df[df$x > 5, ]` returns a row of `NA`s for each, and `sum` and `mean` return `NA` unless `na.rm = TRUE`.
- **pandas and NumPy** compare a NaN as false, so `df[df.x > 5]` and `df[df.x < 5]` both drop it, which differs from Stata's `drop if x < 5`. `sum` and `mean` skip NaN by default (`skipna=True`), while plain NumPy `sum` returns NaN.
- To translate a filter, write down what happens to a missing value in the original and add that case explicitly in the port. Compare the count of rows kept.
- **Row sums.** Stata `egen rowtotal()` skips missing values (and returns 0 for an all-missing row unless the `missing` option is given), while `gen s = a + b` is missing if either is. R `rowSums(na.rm = TRUE)` and pandas `sum(axis=1)` also give 0 for a row of all missing values. Check which one the original used.
- **Logs.** `log(0)` is missing in Stata and `-Inf` in R and NumPy.

### Variance estimators

- **"Robust" is HC1 in Stata.** `vce(robust)` is the heteroskedasticity-robust estimator with an N over N minus K scaling. R's `sandwich::vcovHC` defaults to HC3 and `statsmodels` to whatever `cov_type` you name, so say `HC1` in both. Expect HC3 to be larger than HC1, and by more in small samples, so a mismatch in standard errors with identical coefficients is usually this.
- **Clustered errors.** The small-sample adjustment and the reference distribution differ: Stata scales by the number of clusters and by observations and parameters, and tests with a t distribution on clusters minus one degrees of freedom; other packages adjust differently or use the normal distribution. Name the option in each (`vce(cluster id)`; `vcovCL` with its `type` and `cadjust`; `cov_type="cluster"` with its correction), and compare p-values with the same distribution.
- **Fixed effects.** The degrees of freedom charged for absorbed effects differ between `areg`, `xtreg, fe`, `reghdfe` and the R and Python fixed-effects packages (and whether effects nested inside clusters are counted), which moves standard errors and fit statistics but not coefficients. Some packages choose a clustered default when fixed effects are present; read the documentation of the installed version for its default `vcov`.
- **Default standard errors by package and version** change across releases. Record the package version beside the table, and pass the option explicitly rather than relying on a default.

### Factors, labels and codes

- **Base level.** R uses the first level of a factor, alphabetical unless set; Stata's `i.x` uses the lowest numeric value; `patsy` and `statsmodels` use the first sorted level. A different base changes every coefficient of that factor and the intercept, while the fitted values stay the same. Set the base explicitly (`relevel`, `ib#.`, `Treatment(reference=...)`).
- **Order of string codes.** Stata's `encode` numbers a string variable in alphabetical order, which may not be the order the labels imply.
- **Value labels.** A Stata numeric variable carries text labels separately. `haven::as_factor` and `pandas.read_stata(convert_categoricals=True)` apply them and change the type; code values with no label deserve a count. Export both the code and the label.
- **Types.** Stata's `gen x = 0.1` stores a 32-bit float by default, so `x == 0.1` is false, and sums accumulate at that precision unless `double` is stated.

### Estimators and defaults

- **Collinear columns.** Stata `regress` drops a redundant term and notes it. R `lm` returns `NA` for its coefficient. `statsmodels` OLS solves with a pseudo-inverse and silently returns a minimum-norm solution. Check the rank on every side.
- **Perfect prediction.** Stata `logit` drops a variable that predicts perfectly and the observations it determines, and says so. R `glm` warns that fitted probabilities are 0 or 1 and returns very large coefficients. Compare N.
- **t-test.** Stata `ttest` assumes equal variances unless told otherwise, R `t.test` uses Welch's test by default, and `scipy.stats.ttest_ind` assumes equal variances by default.
- **Standard deviation.** Stata, R and pandas divide by N minus 1; NumPy divides by N by default (`ddof=1` to match).
- **Quantiles** use different interpolation rules by default; pass the rule that matches.
- **Weights.** Stata's `fweight`, `aweight`, `pweight` and `iweight` mean different things (a `pweight` also implies a robust variance), and R's `weights=` in `lm` means analytic weights. Survey weights go through the `survey` package in R. Match the meaning, not the keyword.
- **Rounding.** R and Python round a representable tie such as 2.5 to the even neighbour, and other tools break ties away from zero. Test a value ending in .5 on each side before rounding anything in the output.
- **Time series and panels.** Stata's `L.x` is the lag in the time index, and R's and pandas' lag is by row position unless the data are sorted and complete. Sort and check gaps.
- **Sorting.** Stata's `sort` is not stable unless `, stable` is given, so ties come out in an arbitrary order; sort on a full key or ask for stability before any step that depends on row order (a `by` group's first row, a lag, a merge).
- **Merges.** Stata `merge 1:1` stops on duplicate keys and records `_merge`; `dplyr` joins warn on many-to-many; a pandas `merge` silently forms every combination unless `validate=` is passed. Check the row count after every join.
- **Dates.** Stata counts days from 1 January 1960, R from 1970, and spreadsheets from 1900 (with a known error for 1900 itself).
- **Random numbers** from different languages do not match even with the same seed. Compare distributions, or generate the random numbers once and read them in both programs. For a bootstrap or permutation test, compare to within the Monte Carlo error of the number of replications.

## Procedure that avoids most of this

1. Fix the sample first. Compare N, the number of distinct units and the number dropped for each reason, before any model.
2. Compare descriptive statistics (means, standard deviations, minimum, maximum, count of missing) of every model variable.
3. Fit the simplest model both ways (no covariates, no weights, default variance), then add features one at a time, comparing the table after each.
4. When a row first differs, the feature you just added is the cause.
5. Keep the parity script and its result with the analysis, so it runs again when either side changes.

## Related documentation

`research-code-hardening` (`references/cross-implementation.md` for the tolerances and the protocol, `references/determinism.md` for random numbers) and `scientific-legacy.md` in this folder.

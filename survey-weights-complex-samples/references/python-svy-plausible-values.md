# Python survey tools, plausible values and what is not design-based

> **What this is.** Which Python package to reach for, how to combine plausible-value results, and
> which familiar regression tools do not give design-based answers.
> **Status:** Current.
> **Audience:** The agent and the researcher it works with.

## Python packages

| Package | Role here | Notes |
| --- | --- | --- |
| R `survey` / `srvyr` | The reference implementation | Prefer it when R is available, and use it to check any Python result |
| `svy` | Current Python option | MIT licence, published by Samplics LLC, version 0.37.0 when this was written (checked on PyPI, 2026-12-01); Python 3.11 or later; built on Polars; says it was validated against R `survey` |
| `samplics` | Legacy | Older package from the same project family; keep it for existing code, do not start new work on it without a reason |
| `statsmodels` WLS, `pyfixest` clustered errors | Not design-based inference | See the last section |

### Pin `svy`, and expect the API to move

The package is young and its interface changes between releases. Install it into a project environment at an exact version
and record that version in the methods and the project:

```text
uv add "svy==0.37.0"
```

Then read the documentation for that exact version (its homepage is svylab.com/docs/svy) before writing code: do not rely on
examples remembered from another release, including older `samplics` examples. A pinned install, a data frame in Polars and the
design declared once is the pattern; the call names are the part to check. Before trusting a Python result for a paper, reproduce one
estimate and its standard error from the same design in R `survey` (or Stata `svy`) and report any difference. If the two disagree,
report which tool was used and why.

## Plausible values

Large-scale assessments (PISA, TIMSS, NAEP, PIRLS and similar) release several plausible values per student instead of one score.
They are draws from a model of each student's ability, not measurements, so they carry measurement uncertainty that a single
score hides.

Rules:

1. **Run the whole analysis once for each plausible value**, with the survey design (final weight and replicate weights, or
   strata and PSUs) every time. Do not average the plausible values into one score first, and do not use only the first one.
2. **Keep each run's design-based sampling variance**, not just its point estimate.
3. **Pool with Rubin's rules.** With M runs, estimates q_1 to q_M and sampling variances u_1 to u_M:
   pooled estimate = mean of the q; within = mean of the u; between = sample variance of the q (denominator M - 1);
   total variance = within + (1 + 1/M) x between. The standard error is its square root. The fraction of missing information
   is (1 + 1/M) x between divided by the total variance.
4. **Use the number of plausible values the study provides** (often five or ten) and report M.
5. **Check the survey's own technical documentation**: it states the replicate method, the weight to use, and any
   study-specific rules such as the set of variables the plausible values were conditioned on.
6. **Do not put a plausible value on the right-hand side as if it were observed** without saying that it is a draw, and
   do not compare students one by one.

A script that does the pooling arithmetic and checks it is `scripts/survey_checks.py`:

```text
python3 -I scripts/survey_checks.py pool        # prints a worked pooling of invented results
python3 -I scripts/test_survey_checks.py        # hand-checked tests
```

```python
from survey_checks import pool_rubin             # run from the scripts folder
r = pool_rubin(estimates=[0.52, 0.49, 0.55, 0.50, 0.53],
               variances=[0.0016, 0.0015, 0.0017, 0.0016, 0.0016])   # invented numbers
print(r["estimate"], r["se"], r["fmi"])
```

The same pooling applies to multiple imputation of item nonresponse (see the rules in `SKILL.md`); the data differ, the combination
does not. For a model with several parameters, pool each parameter this way, and use the multivariate rules for joint tests.

## Not design-based

These are good tools for other jobs. They are not a substitute for declaring the design.

- **`statsmodels` weighted least squares.** `WLS` treats weights as inverse error variances, not as sampling weights. The
  standard errors answer a different question and ignore strata and clusters. Using the sampling weight as the WLS weight gives
  roughly right point estimates and wrong standard errors.
- **Independent-rows standard errors of any kind**, including heteroskedasticity-robust ones, assume every row is an independent
  draw. In a clustered survey that makes intervals too narrow. `scripts/survey_checks.py demo` simulates two strata of 20 PSUs
  with a shared PSU effect: the independent-rows standard error of a weighted mean came out at about a third of the
  design-based one (a design effect near 9 on the variance) in the invented example.
- **`pyfixest` and other clustered standard errors.** Clustering at the PSU removes the worst of the problem for a one-stage
  design, but it ignores strata, finite population corrections, replicate-weight variance and the right handling of subgroups.
  Use it only as a rough cross-check, say so, and report the design-based result.

When the design is complex enough to need it and the only tool in reach is not design-based, say that the standard errors are
not design-based and treat the confidence intervals as too narrow, rather than reporting them as if they were.

## Related documentation

- `SKILL.md` for the design declaration, subgroup rules and weight-building.
- `statistical-modeling-bayes` for multilevel regression and poststratification when small-area estimates are needed.

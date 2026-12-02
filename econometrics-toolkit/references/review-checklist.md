# Review checklist for estimation code and results

Adapted for Biorouter from the `econometric-reviewer` agent in compound-science
by James Traina (James-Traina/compound-science, MIT, `agents/review/econometric-reviewer.md`
at commit 1ddb81f; see `LICENSE-UPSTREAM`). The plugin's README says it follows
the compound-engineering pattern of Every, and that pattern (a domain reviewer in
place of a general one) is credited there. The checks are rewritten, and the
changes below correct four things in the source.

Corrections to the source:

- **The 104.7 threshold.** The source ties "F below 104.7" to Montiel Olea and
  Pflueger. It belongs to Lee, McCrary, Moreira and Porter (2022), who show that
  a first-stage F above about 104.7 is needed before a conventional 5 percent
  t-ratio test on the 2SLS coefficient has the right size when the instrument is
  not known to be strong; their alternative is a "tF" adjustment of the
  critical value that uses the F you have. Montiel Olea and Pflueger's effective
  F has its own critical values that depend on the number of instruments and the
  size distortion you will tolerate (about 23 for one instrument and a 5 percent
  test that may reject at most 10 percent of the time). Neither is a pass mark of
  10, and Stock-Yogo values assume homoskedastic errors.
- **The baseline period.** The source says to re-examine the model if the
  coefficient on the omitted period (event time minus one) is nonzero. It is zero
  by construction. What deserves a look is the pre-period path around it.
- **Variance syntax.** The source writes a pyfixest clustered fit as
  `vcov={'CL': 'state'}`. The spelling is `vcov={"CRV1": "state"}`. In
  statsmodels it is `fit(cov_type="cluster", cov_kwds={"groups": ids})`; in R
  `fixest` it is `cluster = ~state` or `vcov = ~state`; in Stata
  `vce(cluster state)`.
- **Estimator names.** `IV2SLS`, `IVLIML` and `IVGMM` are in `linearmodels.iv`
  (statsmodels has only a sandbox `IV2SLS`); and TWFE is not "almost certainly
  wrong": it is fine with one adoption date or homogeneous effects, and wrong in
  the specific staggered, heterogeneous case (`event-studies-r.md`).

## Order of review

Identification first, then standard errors, then everything else. A clever
estimator does not rescue a bad design, and wrong standard errors are the most
common silent error.

### 1. Identification

- Is the target parameter named (ATE, ATT, LATE, an event-time effect, a
  structural parameter)? Can the identifying variation be said in one sentence?
- Are the exclusion restrictions, parallel trends, no-anticipation and overlap
  assumptions stated, and is each argued, not just assumed?
- Does functional form drive identification, or only aid estimation?
- Fail: IV with no argument for relevance and exclusion; a causal claim from OLS
  with no treatment of selection. Pass: the assumptions listed with the evidence
  for each.

### 2. Endogeneity

- Omitted variables, simultaneity, measurement error (which way does it bias?),
  bad controls (mediators, colliders), and selection on the sample.
- Fail: post-treatment controls in a total-effect model; reverse causality ignored
  in a cross-section.

### 3. Standard errors

- Clustered at the level of treatment assignment, with the cluster count stated?
- Few clusters (roughly under 40) or few treated clusters: wild cluster bootstrap
  or randomization inference.
- Serial correlation in panels (cluster by unit), spatial correlation (Conley),
  multiple outcomes (adjusted p-values).
- Fail: a default fit with homoskedastic errors on panel data; clustering at the
  individual level when treatment varies by state.

### 4. Asymptotics and sample size

- Is the sample large enough for the approximation, in particular for nonlinear
  models, GMM (moment count against observations, weighting matrix) and
  bootstrap validity for the statistic?

### 5. Sample selection and data

- Representativeness, attrition and survivorship, missing outcomes (what is the
  missingness mechanism?), common support for matching and weighting, outliers
  with and without trimming, and informative missing data.

### 6. Instruments

- Report the first stage in full, an effective F (Montiel Olea and Pflueger) for
  robust or clustered errors, the reduced form, and Anderson-Rubin intervals when
  the instrument may be weak; the tF adjustment of Lee and coauthors is the other
  accepted route. Never treat F above 10 as a rule.
- Overidentification: a Sargan-Hansen J test exists only when there are more
  instruments than endogenous regressors, and a pass does not prove validity.
- State the complier population for a LATE; extending it needs monotonicity and
  homogeneity assumptions. Exclusion is argued on substance.
- Plausibly exogenous bounds (Conley, Hansen and Rossi) for contestable exclusion
  are in `robustness-and-sensitivity-analysis`.

### 7. Staggered adoption

- Is a heterogeneity-robust estimator used, with the control group named
  (never-treated or not-yet-treated) and the aggregation stated?
- Are already-treated controls avoided? Is the Goodman-Bacon decomposition shown
  or the TWFE-versus-robust gap discussed? A sign flip between them is a flag.
- Pre-trends: look at the path and its power (Roth 2022), not only a test.

### 8. Regression discontinuity

- Local linear with a data-driven bandwidth; report the bias-corrected robust
  interval, not only the conventional one; density test for manipulation;
  predetermined covariates as falsification outcomes; placebo cutoffs; avoid
  high-order global polynomials.

### 9. Package usage

| Package | Check |
| --- | --- |
| statsmodels | `cov_type` set on `fit`; formula matches intent |
| linearmodels | entity and time effects set as needed; covariance chosen; rank warnings read; the right estimator class (`IV2SLS`, `IVGMM`, `PanelOLS`) |
| pyfixest, fixest | fixed effects absorb the right variation; `vcov` matches the assignment level; `i()` reference categories; singleton drops reported |
| `did` | `control_group`, `anticipation`, panel versus repeated cross-section, `base_period` |
| `rdrobust` | which interval is reported; bandwidth rule |
| `clubSandwich` | `CR2` (Bell-McCaffrey) preferred to `CR0` for small samples |
| optimizers | convergence status read, gradients, bounds, several starting values |

`lfe` and `felm` are retired in favour of `fixest::feols`; their multiway cluster
formula differs.

### 10. Calibrated and structural work

For calibration and moment matching (moments at least as many as parameters,
sensitivity to calibrated values, simulation noise in standard errors), and for
demand and equilibrium models, use the structural skills when installed; this
list covers estimation of reduced-form designs.

### 11. Specification flow

Trace model, estimator and code, and look for mismatches: "2SLS" described but
OLS on fitted values run; "efficient GMM" described but an identity weighting
matrix used; clustering stated but not applied. Tests must match the identification
(for weak instruments with heteroskedastic errors use Kleibergen-Paap or the
effective F, not Cragg-Donald).

### 12. Sanity before robustness

Check the sign, the magnitude against a back-of-envelope benchmark, and the
dynamics of an event study (a trend in the pre-period, or post-period coefficients
that jump without pattern, points to specification error) before running any
robustness check.

### 13. Causal language must match the design

| Design | What may be said |
| --- | --- |
| Randomized experiment | The treatment caused the difference in outcomes (intention to treat unless compliance is handled) |
| Instrumental variable | The effect for compliers, under relevance, exclusion and monotonicity |
| Difference in differences or event study | The effect on the treated, under parallel trends and no anticipation |
| Regression discontinuity | The effect at the cutoff for units near it |
| Synthetic control | The effect on the treated unit, if the weighted donors reproduce its counterfactual |
| Selection on observables | An adjusted association, causal only under the stated conditional independence |
| Descriptive regression | Co-movement; no causal verbs |

Ask whether the claim survives a skeptical referee. State what evidence would
change your mind about each major finding.

### 14. Results verification

- Every table number traces to code output (exact match, including rounding);
  star thresholds match the stated convention; the same specification gives the
  same number in every table.
- Subgroup Ns add up; text numbers match tables; abstract numbers match text.
- After any revision, output files are newer than the last code change and all
  tables reflect the same sample.
- Summary statistics are computed on the analysis sample, with units stated.
- `claim-evidence-integrity` and `replication-package-audit` run this trace in
  full.

## Reporting the review

Lead with at most five high-signal findings; a wrong headline coefficient is
worth more than ten formatting mismatches. For each, say what is wrong, why it
matters (the econometric principle), the exact fix, and the evidence that would
change your mind. Rate confidence: report at high confidence, caveat at moderate,
and leave out guesses. A review reads and reports; it does not edit the files it
reviews.

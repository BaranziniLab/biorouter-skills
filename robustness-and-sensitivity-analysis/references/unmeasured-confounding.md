# Unmeasured confounding

Use this when the estimate rests on "no unmeasured confounding" (observational exposure effects,
regression adjustment, matching, weighting). Sensitivity analysis here asks how strong a
confounder would have to be to explain the result, not whether one exists.

## 1. E-values (ratio scale)

VanderWeele and Ding (2017). For a risk ratio RR, the E-value is the smallest strength of
association, on the risk-ratio scale, that an unmeasured confounder would need with both the
exposure and the outcome, beyond the measured covariates, to fully explain the estimate.

- For RR at least 1: `E = RR + sqrt(RR * (RR - 1))`.
- For RR below 1, invert first: use `1 / RR`. A protective estimate of 0.5 has the same E-value
  as 2.0.
- **Confidence interval rule.** Report the E-value for the limit nearer 1: the lower limit for a
  harmful estimate, the **upper** limit for a protective one. If the interval contains 1, the
  E-value for the interval is **1**. Do not use the limit farther from 1.
- Known answer: RR 3.9 (1.8 to 8.7) gives 7.26 for the estimate and 3.0 for the interval.

### Converting other effect measures

The E-value is defined for a risk ratio. Convert first, and say which conversion was used.

| Measure | Conversion | Condition |
|---|---|---|
| Odds ratio | RR is about OR | outcome rare (under about 10 percent) |
| Odds ratio | RR is about the square root of OR (invert first if OR is below 1) | outcome common |
| Hazard ratio | RR is about HR | outcome rare at the end of follow-up |
| Hazard ratio | RR is about `(1 - 0.5^sqrt(HR)) / (1 - 0.5^sqrt(1/HR))` | outcome common |
| Standardised mean difference d | RR is about `exp(0.91 * d)` | roughly normal outcome |
| Risk difference | RR = `(p0 + RD) / p0`, with p0 the observed risk in the unexposed | needs p0; treats it as fixed |

The common-outcome hazard ratio rule is **not** the odds-ratio square root. Using the square
root for a hazard ratio is a frequent mistake and changes the answer. A conversion is chosen by
what was measured, so always state "rare" or "common"; `scripts/evalue.py` makes it an explicit
flag.

### Using the bias factor

If a confounder has risk ratios RR_EU with exposure and RR_UY with the outcome (both oriented to
be at least 1), the largest factor by which it can move a risk ratio is
`B = RR_EU * RR_UY / (RR_EU + RR_UY - 1)` (Ding and VanderWeele 2016). The observed RR divided by
B (for a harmful estimate) is the least the adjusted RR could be. Setting both strengths to the
E-value gives B equal to the RR, which is how the E-value is derived.

**Ratio scale only.** B does not apply to a risk difference, a mean difference or a regression
coefficient. Do not multiply or divide an additive estimate by it, and do not search an additive
estimate for the value of B that reaches zero. For a regression coefficient use the robustness
value below.

### Reading an E-value

Compare it with the associations the measured covariates actually have with exposure and
outcome (the strongest measured confounders are the benchmark). If the strongest measured
covariate has RR of 1.8 with the outcome and the E-value is 2.1, a confounder only slightly
stronger than anything measured could do it. There is no universal cutoff, and an E-value says
nothing about whether such a confounder exists.

## 2. Robustness value for regression (Cinelli and Hazlett)

Cinelli and Hazlett (2020), implemented in `sensemakr` (R, Stata, Python). Needs the treatment
coefficient, its standard error and the residual degrees of freedom.

- The **robustness value** RV_q is the partial R-squared a confounder would need with both the
  treatment and the outcome (given the measured covariates) to reduce the estimate by the
  fraction q. RV for q = 1 is the strength that brings the point estimate to zero.
- Formula: let `f_q = q * |t| / sqrt(dof)`; then `RV_q = 0.5 * (sqrt(f_q^4 + 4 * f_q^2) - f_q^2)`.
  `RV` for the confidence limit to reach zero also uses the critical t value; use `sensemakr`.
- **Benchmark bounds.** Ask what a confounder as strong as a named measured covariate (or k times
  as strong) would do, and plot the adjusted estimate over a grid of partial R-squared pairs.
  The grid and the benchmarks are the result, more than the single RV.
- Bias for stated strengths: `|bias| = se * sqrt(dof) * sqrt(r2_y * r2_d / (1 - r2_d))`, where r2_y is
  the confounder's partial R-squared with the outcome and r2_d with the treatment. The bias equals
  the estimate when both are set to RV_1 (a built-in check; see `tests/test_confounding_bounds.py`).

## 3. Coefficient stability and Oster's delta

Oster (2019), extending Altonji, Elder and Taber (2005). Compare the treatment coefficient and
R-squared in a short model without the controls (beta-short, R2-short) with the controlled model
(beta-ctrl, R2-ctrl).

- Choose **Rmax**, the R-squared of a hypothetical regression with all relevant variables.
  Oster's calibration suggests `Rmax = min(1.3 * R2-ctrl, 1)`. It is **1.3 times the controlled
  R-squared**, capped at 1. Some copies of this method write 2.2 times the controlled R-squared; that
  is wrong. Say what Rmax was and show a second value.
- Approximate bias-adjusted coefficient for proportional selection delta:
  `beta* = beta-ctrl - delta * (beta-short - beta-ctrl) * (Rmax - R2-ctrl) / (R2-ctrl - R2-short)`.
  The delta that sets this to zero is `delta0 = beta-ctrl * (R2-ctrl - R2-short) / ((beta-short - beta-ctrl) * (Rmax - R2-ctrl))`.
- Worked example: beta-short 1.0 (R2 0.1), beta-ctrl 0.6 (R2 0.4), Rmax 0.52 give
  beta*(delta = 1) = 0.44 and delta0 = 3.75.
- Oster's benchmark is delta = 1 (selection on unobservables as strong as on observables). Report
  the identified set between beta-ctrl and beta*(delta = 1), and whether it excludes zero. Other
  readings, such as "delta above 2 is very robust", are not part of the method.
- The formulas above are the approximation. The exact estimator needs the variances of the
  treatment and the control index; use `psacalc` or `robomit`. The method assumes the controls
  are chosen without reference to the result and that movement of the R-squared is informative;
  it is weak when the controls explain almost nothing.

## 4. Rosenbaum bounds for matched designs

Rosenbaum (2002). Gamma is the factor by which two matched units' odds of treatment could differ
because of an unmeasured variable. At Gamma = 1 the analysis is the usual one; raise Gamma and
compute the worst-case p-value (and point-estimate range). Report the **sensitivity value**: the
Gamma at which the conclusion would stop being significant at the chosen level.

- For a binary outcome in matched pairs with n discordant pairs and T pairs where the treated unit
  has the event, the upper bound is `P(Binomial(n, Gamma / (1 + Gamma)) >= T)`.
  `scripts/confounding_bounds.py rosenbaum` computes it and finds the crossing Gamma.
- For continuous outcomes use Wilcoxon signed-rank bounds (`rbounds`, `sensitivitymw`, `senmw`).
- Amplification (Rosenbaum and Silber 2009) restates Gamma as a pair of strengths for the
  unmeasured variable, which is easier to judge against measured covariates.

## 5. Negative controls

Lipsitch, Tchetgen Tchetgen and Cohen (2010).

- A **negative control outcome** is an outcome the exposure cannot plausibly affect but that shares
  the suspected confounders. A clear association with it is evidence of bias; a null one is
  reassuring only to the extent the shared-confounder story is believable.
- A **negative control exposure** is an exposure that cannot affect the outcome but shares the
  confounding structure with the real one.
- Choose them before looking at results, say why each qualifies, and report them even when they
  look bad. A **positive control** (a known effect) shows the design could detect something.
- Negative controls detect bias; they do not remove it, and a null result does not prove no
  unmeasured confounding.

## 6. Other numbers that come up

- **Minimum detectable effect.** For two equal arms with N people in all, a two-sided 5 percent
  test and 80 percent power, the detectable difference is `(1.96 + 0.84) * 2 * sd / sqrt(N)`, which is
  about `5.6 * sd / sqrt(N)`. The 2.8 is only the multiplier on the standard error of the difference;
  using 2.8 / sqrt(N) halves the answer.
- **Selection into the sample, measurement error and missing data** each have their own bounds
  (Manski bounds in `design-based-checks.md`; misclassification bias analysis); do not stretch an
  E-value to cover them.

## References

- VanderWeele TJ, Ding P. Sensitivity analysis in observational research: introducing the E-value. Ann Intern Med 2017;167:268-274.
- Ding P, VanderWeele TJ. Sensitivity analysis without assumptions. Epidemiology 2016;27:368-377.
- Cinelli C, Hazlett C. Making sense of sensitivity: extending omitted variable bias. J R Stat Soc B 2020;82:39-67.
- Oster E. Unobservable selection and coefficient stability. J Bus Econ Stat 2019;37:187-204.
- Altonji JG, Elder TE, Taber CR. Selection on observed and unobserved variables. J Polit Econ 2005;113:151-184.
- Rosenbaum PR. Observational Studies, 2nd ed. Springer, 2002. Rosenbaum PR, Silber JH. Amplification of sensitivity analysis in matched observational studies. J Am Stat Assoc 2009;104:1398-1405.
- Lipsitch M, Tchetgen Tchetgen E, Cohen T. Negative controls. Epidemiology 2010;21:383-388.

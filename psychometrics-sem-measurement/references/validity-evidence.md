# Validity evidence beyond fit: convergent, discriminant and method effects

Use this guide after a CFA fits and the question becomes "do the factors measure what we say,
and are they different from each other and from the method?" Fit indices say whether a
structure reproduces the covariances; they do not say the factors are valid. Content,
response-process and consequence evidence are in `instrument-development.md`; this guide is
about relations among the factors and with other variables.

Adapted in part from the validity sections of the d4 skill of **Diverga** (Hosung You, MIT) and
the assessment-design guide of **research-plugins** (Wentor AI, MIT); the formulas and the
cautions are standard (Fornell and Larcker, 1981; Henseler, Ringle and Sarstedt, 2015;
Podsakoff et al., 2003; Campbell and Fiske, 1959). See `LICENSE-UPSTREAM`.

## What to compute

`scripts/validity_indices.R` takes a fitted lavaan CFA and returns these. Run
`Rscript scripts/validity_indices.R` for a demo on invented data.

| Quantity | Meaning | Common guide |
| --- | --- | --- |
| Standardised loadings | Strength of each item on its factor | Most at 0.50 or more, none near zero; low loadings are read with the item content |
| Composite reliability (omega from the loadings) | Reliability of the factor's total score | 0.70 or more for research, more for decisions about individuals |
| Average variance extracted (AVE) | Mean squared standardised loading, the share of item variance the factor explains | 0.50 or more is the usual benchmark for convergent validity (Fornell and Larcker, 1981) |
| Fornell-Larcker comparison | The square root of each factor's AVE against its correlations with the other factors | The square root should exceed the correlations |
| HTMT | Mean correlation between items of different factors divided by the geometric mean of the average within-factor correlations | Below 0.85 (strict) or 0.90 (lenient), or an interval that excludes 1 (Henseler et al., 2015) |

These are guides from simulations and conventions, not pass marks. Three cautions:

- **AVE can understate a good factor.** A factor with composite reliability above 0.70 and
  AVE below 0.50 is still defensible when the content argument is strong; say so rather than
  dropping items to chase 0.50.
- **Fornell-Larcker has low power to find a lack of discriminant validity** when factors are
  highly correlated and loadings are modest. HTMT is more sensitive; report both, and when a
  pair is close, test whether a model that constrains their correlation to 1 fits worse
  (chi-square difference test, with the usual caveats), or whether the factors correlate with
  an outside variable differently.
- **The formulas assume simple structure.** Items load on one factor and have no residual
  covariances. With cross-loadings or correlated residuals the function stops instead of
  returning a number the formula does not define. Bifactor models need omega hierarchical and
  explained common variance, not AVE.

With ordinal items fitted by WLSMV the loadings are on the latent response scale: say so, and
use polychoric correlations for HTMT (`ordinal = TRUE`).

## Relations to other variables

State the hypothesis, direction and approximate size before looking, then report the
correlation with its interval:

- **Convergent**: a measure of the same or a closely related construct should correlate
  clearly (for example 0.50 or more for the same construct measured differently). A low value
  needs a reason: a different time frame, a narrower facet, an unreliable partner.
- **Discriminant**: a measure of a distinct construct should correlate less. A single cut such
  as 0.30 is not a rule; what matters is that the pattern matches theory and that the
  correlation is not inflated by shared method.
- **Known groups**: groups that should differ do, with an effect size and an interval, and
  groups that should not differ do not (equivalence tests, not a non-significant test).
- **Criterion and incremental**: concurrent and predictive correlations with a criterion, and
  the gain in R-squared or AUC over what was already known, with an interval.
- **Multitrait-multimethod matrix**: when two or more methods measure two or more constructs,
  same-construct correlations across methods should exceed different-construct ones.

Correlations between scores are attenuated by unreliability. Report the observed correlation,
and a disattenuated or latent correlation only with the reliability used, labelled as such.

## Common method variance

Self-report of both predictor and outcome in one sitting can inflate relations. Design first:
separate sources or times, vary response formats, protect anonymity, and put predictor and
criterion items apart. Then check:

1. **One-factor test.** Fit a CFA with all items on one factor. Poor fit is weak reassurance
   (Harman's single-factor test has little power to detect method variance); good fit is a
   warning. Do not present a failed one-factor test as proof of no method effect.
2. **Method factor.** Add a latent factor loaded by all items (or by the reverse-keyed or
   same-format items) and compare with the model without it. If it improves fit and changes
   the substantive loadings or correlations, method variance is material; report both
   solutions.
3. **Marker variable.** Include a variable that should be unrelated to the constructs and see
   how much of the correlation among the scales is explained by its relation to them (the
   smallest correlation with the marker bounds the method effect). A weak marker gives a
   weak check.
4. **Correlated uniquenesses** for the same-format or reverse-keyed items, when a method
   factor is theoretically justified and the model stays identified.

## Modification indices

Every parameter added after seeing modification indices is a hypothesis generated by the
data. Write one line of substantive reason for each (a shared stem, adjacent items,
a reverse-keyed pair, a known method effect), report every change, and test the final model in
new data. An omitted reason means the change should not be made. Do not report fit of the
modified model as if it were the planned one.

## What to report

The model and estimator; standardised loadings with standard errors; factor correlations;
omega and AVE per factor; the discriminant checks you used and what they showed; the
convergent, discriminant, known-group and criterion results against the hypotheses written
beforehand; the method-variance checks and their result; every post-hoc change with its
reason; and the software version.

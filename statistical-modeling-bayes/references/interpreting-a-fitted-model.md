# Interpreting a fitted model: five questions before any number is quoted

A coefficient table is rarely the answer to the scientific question. Once a model is fitted and
checked, settle these five things in order and write each one down; the numbers then follow
from the model. Original text for Biorouter. In R, the `marginaleffects` package answers
all five with one interface (`predictions()`, `comparisons()`, `slopes()` and their `avg_`
forms); `emmeans` does the same for means and contrasts. Python has a `marginaleffects` port, and
statsmodels offers `get_margeff()` for discrete-choice models and `get_prediction()` for others.

## 1. Quantity

What exactly is being reported? Name it in words the person would use: "the expected change in
systolic pressure in mmHg when the dose goes from 0 to 10 mg", "the risk difference between
treated and untreated", "the ratio of event rates". Choose the scale on purpose.

- Coefficients on a link scale (log odds, log rate) are not effects people can read. A logistic
  coefficient is a log odds ratio, which is not a change in risk and does not stay the same when
  you add a covariate that is unrelated to exposure (odds ratios are non-collapsible).
- Report the quantity that matches the decision: a risk difference or a number needed to treat for a
  clinical choice, a ratio for a mechanism.
- A coefficient inside an interaction is the effect at the reference level of the other variable, not
  an average effect. If the model has the interaction, the main effect row is not the answer.

## 2. Grid

At which values of the other variables is the quantity computed? The honest options:

- **Every observed row** (an average over the sample's own covariate mix), the usual default for an
  average effect in the study population.
- **Representative values** chosen and named: the mean age, a typical patient, the reference level.
  Say that they are representative; a grid built from means of a binary or skewed variable describes
  nobody.
- **A counterfactual grid**: every row set to treated, then every row set to untreated, then compare.
  This is the right grid for a causal quantity under the assumptions that make the model causal
  (`causal-identification-gates` decides whether it is).

A grid outside the data is an extrapolation; check that every grid point lies inside the range
and the combinations seen.

## 3. Aggregation

Do you want the estimate at one grid point, a contrast between two, or an average over many? And
which average: over rows (the population in the study), over a weighted target population
(poststratification weights, `references/mrp-and-blavaan.md`), or within subgroups?

For a mixed model, say whether the quantity is conditional on the random effects (the typical unit,
random effects at zero) or marginal over them (the average across units). The two differ for any
non-linear link, and they answer different questions: how this kind of patient fares versus how the
population fares.

## 4. Uncertainty

How is the interval built, and does it cover the thing you are claiming?

- A delta-method or bootstrap interval for a derived quantity (a difference of predicted
  probabilities) is not the interval of a coefficient; compute it for the quantity itself.
- Confidence intervals say nothing about the model being right; credible intervals from a Bayesian
  fit are conditional on the prior and likelihood. Say which you give.
- Intervals for many comparisons at once need a simultaneous or adjusted version (`emmeans(adjust=)`)
  or an explicit statement that they are not adjusted.
- A prediction interval for a new observation is wider than the interval for a mean; label which one.

## 5. Test

If the report carries a p-value, it should test the quantity named in step 1 against a null stated
on the same scale and grid, not the coefficient that happens to be convenient. Write the null as a
sentence ("the average risk difference is zero") and use the contrast function of the package to
test it (`hypotheses()` in `marginaleffects`, `contrast()` or `test()` in `emmeans`). For
a claim of "no important difference", test equivalence against a margin the person can defend
before looking, not a failure to reject.

## A short worked frame

"For adults in this study, treated versus untreated, the average difference in the probability of
remission is <estimate> (95% CI <low> to <high>), averaged over the observed covariate values, from a
logistic mixed model with a random intercept for clinic, with the clinic effects integrated out. The
null tested is a difference of zero." Each phrase answers one of the five questions; a sentence that
cannot be written this way is not ready to report.

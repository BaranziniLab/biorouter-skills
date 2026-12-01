# Disparity measures

## Pick the reference and say why

Every difference is a difference from something. Name the reference group and the reason: the
best-off group, the largest group, the overall rate or a policy target. A gap against "the
majority" is not the same thing as a gap against "the best". Report more than one when they tell
different stories, and never choose the reference after seeing which gives the larger gap.

## Absolute and relative, always both

- **Rate or risk difference** (group minus reference), in percentage points or per 100,000.
  It says how many more events per person. `equity_table.py` uses the Newcombe hybrid score
  interval, which behaves well at small counts.
- **Rate ratio or risk ratio** (group over reference), with a log-scale interval. A ratio can
  stay flat while the absolute gap grows (when the overall rate rises) and the reverse. Report both.
- When the outcome is rare or common, say which direction the ratio is read: of the harm
  (the disease) or of the benefit (screening done). They give different relative gaps.
- Rates that compare populations with different age structures need age standardisation
  (direct, to a stated standard population). Report crude and adjusted.

## Summary indices for ordered groups

Use when groups have a natural order (deprivation quintiles, education levels, income bands).
Order from most to least disadvantaged. `equity_table.py --ordered` prints:

- **Slope index of inequality (SII):** the fitted rate difference between the least and most
  disadvantaged ends, from a regression of group rates on their ranked midpoints, weighted by
  group size. A negative value means the rate is higher in the more disadvantaged groups.
- **Relative index of inequality (RII):** the same contrast as a ratio of fitted rates: the fitted
  rate at the least disadvantaged end divided by the fitted rate at the most disadvantaged end. A
  value below 1 means the rate is higher among the disadvantaged (it agrees in direction with a
  negative SII); above 1 means it is lower. Some papers define RII the other way round, so state
  which one you report.
- **Concentration index:** the area between the line of equality and the curve of the outcome
  against the cumulative share of the population ranked by advantage. Here a negative value means
  the outcome is concentrated among the disadvantaged. For a bounded binary outcome, note that
  the plain index depends on the mean rate; an Erreygers correction is a common alternative.

These printed values carry no interval. For an interval, bootstrap the person-level data in R or
Python, inside the privacy rules, and report the seed.

## Decomposition

To ask what drives a gap between two groups:

- **Oaxaca-Blinder** splits a mean difference into an explained part (differences in measured
  characteristics) and an unexplained part (differences in how characteristics relate to the
  outcome). For a binary outcome use a nonlinear version or a linear probability model and say
  so. R has the `oaxaca` package; Python has `statsmodels` (`OaxacaBlinder`). Report the choice of
  reference coefficients, because the result depends on it.
- **Mediation or regression-based decomposition** when the question is how much of a gap would
  close if a mediator (insurance, travel time, income) were equalised. State the causal
  assumptions; an unmeasured confounder breaks the reading.
- **Theil or concentration decompositions** for inequality across many groups
  (`references/inequality-measures.md`).

An unexplained part is not proof of discrimination; it is what the model did not capture.

## Inequity versus case-mix

Separate two things before adjusting:

- **Case-mix:** differences in age, sex, baseline severity or clinical need that justify
  different outcomes. Adjusting for these answers "is the gap there once need is equal?"
- **Pathway factors:** income, insurance, neighbourhood, language and access. These are often on
  the route by which disadvantage causes the outcome. Adjusting for them can make a real gap look
  explained away.

Show the unadjusted gap, the case-mix-adjusted gap and the fully adjusted gap side by side, say
what each adjustment set means, and keep the pathway factors as decomposition terms rather than
covariates when the question is about inequity.

## Uncertainty and small groups

- Report an interval for every rate and every comparison. Do not read a gap as real because the
  point estimate is large, or absent because it is small; describe the interval.
- Many groups mean many comparisons. State whether you adjusted for them and avoid ranking groups
  whose intervals overlap widely.
- Intersectional cells (race by sex by age) multiply small cells. Coarsen first, then suppress.
- Missing group membership is itself a finding. Report how much was missing by group and how you
  handled it (complete case, multiple imputation, a missing category), and run a sensitivity check.
- Survey data need design-based variances (`survey-weights-complex-samples`).

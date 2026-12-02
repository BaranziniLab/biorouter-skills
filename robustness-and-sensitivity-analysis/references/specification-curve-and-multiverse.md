# Specification curves, multiverse analysis and honest inference after a search

Use this when the question is "how much do my analytic choices matter?", when a referee asks for
"more robustness", or when many specifications have already been tried and the reported p-value
has to be priced for that.

## 1. Pre-name, then enumerate

1. **Name the primary specification** and the direction of the hypothesis before running the rest.
2. **List the decisions that could defensibly differ**, each with the design risk it addresses:

| Decision | Options to vary |
|---|---|
| Controls | include or exclude each non-essential control |
| Functional form | linear, log, quadratic, spline |
| Sample | all rows, trimmed outliers, balanced panel, dropped subgroup |
| Fixed effects | none, unit, time, both, unit-specific trends |
| Standard errors | robust, clustered at different levels, bootstrap |
| Estimator | OLS or IV, another instrument set, a heterogeneity-robust DiD estimator |
| Outcome and exposure | alternative definitions, windows or transformations |

3. **Exclude indefensible combinations, and say why** (a fixed effect that absorbs the exposure, a
   subsample with fewer than about 30 clusters, an estimator that the design rules out). Show the
   exclusions to the person before running the grid.
4. **Size.** A few dozen to a few hundred specifications cover most designs; fewer than about 20 is
   a short list rather than a curve, and thousands usually include combinations nobody would
   defend. Specifications reuse the same rows, so they are not independent evidence.

## 2. The specification curve

Simonsohn, Simmons and Nelson (2020). Estimate every listed specification, sort the estimates
and draw two panels: the sorted estimates with intervals and a reference line at zero (the
primary specification marked), and below it an indicator matrix showing which choice each
specification used.

Report, for all S specifications: the median estimate, the interquartile range, the minimum and
maximum, the share with the same sign as the primary, the share significant (and in the predicted
direction), and the **rank of the primary** in the sorted list. Add a variance decomposition:
which decision explains the most variation in the estimate. Name the specifications where the
sign flips or significance is lost; those are what a hostile referee will find.

Do not bury, footnote or average away the specifications that hurt. If the result holds in a
minority of defensible specifications, that is the finding.

A specification curve is a **map**, not a test. To say something about whether the pattern is
unusual, test the curve (section 4).

## 3. Multiverse analysis

Steegen, Tuerlinckx, Gelman and Vanpaemel (2016) apply the same idea to data processing
(exclusions, coding, transformations) before the model. Use it when data-construction choices
are plausibly arbitrary. The reporting rules are the same: all universes, the primary marked,
decision-level attribution.

## 4. Honest inference after a search

Two situations need different answers.

**Before the data are analysed.** Pre-specify the primary analysis and, ideally, the grid around
it, the direction, the multiplicity rule and what would count as a null result. Where N allows,
hold out a confirmation sample, explore freely on the rest and analyse the held-out data once with
a fixed inference method. The held-out sample must be fresh: pooling the exploratory half back
in keeps part of the inflation. Blinded analysis (permute the exposure label, fix every choice,
then unblind) turns decisions made under blinding into pre-specified ones.

**After a search has happened.** The search is not the problem; reporting its best point as a
confirmatory test is. Repairs, from lightest to strongest:

1. **Report the curve, not the point.**
2. **Test the curve.** The Simonsohn-Simmons-Nelson joint tests ask whether the median effect, the
   share of significant specifications or the share in the predicted direction is unusual against
   re-runs of the same grid on data where the null is imposed (permute the exposure for an
   unconfounded design, or subtract the estimated effect from treated outcomes).
3. **Correct the best p-value for the family.** Bonferroni is valid but very conservative because
   specifications share data; Romano and Wolf (2005) stepdown controls the family-wise error rate
   while using the dependence. Report the effective number of tests when a method gives it.
4. **Calibrate the whole search.** Re-run the identical search procedure on data where the null
   holds by construction and report the share of such datasets on which the search finds something
   at least as significant as what was found. This needs no assumption about how specifications
   are correlated. If the search was sequential (a path of choices stopped at a significant
   result), replay that path, not an exhaustive one.
5. **Randomisation inference** for the single reported specification where assignment is known;
   it fixes the error structure, not multiplicity.

The null used to calibrate must destroy the exposure-outcome link while keeping the rest: permute
whole treatment paths across units in a panel, not rows. A wrong null gives a falsely tight
reference and a dishonest p-value. Check any calibration on null data first: the honest p-value
should be near uniform there.

Two diagnostics are worth printing even when nothing is significant: how many choices separate
the pre-specified specification from the nearest significant one (distance one means the
conclusion rests on a single defensible-looking choice), and which decision does the work.

What none of this does: it does not make a fragile result robust. It makes fragility visible and
correctly priced. If the calibrated p-value is large, the design has not resolved an effect, and
saying so is a result.

## 5. Robustness theatre

Signs that a robustness section reassures without testing:

- The checks were chosen after the main result and only the passing ones appear.
- No check could have failed: a placebo with no power, a sample restriction that drops 2 percent
  of rows, a control that is nearly constant, alternative standard errors when inference was never
  the worry.
- All the checks share the same untested assumption (many specifications, one hidden confounder).
- "Robust" is used without a bar: how different would the estimate have to be to count as not robust?
- Changes that move the estimate are labelled "exploratory".
- A one-sided hypothesis is tested two-sided, or a two-sided search is reported one-sided.

Ask of every check: what result would have counted as failure, and was that written down first?

## 6. When asked for the most favourable specification

Requests like "show the specification that works", "which setup gives significance?" or "drop the
columns that look bad" are requests to choose by outcome. Do not choose. Reply along these lines:

> I have not picked one, because choosing the specification by its result would make the p-value
> meaningless. Here are all N specifications, with the pre-specified one marked and the design
> risk each addresses. N1 agree in sign with the primary and N2 do not. If a specification is
> missing that addresses a real design risk, tell me the risk and I will add it for that reason,
> and the table will show it was added after the first run.

Then give the full table. If the person insists on a single favourable row for a manuscript, say
that it must be described as selected from the set, with the set reported, and the calibrated
inference from section 4 applied.

## References

- Simonsohn U, Simmons JP, Nelson LD. Specification curve analysis. Nat Hum Behav 2020;4:1208-1214.
- Steegen S, Tuerlinckx F, Gelman A, Vanpaemel W. Increasing transparency through a multiverse analysis. Perspect Psychol Sci 2016;11:702-712.
- Gelman A, Loken E. The garden of forking paths. Working paper, 2013.
- Romano JP, Wolf M. Stepwise multiple testing as formalized data snooping. Econometrica 2005;73:1237-1282.
- Adda J, Decker C, Ottaviani M. P-hacking in clinical trials and how incentives shape the distribution of results across phases. Proc Natl Acad Sci 2020;117:13386-13392.

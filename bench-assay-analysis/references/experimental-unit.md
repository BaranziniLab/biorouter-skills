# The experimental unit, replicates and nested designs

Biorouter-written. `scripts/replicates.py` implements the single-level case; this page says when to leave it.

## The rule

The unit of analysis is the thing that could have been assigned to a treatment independently: an animal, a donor, a flask grown on its own, an independent day of an experiment. Wells, technical repeats of a measurement, replicate lanes, and repeated reads of the same sample are **technical** replicates. They shrink measurement noise; they do not add independent evidence about the question. Treating 3 wells from one culture as n = 3 makes the interval too narrow and the p value too small, often by a large factor.

| Observation | Typically |
| --- | --- |
| Three wells of one dose on one plate | technical |
| The same lysate run on three blots | technical (for that lysate) |
| Three cultures started separately on one day | biological, but they share the day |
| One culture on three days | biological only for the day-to-day question |
| Three plates of one experiment | technical for the experiment |
| Three independent experiments | biological replicates of the experiment |
| Ten cells from one animal | technical (cells within animal) |

If you cannot say what the unit is, stop and settle it. A pseudoreplicated result cannot be rescued by a better test.

## What `replicates.py` does

Averages the rows of each `unit` (geometric mean with `--log`), then summarises the groups on the unit means: n, mean, SD, a t interval for 3 or more units, and optionally a Welch comparison with a reference group. A group with fewer than 3 units shows its estimate and no interval. A unit that appears in two groups is an error. It does not adjust for several comparisons and says so.

## When one level is not enough

Use a mixed model (`statistical-modeling-bayes`) when any of these holds: units are nested (cells in wells in donors), the same unit is measured repeatedly over time, units share a batch or plate that is not balanced across groups, or the counts differ a lot between units. Example in R:

```r
library(lme4)            # fixed effect for treatment; random intercepts for the real units
m <- lmer(log_value ~ group + (1 | donor) + (1 | donor:plate), data = d)
confint(m, method = "profile")
```

The random-effect terms are the real units, not the wells. With fewer than about 5 levels for a random effect the variance is poorly estimated; say so and prefer a summary-statistic analysis on the unit means. For potency, the same logic is `dose_response.py` with an `experiment` column: fit each experiment, then summarise the log EC50 across them.

## Batches and plates

If treatments are not balanced across plates, days or operators, those differences are confounded with the treatment. Put the batch in the model, or ratio to a control on the same batch, and say which. A QC measure on one plate (`plate-qc.md`) does not settle a batch problem across plates.

## Reporting

Give n as the number of independent units, say what a unit is, say how many technical repeats were averaged, and give the interval's scale. If an analysis used wells as n, say so and do not call the result a test of the biology.

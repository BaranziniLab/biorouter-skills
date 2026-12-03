# Continuous outcomes: getting usable numbers

> Original wording. The calculations are standard methods (Cochrane Handbook for Systematic
> Reviews of Interventions, chapters on analysing data and on missing data; Wan and colleagues
> 2014 for the median and interquartile range conversion; Senn and others on ANCOVA). Verify
> each formula against the current Handbook before you cite a section number.

Use `scripts/continuous_outcomes.py` for the arithmetic. Record the method, the inputs and the
result for every recovered value in the extraction table, and mark it "estimated".

## Prefer what the trial reports

Order of preference for one outcome in one randomised trial:

1. The treatment effect adjusted for baseline (ANCOVA, or a mixed model with baseline as a
   covariate), with its standard error or confidence interval. This usually has the smallest
   variance and is unbiased in a randomised trial.
2. The difference in final values with its SD.
3. The difference in change from baseline, with the SD of the change.

Do not mix change scores and final scores in one standardised mean difference unless the scales
and populations support it. Pooling mean differences of change with mean differences of final
values on the same scale is acceptable; pooling standardised differences of the two is not.
Harmonise direction: multiply by -1 where a lower score is better on one scale and worse on
another.

## Recovering an SD

| You have | Do |
| --- | --- |
| Standard error of a mean | SD = SE times the square root of n |
| 95% confidence interval of one group's mean | SD = square root of n times (upper minus lower) divided by twice the critical value. Use a t value for small groups (under about 60), the normal value otherwise |
| Interval of a difference between groups | Recover the standard error of the difference, then the pooled SD. Do not use the group n alone |
| Median and quartiles | Mean and SD estimates (below), with the caution about skew |
| Range only | Last resort. Estimates are poor; mark as such and test in a sensitivity analysis |

Command: `python3 scripts/continuous_outcomes.py sd-from-ci --lower 4.0 --upper 6.0 --n 25`.

## Median and interquartile range

Where the outcome is skewed the median is the right summary and the mean estimate is not. When
studies must be combined on the mean scale, estimate the mean and SD from the median, quartiles
and n with a published method such as Wan and colleagues (2014), run the pooled analysis with and
without the estimated values, and say that the estimate assumes a roughly normal outcome.
`mean-sd-from-median-iqr` does the arithmetic and refuses n under 5.

## Pre-post correlation

The SD of a change score needs the correlation between baseline and follow-up, which papers seldom
report. Take it from a trial in the review that reports it, or from a published source for the
same instrument, state which, then rerun the analysis with a lower and a higher value. Report the
spread. Never choose the value that makes the result significant.

`python3 scripts/continuous_outcomes.py change-sd --sd-pre 10 --sd-post 11 --r 0.6`

## Cluster designs

A cluster trial analysed as if individuals were independent overstates its precision. If the trial
did not account for clustering, divide each group's n by the design effect, 1 + (m - 1) times the
intracluster correlation, where m is the mean cluster size. Take the ICC from the trial, a similar
trial or a published table, name it, and test other values.

`python3 scripts/continuous_outcomes.py design-effect --cluster-size 20 --icc 0.05 --n 400`

## Multiple arms, time points and outcomes

- With one shared control arm in several comparisons, split the control group's n (or combine the
  active arms) so the control is not counted twice.
- Fix in the protocol which time point enters the analysis. Do not pick the one with the best
  result.
- Fix the main outcome of each construct before extraction.

## Check the numbers

Dual extraction for outcome data: two people, or a person and a second pass, extract every value;
agree a tolerance in advance (for example any difference above 0.1 of an SD, or any difference in a
count) and resolve each larger difference against the source page.

Screen suspicious means and SDs before pooling:

- A mean of integer-valued items must be consistent with the sample size (a GRIM-type check).
- SDs that are implausibly small for a bounded scale, or identical across arms and time, are a
  prompt to read the paper again.
- A reported p-value, confidence interval and effect estimate must agree with one another.

Use the numbers checks in `replication-package-audit` when they are available in the chat, and
recompute by hand when they are not. A failed screen is a query to the authors or a sensitivity
analysis. It is not a finding of misconduct.

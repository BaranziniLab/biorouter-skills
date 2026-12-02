# Comparing runs and models

Use this guide when you hold scores for two runs, models or settings and must say whether one is better. It is
written for the common case in scientific machine learning: a handful to a few dozen scores per method, scored on
the same independent units. Collecting trustworthy scores is `evaluation-harness.md`.

## Pair the scores

Score both methods on exactly the same units: the same folds, the same held-out patients, sites or time windows, and
the same seeds where the seed controls the split. Take the difference unit by unit and analyse the differences. A
paired analysis removes the unit-to-unit variation that both methods share, so it detects smaller real gains than
comparing two means with their own spreads.

The unit must be independent. Ten bootstrap resamples of one test set are not ten units. Ten repeats of training
with the same split measure training noise only; they say nothing about how the result moves to new patients.
When both kinds of variation matter, report them separately.

## What to report

For each comparison, give:

1. The mean gain (B minus A, with the sign convention stated, and the direction flipped for losses and errors).
2. An interval for the gain. A bootstrap over the units is a good default: resample the units with replacement,
   recompute the mean difference, and take the 2.5th and 97.5th percentiles. With fewer than about 10 units the
   bootstrap is optimistic, so also give the number of units where B won.
3. A test only if a decision needs one. A sign-flip permutation test on the paired differences needs no normality
   assumption: flip the sign of each unit's difference at random, recompute the mean, and count how often the
   flipped mean is at least as large as the observed one in absolute value. With 15 or fewer units, enumerate all
   flips instead of sampling.
4. A paired effect size (the mean difference divided by the standard deviation of the differences), so a reader can
   judge size apart from significance.
5. The smallest gain your units could have detected. With `n` paired units and a spread `s` of the differences, a
   gain below roughly 2.8 `s` / sqrt(`n`) is missed about one time in five. When the interval includes zero and that
   figure is larger than the gain you care about, the honest statement is "underpowered", not "no difference". When
   the interval includes zero and is narrow, "no meaningful difference" is supportable.

`scripts/compare_runs.py` computes all of these from a CSV with columns `unit,a,b`:

```bash
python scripts/compare_runs.py scores.csv                       # higher is better
python scripts/compare_runs.py losses.csv --lower-is-better
python scripts/compare_runs.py folds.csv --cv-test-fraction 0.2 # folds of one data set
python scripts/compare_runs.py scores.csv --gain-of-interest 0.01 # lets the reading say underpowered or no meaningful difference
```

## Cross-validation folds are not independent

The training sets of different folds overlap, so the fold scores are positively correlated and a plain paired
interval over folds is too narrow. Two defences:

- Repeat the whole cross-validation with different shuffles and compare per repeat, or hold out whole independent
  units (sites, cohorts) and compare on those.
- Widen the interval with the variance-corrected t statistic, which replaces the usual variance of the mean
  difference, `s^2 / n`, by `s^2 (1/n + t/(1-t))` where `t` is the test fraction of each fold (0.2 for 5-fold).
  Use it with `n - 1` degrees of freedom. The script does this when you pass `--cv-test-fraction`, and then its `reading` line judges the corrected interval, not the bootstrap one.

## Many comparisons

If you compare a dozen variants and report the best, the best one's gain is inflated by selection. Either decide on
a single primary comparison before looking, or correct for the number of comparisons (Holm's step-down procedure is
simple and never worse than Bonferroni), or confirm the winner on data that played no part in the selection. For an
ablation table, say which comparisons were planned and which were noticed afterwards.

## Pitfalls

- Reporting a mean with an unlabelled `±`. Say whether it is a standard deviation across units, a standard error of
  the mean, or an interval, and over what units.
- Treating a gain inside the seed-to-seed spread as a difference. Compare the gain with the paired interval, not
  with the size of the score.
- A significance test on thousands of pooled rows from a few patients. The patients are the units, not the rows.
- Ranking on a metric the task does not need. Pick the metric from the decision in `SKILL.md` before the runs.
- Dropping a failed run, a diverged seed or an unlucky fold without saying so. Report how many were dropped and why.

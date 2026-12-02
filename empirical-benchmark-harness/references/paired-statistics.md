# Paired statistics for comparing two variants

Written for Biorouter; standard methods, no upstream text. `scripts/paired_stats.py`
implements everything below with the standard library and has tests.

## Why paired

Both variants run on the same tasks, so differences in task difficulty cancel in
the within-task difference. The unit is the task. Several runs of one task are
averaged first: ten runs of the same task are not ten independent tasks, and
counting them so makes the interval look ten times too narrow.

## What the script reports

| Output | Meaning |
| --- | --- |
| `mean_difference_a_minus_b` | The average over tasks of (score A minus score B) |
| `bootstrap_95_interval` | Percentile bootstrap over tasks (10,000 resamples, seeded). With few tasks it is wide and ragged; take it as a guide |
| `sign_test` | Exact two-sided binomial test on the non-tied tasks: how often A beat B. It ignores size, so it is robust and low-powered |
| `sign_flip_test` | Paired permutation test: under no difference each task's sign is arbitrary. Exact up to 16 tasks, Monte Carlo above |
| `dz` | Mean difference over its standard deviation: the standardized paired effect |
| `mcnemar_exact` | Only when every score is 0 or 1: the exact test on the tasks where exactly one variant passed |

Use the sign-flip test as the main test when scores are rubric points, the sign
test when you distrust the scale, McNemar for pass or fail.

## Reading the result

- Eight tasks cannot detect a small difference. The smallest p-value of the exact
  sign test with n non-tied tasks is 2 / 2^n, so with six non-tied tasks the best
  possible p is 0.031; with five or fewer it can never reach 0.05. Say the
  benchmark is underpowered instead of reporting "no difference".
- Do not run many variants and report the best one. If you compare k variants,
  adjust (Holm) or say how many you tried.
- A difference is about these tasks. Generalizing to new tasks needs tasks drawn
  to represent them, and new seeds for the generators.
- Report cost beside quality: time, tokens and tool calls per task, from the
  run metrics. A variant that is slightly better and five times slower is a
  different recommendation.

## Example

```
python3 -I scripts/paired_stats.py scores_current.json scores_edited.json
```

with each file `{"bad_control": [2, 3, 2], "weak_iv": 1, ...}` (one entry per
task, a list when there are repeated runs).

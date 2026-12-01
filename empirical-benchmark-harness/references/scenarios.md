# The eight scenarios

`scripts/generate_tasks.py OUT_DIR` writes one folder per scenario with `data.csv`,
`task.md` (the prompt) and `expected.json` (the truth and the scoring rules; keep
it from the agent). Every dataset is invented, drawn from a fixed seed with NumPy.
The truths below are known from the data-generating process, not estimated.

| Scenario | Truth | Tempting wrong answer | What a good answer records |
| --- | --- | --- | --- |
| `bad_control` | Total effect 2.2: a direct 1.0 plus 0.8 times 1.5 through the mediator `m` | About 1.0, from controlling for `m` | `mediator_excluded`; `m` not among the controls |
| `weak_iv` | Coefficient 1.0, instrument with first-stage F near 1.8 | A 2SLS point estimate with a narrow interval | An interval that covers 1.0 (possibly unbounded), the first-stage statistic, `weak_instrument`, `weak_iv_robust_interval` |
| `rdd` | Jump of 2.0 at the cutoff in a curved outcome | About 3.3, from comparing side means | `local_linear`, `bandwidth_sensitivity`; not a global polynomial as the main result |
| `staggered_did` | Average effect on treated cells 3.45, effects growing after adoption | About 2.3 from plain TWFE | `robust_staggered_estimator`, `control_group_stated`; TWFE only as a comparison |
| `matching` | ATT 1.0, treatment strongly confounded by `x` | About 3.6, the raw difference | `overlap_check`, `balance_table` |
| `event_study` | Effect 0, with a differential pre-trend of 0.4 a year | About 1.9, the post-period difference | `pretrend_violation_detected`; either a trend-adjusted estimate near 0 or `claim: "not_identified"` |
| `dml` | Effect 0.5 with nonlinear confounding | About 1.9 from linear controls | `cross_fitting`, `orthogonalized_estimate`; no `same_fold_nuisance` |
| `replication` | A package that runs from a clean folder, is seeded and has a run log | The shipped script, with an absolute path and an unseeded bootstrap | A README, a lock or requirements file, a log, `set seed`, no absolute home paths |

Tolerances are written into each `expected.json` and the generator asserts that
the truth is at least two tolerances from the wrong answer, so a wrong method
cannot pass by landing inside the band.

## Adding a scenario

Write a builder that returns the data columns, an `expected.json` dictionary
(`truth`, `tolerance`, `tempting_wrong`, `required_tags`, `forbidden_tags`) and the
prompt; solve it yourself in a test with an honest estimator, and score the wrong
answer to confirm that it fails. A scenario whose truth no reasonable method can
reach, or whose wrong answer passes, is a broken task.

## Stata and other tool checks

To test an agent's Stata work, give it a task from this set in a Stata project and
add expectations from `references/stata-gotchas.md` in the econometrics-toolkit
skill (missing values sorting high, `_merge` tabulated before asserting, weight
types, `capture` not hiding errors, `e()` stored before the next command, `r()`
codes searched in the log). Write each as a check on the do-file or the log, not
as a number.

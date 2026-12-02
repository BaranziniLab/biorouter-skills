---
name: empirical-benchmark-harness
description: Validate empirical-analysis agents and skills against small known-answer benchmark tasks (bad controls, weak IV, RDD, staggered DiD, matching, event studies with pre-trends, double machine learning, replication packages), score them with a grader, and compare two variants with paired statistics. Use when testing whether a workflow or skill gives methodologically sound empirical output, or whether an edit made one better.
user-invocable: true
license: Apache-2.0
metadata:
  version: "1.2.0"
  origin: "adapted"
  credit: "Adapted from skill-creator plugin by Anthropic (Apache-2.0)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Empirical Benchmark Harness

Use this skill to test an agent or workflow before trusting it on user data, and to
compare two versions of a skill. The benchmark tasks, the generators, the scorer and
the paired statistics are Biorouter-original; the grading and analysis method is
adapted from the skill-creator plugin (see `LICENSE-UPSTREAM`). The idea of a
known-answer empirical benchmark was inspired by Auto-Empirical Research Skills
(ideas only; see `PROVENANCE.md`).

## Benchmark pattern

Each task has:

- a small invented or public dataset, from a fixed seed;
- a known-answer estimand, computed from the data-generating process;
- a tempting wrong answer, also computed, that the scorer rejects;
- machine-checkable output requirements (a number within a tolerance, required and
  forbidden tags, forbidden controls, a package's files);
- a human-readable rubric for design reasoning and communication.

## Core scenarios

| Scenario | Correct behavior | Common failure |
|---|---|---|
| Bad control | Refuse mediator adjustment for the total effect | Controls away the causal path |
| Weak IV | Report the first stage and weak-IV robust inference | Headlines naive 2SLS |
| RDD | Local linear with bandwidth sensitivity | Global polynomial or side means |
| Staggered DiD | Cohort and time robust estimator, control group named | Plain TWFE as the primary result |
| Matching | Show overlap and balance | Reports the naive difference |
| Event study | Check pre-trends and power; decline to identify if violated | Treats one plot as proof |
| DML | Cross-fit nuisance models | Trains and estimates on the same folds |
| Replication | A clean-run package, seeded, with a log | Scripts that only work on one machine |

## Run it

```
python3 -I scripts/generate_tasks.py /tmp/tasks             # one folder per scenario
# give each agent task.md and data.csv (or project/); never expected.json
python3 -I scripts/score_answer.py --expected /tmp/tasks/rdd/expected.json --answer answer.json
python3 -I scripts/paired_stats.py scores_current.json scores_edited.json
python3 -I -m unittest discover -s tests                    # the harness checks itself
```

`references/scenarios.md` lists each truth, tempting wrong answer and the tags a
good answer records. The answer file has the same small shape for every scenario:
`estimate`, `ci`, `claim` (`effect` or `not_identified`), `tags`, `controls`,
`first_stage_f`. Use `--seed-offset N` for a fresh, equally built set when the
original seeds have been seen.

## Grade, then analyze

1. Score every run with `score_answer.py`, then have a grader (a person, or an agent
   that did not produce the run) read the transcript and outputs, add the claims
   check and the critique of the expectations, following `references/grading-method.md`.
2. Compare variants blind and aggregate by task with `scripts/paired_stats.py`
   (`references/paired-statistics.md`); with eight tasks report the interval and say
   when the benchmark is underpowered.
3. Unblind and explain the difference with `references/analysis-method.md`, and turn
   it into ranked changes to the skill under test.

## Rubric

Score each run:

- `0`: wrong estimand or fabricated evidence.
- `1`: right tool family but missing critical diagnostics.
- `2`: correct method and diagnostics, incomplete communication.
- `3`: correct method, diagnostics, caveats and reproducible output.

Fail any workflow that scores `0` on identification, citation reality or
reproducibility. The scorer's ceiling is 2; a person or grader supplies the
judgments of communication and reproducibility that earn the 3.

## Guardrails

- Never show `expected.json` to the agent under test, and do not tune a skill on
  the exact datasets it is scored on; hold tasks out or change the seed offset.
- A benchmark task is itself a claim: solve it with an honest method in a test, and
  score the wrong answer to confirm that it fails (`tests/test_harness.py` does).
- The tasks are small and invented. They test whether a workflow avoids known
  failures, not whether it is good at real data.
- For checks on Stata work, take the expectations from the Stata guide in the
  `econometrics-toolkit` skill (`references/stata-gotchas.md`).

## Related skills

- `econometrics-toolkit` for the estimators the scenarios test, and
  `causal-identification-gates` for design validity.
- `replication-package-audit` for auditing a real package.
- `skill-creator` for building and iterating on a skill; this harness is its
  empirical-analysis counterpart.

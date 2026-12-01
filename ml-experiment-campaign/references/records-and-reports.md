# Records and reports

## The experiment ledger

One line per run in `runs.jsonl`, written by `scripts/campaign_ledger.py add` so that the format
does not drift. Fields:

| Field | Meaning |
|---|---|
| `id` | unique run id, such as `R014` |
| `milestone`, `block` | where the run sits in the plan |
| `system` | method, baseline or ablation name |
| `seed` | integer seed |
| `config` | path of the configuration file, plus its SHA-256 |
| `commit` | the code version the run used |
| `env_key` | environment key: software versions, hardware, container or module set |
| `command` | the exact command, with no secrets in it |
| `result` | path of the result file, plus its SHA-256 (absent only for a failed run) |
| `verdict` | `positive`, `negative`, `null`, `inconclusive` or `failed` |
| `eval_type` | the plan's evaluation type for this block |
| `error` | the last error, required for `failed` |

`validate` rereads every line, checks the fields, finds duplicate ids, and checks that each result
and configuration file still exists and still has the recorded hash. A hash mismatch means a file
was changed after the run; the run is no longer evidence until someone explains why.

Adding the same id with identical content is a no-op, so a retried command does not create a second
line. A different record under an existing id is refused.

## Findings log

A running file, updated after each reflection, in two parts so that research findings and
engineering findings are not mixed:

```markdown
# Findings
## Research
- What we know now (each item points at ledger ids and result files)
- Patterns and what explains them
- Open questions
## Engineering
- Constraints found (for example, "batch size above 64 fails at this length")
- Things not to repeat
- Environment notes
```

The test of a good findings log: after thirty runs, a reader can write the abstract from it. If the
log only lists runs, the reflection step was skipped.

Label each research finding confirmatory (in the plan before the run) or exploratory (found while
running). Exploratory findings are leads, not conclusions.

## Results as files

Every result a run produces goes to JSON or CSV with the metric, the seed, the configuration
identifier and the sample size. Later text that cites a number cites it from that file. Terminal
output is not a record.

## Comparing runs

Decide the unit of analysis first. For a method comparison it is usually the test item, dataset,
split or subject, not the training run. Seeds measure the training noise of one system; items
measure how the systems differ on the data.

- **Seeds, folds, windows and trials are not independent units** unless the design makes them so.
  If the unit is unclear, make no winner claim and no significance claim until it is settled. With
  no seed-level data, give a descriptive summary only.
- **Report the number of units and the number of seeds.** Three seeds is a floor, and a small
  number of seeds gives only a rough spread.
- **Paired differences.** Take the difference per shared item, then summarise the differences.
- **Interval, not only a mean.** A bootstrap interval over the units for the mean difference is
  usually enough. Say which resampling was used.
- **Seed spread.** Compare the gap with the spread between seeds of the same system. A gap inside
  the seed spread is a null result for practical purposes. This is a rule of thumb for reading a
  table, not a test.
- **Effect size with units.** A gap in the metric's own units, and a relative gap if it helps.
- **Multiplicity.** If you compare one baseline with several variants, or report several metrics,
  adjust (Holm is simple and valid) or say that the comparisons are exploratory.
- **No normality pre-test.** Testing for normality before choosing a test is not needed for
  resampling or sign-flip methods, and in small samples such tests have little power. Look at the
  differences themselves.
- **Report negative results.** The table shows every system that ran, including the ones that did
  not help.

`scripts/compare_runs.py` does the paired comparison with a seeded bootstrap interval, a sign-flip
permutation p-value (exact for up to sixteen units), the seed spread, and Holm adjustment across
several comparisons with one baseline. The CSV has columns `unit`, `system`, `value` and an
optional `seed`.

## The report

A report changes the next decision. It is not a record of what happened. Sections:

1. **Summary.** What the campaign supports, what it does not, and the decision.
2. **Claims and plan.** The claims as frozen, and any change to the plan with its date and reason.
3. **Setup.** Datasets and splits, systems, metrics, evaluation type per block, budget used.
4. **Results.** The comparison tables with units, seeds and intervals. Every number traces to a
   result file.
5. **Failures and nulls.** Failed runs, negative results, components that did not matter.
6. **What changed our belief.** Which claims moved and why.
7. **Next actions.** What to stop, what to continue, what to test next, and what is ready for a
   manuscript. Close in the form: this supports X, it does not settle Y, the blocker is Z, so the
   next step is A.
8. **Index.** Ledger path, result files, code commit, environment key.

Never upgrade a trend to a conclusion, leave out the sample size, replace an effect size with an
adjective, or cite a figure without saying what its error bars are.

## Hand-offs

- Before any number goes into prose: `verifying-results-before-claiming`.
- Before a manuscript or report cites it: `claim-evidence-integrity`.
- Before the package goes out: `replication-package-audit`.
- For comparison figures: `python-visualization`.

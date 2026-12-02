---
name: experimental-design-ablation-sensitivity-register
description: Keeps a register of ablation and sensitivity runs so that every claim about which part of a method or model matters rests on a recorded, comparable run. Covers writing the claim each ablation tests, removing or changing one component at a time, never repeating a run that was already tried, recording failed and unfinished runs separately from completed ones, using several datasets or conditions instead of one, fixing the seeds and the comparison rule before the run, sensitivity ranges for settings and assumptions with one-at-a-time and joint sweeps, and reporting what each run showed including null and contradictory results. Ships a register template and a worked example on invented numbers. Use when a paper or analysis claims a component matters, when planning an ablation table, when a reviewer asks which part of a pipeline is responsible for a result, or when checking whether a sensitivity analysis covered what it says.
license: Apache-2.0
tool_type: mixed
primary_tool: pydoe
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from The AI Scientist-v2 (Sakana AI)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Ablation and sensitivity register

**"Which part of this actually matters?"** -> Write each ablation as a claim before it runs, change one thing, record the run whether it worked or not, and compare it on the same terms as the baseline. The register is the evidence; a results table built from memory is not.

Boundaries. This component records and judges ablation and sensitivity runs. Planning the compute, budget and stop rules of a whole campaign of computational runs is `ml-experiment-campaign`. How fragile one estimate is to its identifying assumptions and analyst choices is `robustness-and-sensitivity-analysis`. Choosing the runs of a laboratory experiment is `doe-designs`. Running the jobs is the person's own pipeline or `remote-compute-runs`.

## Stop first: biosafety and dual use

If an ablation or sensitivity sweep would remove or alter a safeguard, or vary a sequence, protein or condition in a way that could raise the harm of a biological agent, do not plan or record it here. Use `biosecurity-dual-use-screening` and stop until it has been answered.

## The register

Keep one row per run in a plain table; `references/register-template.csv` has the columns and `references/worked-example.md` shows a filled one on invented numbers.

| Column | What it holds |
|---|---|
| run_id | A new id for every attempt, including failed ones and reruns |
| claim | The sentence this run tests, written before it runs: "removing X lowers metric M by more than the seed spread" |
| baseline_id | The baseline run it is compared with, with the same data, seeds and budget |
| change | The single component removed or setting changed, and its old and new value |
| datasets_or_conditions | Every dataset, cohort or condition used; at least three where the claim is meant to be general |
| seeds | The seed list, fixed before the run |
| comparison_rule | The metric, the paired or unpaired comparison and the decision threshold, fixed before the run |
| status | planned, running, completed, failed, abandoned |
| result | The number with its interval, or the reason there is none |
| reading | Supports, contradicts, null or unclear, in one sentence |
| notes | Deviations, bugs, anything that limits the reading |

## Rules

1. **One thing at a time.** An ablation removes or changes one component. If two change together the row says so and the claim is about the pair, not either part.
2. **Not the same run twice.** Before adding a row, search the register for the same change on the same baseline. Repeat only with a stated reason (more seeds, a bug fixed), as a new run id that points at the earlier one.
3. **A failed run is a row.** Crashes, divergences and runs stopped for budget are recorded with status failed or abandoned and their reason. They are never counted as completed, never dropped, and never read as "no effect". A claim with only failed runs is untested.
4. **More than one dataset or condition.** A single synthetic or single-cohort ablation supports a statement about that dataset only. State that limit, or run at least three distinct datasets or conditions before writing a general sentence.
5. **Fix the terms first.** Metric, seeds, comparison rule and threshold go in the row before the run. Changing them after seeing the result makes the row exploratory, and the register says so.
6. **Seeds are a distribution.** A single seed gives a point, not a difference. Report the spread across seeds for the baseline, and call an ablation an effect only if it exceeds that spread under the stated rule. Paired comparison on the same seeds and splits where the design allows.
7. **Report the nulls and the contradictions.** A component that does not matter, or an ablation that improves the metric, goes in the results with the same weight as a supporting one.

## Sensitivity runs

A sensitivity sweep asks how much the conclusion moves when a setting or an assumption moves.

- List the settings and assumptions that were chosen rather than measured: thresholds, priors, filters, normalisation, batch handling, the exclusion rule, the random split.
- Give each a plausible range with its source, or mark it "range chosen by the analyst".
- Sweep one at a time first, then pairs for those that moved the result. Use a space-filling design from `doe-designs` for many settings at once.
- Record the outcome at every point of the sweep, not only the worst and best. Say which conclusions are stable over the range and which flip, and where.
- A conclusion that flips inside a plausible range is a finding. Report it as one.

## Output

The filled register as a new file, a table of ablations in the order of their claims with the baseline, the change, the result with its interval and the reading, a list of failed and abandoned runs with reasons, and a short paragraph of what the evidence supports, does not support and leaves open.

## Sources

Written for Biorouter. The practice of tracking which ablations are done and which failed, and of testing more than one dataset, was suggested by the ablation stage of The AI Scientist-v2 by Sakana AI (Yamada et al., arXiv:2504.08066), read only for ideas; its licence restricts use, so no text or code was taken. See `PROVENANCE.md`.

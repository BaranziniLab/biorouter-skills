# Benchmarks and ablations that cannot fool you

Use this guide before running a benchmark, an ablation, a hyperparameter sweep or a method comparison, and again
before quoting any score. In this kind of work a crash is the lesser danger. The worse failure is a result that looks
impressive and is wrong, so treat every score as unproven until the checks below have run. For the statistics of comparing two
scores, see `comparing-runs.md`. For cosine similarities between embeddings, see `embedding-anisotropy-check.md`.

## 1. Build the harness before the methods

- Build a single evaluation entry point that holds the ground truth, the metric and the split definitions. Experiment
  scripts call it, and none of them calculates a metric on its own, and each algorithm lives in one module that every experiment imports.
- Pin the metric convention in that one place: data range, averaging order (per unit then across units, or pooled),
  and the handling of ties and missing values. When a published convention differs from yours, report both, labelled.
- Write numbers to a results file and commit it before quoting them in prose. A figure typed from memory of a
  console is how a 0.81 becomes 0.84 in a draft.

## 2. Null models and a positive control, first

Before any candidate method, score:

1. A constant output (the majority class, the training mean).
2. An untrained or randomly initialised model.
3. A copy of the input where the task allows one (for denoising, restoration or sequence editing).
4. A label-shuffled run: train on shuffled labels and score on the real held-out labels.

If a null model scores well, the harness is broken: freeze every conclusion and fix the harness before doing
anything further. Also keep one positive control, a signal you planted that the pipeline must detect, such as a feature that
carries the label by construction. When the positive control stops being detected, apply the same freeze.

## 3. Reproduce before you compete

Before trusting your own pipeline, get at least one published baseline number to come out the same. If it will not,
the recipe still has a hidden layer (optimiser, loss, metric convention, preprocessing, a forward operator, the exact split),
so keep investigating until you find it. Never report an improvement over a baseline you could not reproduce.

## 4. Keep calibration and evaluation apart

- Divide the data by the unit that is independent (patient, donor, site, plate, time period), never by file. Flag group leakage
  whenever records of one entity appear on both sides of a split. The leakage checklist in `SKILL.md` applies here.
- All tuning (hyperparameters, thresholds, early stopping, model selection, prompt wording) reads calibration data
  only. Set a budget for how often the held-out split may be read, log each read, and reserve one last untouched split for
  the headline number, which is computed a single time.
- When a protocol offers a choice of tuning order, tune the settings that move the score most first (learning rate,
  model size, regularisation) and the fine settings last, with one change at a time, so an improvement can be
  attributed. An ablation changes one component and keeps everything else, including the seeds, fixed.

## 5. Gates for an experiment loop

When an agent or a script proposes and runs many experiments in a loop, put an explicit gate between a result and
the record of what is best so far:

- A run enters the candidate list only when it finished, its score was computed by the harness, and its own
  integrity checks passed (no leakage flag, no failed null model). Mark every other run as rejected with its reason,
  and keep it in the log.
- Choose what to submit from the accepted candidates by the pinned calibration score, with a stated tie-break
  (the simpler model, then the earlier run). Do not let a language model's judgement of "the most promising run"
  override the score without recording why.
- Keep per-branch bests as well as the global best. A branch that is still improving can be worth continuing even
  when another branch is ahead today.
- When no candidate is accepted, say so and report the baseline. An empty list is a result.

## 6. Seeds and variance

One run of a stochastic method is one draw. Before a claim rests on a gain:

- Re-run the leading candidate and the baseline under several seeds (at least 5 where each run is cheap, 3 where it
  is not, and say that 3 is thin), changing every source of randomness together: initialisation, data order,
  augmentation, dropout, and the split itself when the protocol resamples it.
- Report the mean and the spread across seeds, and compare the two methods seed by seed as a paired difference
  (`comparing-runs.md`). Aggregate the signed differences and take their absolute value afterwards. Averaging the
  absolute differences is biased upward, most when the true gap is small relative to its noise.
- Re-score the chosen configuration on the final untouched split, once.

## 7. Reading a flat sweep

A sweep that comes back flat does not show that the parameter is inert. Look at how the loss terms balance: a flat
response typically means all the tested values fell on the same side of the point where the terms balance, so one term dominated throughout. Widen the
range by orders of magnitude, or log each loss term's gradient size, before calling a setting unimportant.

## 8. Test the guards by breaking them

Before any guard, assertion or check you add is trusted, feed it a deliberately broken input and confirm that it
fails, and that the reason it gives is the true one. Plant a leak and confirm the leakage check fires. Return a constant and confirm the
null-model gate fires. A check that has never failed has never been shown to work.

When a failure turns up in the middle of a campaign, turn it into a permanent check, so each round leaves the harness more resistant to mistakes.

## Before you report

- [ ] The null models, the label-shuffled run and the positive control behave as expected on the current harness.
- [ ] One published baseline number was reproduced, or the report says it was not.
- [ ] Splits are on the independent unit, and tuning never read held-out data.
- [ ] The headline number comes from the final untouched split, read once.
- [ ] The gain is a paired difference with an interval across seeds or units, and the interval is shown.
- [ ] Numbers in the text match the committed results file.

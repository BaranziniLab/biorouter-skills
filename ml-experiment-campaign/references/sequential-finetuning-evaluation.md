# Sequential and continual fine-tuning evaluation

Use this when a model is trained in stages, on tasks or data that arrive one after another, and the
question is what it keeps, what it gains and what it loses. A single final score hides all three.

## The accuracy matrix

Fix the stages `1..T` and a held-out test set for every task before training. After each stage `i`,
evaluate on every task `j` and store `R[i][j]`. The matrix is the primary result. Everything below
is read from it.

Also keep:

- `b[j]`: the score on task `j` of the model before any of the stages (or of a reference model
  that never trained on it). It is the floor for transfer.
- `solo[j]`: the score on task `j` of a model trained on that task alone with the same budget,
  when you can afford it. It is the ceiling for plasticity.

## Metrics

With `T` stages:

- **Final average**: the mean over tasks of `R[T][j]`.
- **Forgetting** of task `j`: the best score `R[l][j]` seen at any earlier stage `l < T` minus
  `R[T][j]`. Average over the tasks before the last.
- **Backward transfer**: the mean over `j < T` of `R[T][j] - R[j][j]`. Negative means forgetting;
  positive means later stages helped earlier tasks.
- **Forward transfer**: the mean over `j > 1` of `R[j-1][j] - b[j]`, the benefit to a task from
  training that has not yet seen it. It needs `b`.
- **Plasticity**: `R[j][j]` against `solo[j]`: how much new learning the method gives up to keep old
  skills.

`scripts/sequential_metrics.py` reads a matrix from JSON and prints these. The definitions follow
Lopez-Paz and Ranzato (2017) for backward and forward transfer and Chaudhry and colleagues (2018)
for forgetting.

## Design rules

1. **Report the order.** Task order changes the result. Run several orders (at least three where
   the budget allows, chosen before seeing results) and report the spread over orders along with the
   spread over seeds.
2. **Match budgets.** Each method gets the same number of training steps per stage, the same tuning
   trials, and the same memory or replay allowance. A method with a larger replay buffer is a
   different comparison.
3. **Tune on held-out data.** Choose hyperparameters on a tuning split built from earlier stages
   and, if needed, one extra task, not on the final evaluation tasks.
4. **Include the trivial methods.** Sequential fine-tuning with nothing added is the lower
   reference; joint training on all tasks together is the upper reference. A method that sits
   between them is judged by how much of that gap it closes.
5. **Check general capability.** After each stage, also run a small fixed set of general tasks the
   stages do not target, so a drop outside the task list is not missed.
6. **Look at calibration and refusals** for language or clinical models, where a model may keep its
   accuracy and lose its calibration or its safety behaviour.
7. **Contamination.** Confirm that no later-stage data contains test items of an earlier task.
8. **Say what was frozen.** Which layers, adapters or heads were trained at each stage.

## Figures

Hand the matrix to `python-visualization`. Two displays carry most of the information: the matrix
as a heat map (rows are stages, columns are tasks), and one line per method showing a task's score
across stages with the starting model drawn as a dashed reference line. Show seed or order spread
as bands, and say what the bands are.

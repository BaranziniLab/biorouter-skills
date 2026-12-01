# Ablations and sweeps

## Ablations

An ablation is a question put to the method, so write the answer you expect before running it.

For each ablation record:

- **What changes.** One thing: remove a module, replace it with a simpler one, fix a learned part.
- **What it tests.** The reviewer's question it answers.
- **Predicted outcome.** What you expect if the component matters (a drop on which metric, by about
  how much, on which subset) and what you expect if it does not. Write this before the run.
- **Priority.** Must-run or nice-to-have.

Order ablations so the first runs give the most information. Config-only changes go before changes
that need code. Component removals and replacements go before hyperparameter sensitivity. Do not
add an ablation of a component that is identical to the baseline; it is a no-op.

Design rules that decide whether an ablation can be believed:

1. **Interaction ablations.** If two components may depend on each other, run each alone, both, and
   neither. Removing one at a time cannot show that they only work together.
2. **Matched tuning budget.** The ablated variant and the full method get the same number of tuning
   trials, with the same search space where it applies. A variant tuned less looks worse for that
   reason alone.
3. **Parameter and compute confounds.** Removing a module changes the parameter count and the
   compute. Add a control that matches them (a same-size module with no special structure) before
   saying the structure helps.
4. **Seeds so the gap can be read.** Run enough seeds that you can tell whether a gap is larger than
   the spread between seeds of the same system. Three is a floor. See `records-and-reports.md`.
5. **Paired on shared items.** Compare systems item by item on the same test items and splits, and
   analyse the paired differences. An unpaired comparison throws away the pairing.
6. **Record the null.** An ablation that changes nothing goes into the report with its number. It
   says the component may not be needed, and it saves the next person the run.

Skip ablations that look useful but cannot change anyone's belief.

## Sweeps

A sweep tunes a method or picks between configurations. It is where most accidental self-deception
happens, so it has its own rules.

1. **Baseline first.** Run and log the baseline configuration before sweeping, with the same budget
   you give the sweep.
2. **Log every attempt.** Every configuration tried gets a ledger line, including the ones that
   crashed and the ones you did not like. The number of attempts is part of the result.
3. **Resumable state.** The sweep writes its own state (what was tried, what is queued, the random
   seed of the search). A restart continues; it does not start over or repeat attempts.
4. **Constraint violators never win.** A configuration that breaks a stated limit (memory, latency,
   parameter count, a fairness or safety constraint) is out, whatever its score.
5. **Held-out tuning only.** Choose on a tuning split. Use the test split once for the final
   configuration. If the test split was used to choose, say so and treat the number as tuned.
6. **Same budget for every method being compared.** If the baseline got ten trials and the method
   got a hundred, the comparison measures the budget.
7. **Say how many looks.** Report the number of configurations tried and the best and median scores
   on the tuning split. A best-of-hundred is not the expected performance of a configuration.
8. **Large grids** (ten or more runs, seed repeats, dependent phases) go through a queue with
   retries on out-of-memory failure, saved state, and no job started twice. Use the cluster's job
   arrays through `ucsf-hpc` instead of a hand-written loop where you can.

For evaluator-driven search over an artifact (prompts, analyses, designs), use `arbor-optimization`.
For power and sample size, use `experimental-design`.

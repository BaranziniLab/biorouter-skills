# Plan and claims

Write the plan before any run. A plan is a map from claims to evidence to run order. It is not a
wish list of benchmarks. Save it as a file in the project and commit it before the first run, so
that the order of events is visible later.

## 1. Freeze the claims

- **Main claim.** The mechanism-level statement the campaign exists to test.
- **Supporting claim.** Optional, and only if it directly strengthens the main one. Two claims is
  the ceiling. A third claim means a second campaign.
- **Anti-claim.** The explanation you must rule out. Typical anti-claims: the gain comes from more
  parameters, from more compute, from a larger tuning budget, from a better random seed, from
  leakage in the split, or from a component that is decoration.
- **Minimum convincing evidence.** For each claim, what result would persuade a sceptical reader.
  Name the dataset, the comparison, the metric and the size of the gap that counts.
- **Failure interpretation.** For each claim, what a negative result would mean. Write it now.
  Deciding what a failure means after seeing it invites the reading that suits you.

Mark which claims are confirmatory (stated here, before running) and which results will be
exploratory (found along the way). Reports keep the two apart.

## 2. Claim map

| Claim | Why it matters | Minimum convincing evidence | If it fails | Blocks |
|---|---|---|---|---|
| C1 | one sentence | dataset, comparison, metric, gap | what it would mean | B1, B2, B4 |

## 3. Experiment blocks

Five kinds cover most campaigns. Delete the ones you do not need and say why.

1. **Anchor.** Does the method solve the problem it was built for, against the strongest baseline?
2. **Novelty isolation.** Does the new part itself matter, with everything else held fixed?
3. **Deletion study.** Can a simpler version do the same? Remove the new part, or compare with a
   tempting extra component you chose to leave out.
4. **Necessity check.** If a large or modern component is central, compare it with the strongest
   plausible simpler alternative. If it is not central, say so and skip the block.
5. **Failure analysis.** What does the method still get wrong? Look at errors by subgroup, by
   input type and by size, and look at a sample by eye.

For each kept block write: the claim it tests, why it exists, the dataset and split, the compared
systems (strongest baselines, ablations and variants only), the decisive metric first, setup
details (frozen and trainable parts, hyperparameters, budget, seeds), the success criterion, the
failure interpretation, and its priority.

Prefer a short list of strong baselines to a long list of weak ones. If a stronger baseline exists,
use it in place of padding.

## 4. Must-run and nice-to-have

Mark every block. Must-run blocks are the ones the claims cannot stand without. Everything else is
nice-to-have and starts only after the must-run blocks have finished. If the budget is tight, cut
nice-to-have blocks first and say which ones were cut.

## 5. Evaluation type and claim ceiling

Each block declares one evaluation type. The type caps what the block can support.

| Type | What it means | Claim ceiling |
|---|---|---|
| `real_gt` | the dataset's own labels or measurements, scored by its official script when one exists | full performance claims |
| `synthetic_proxy` | a reference built by a model or a rule | "agrees with the proxy" only |
| `self_supervised_proxy` | no ground truth by design | relative improvement only |
| `simulation_only` | a simulated environment | "in simulation" |
| `human_eval` | human judges | subject to agreement statistics |

A proxy is allowed when it is labelled. Using another model's output as the ground truth for a
performance claim is not allowed. If scores are normalised, normalise across all methods and report
the raw scores beside the normalised ones.

## 6. Milestones

| Milestone | Goal | Gate to continue |
|---|---|---|
| M0 sanity | Data pipeline, metric correctness, one quick overfit or toy split | the metric on a trivial case is what it should be; the run finishes and writes its results |
| M1 baseline | Reproduce the strongest baseline within a stated tolerance of its published or previously measured number | inside the tolerance; if not, stop and find out why before anything else |
| M2 main | Run the method on the primary setting | results written, seeds recorded, no failed runs hidden |
| M3 ablations | The decisive ablations for novelty, deletion and necessity | each ablation has a predicted outcome (see `ablations-and-sweeps.md`) |

State the tolerance for M1 in the plan, in the unit of the metric. "Close to the paper" is not a
tolerance. If the baseline cannot be reproduced, the campaign has not started: every later
comparison depends on it.

## 7. GPU-hour budget

Estimate GPU-hours per block from a measured M0 step time, not from memory. Write the total for
must-run blocks, the total for everything, and the cap the person has agreed. Flag any run that
passes twice its estimate and ask before letting it continue. Report spend against the plan at
every milestone.

## 8. Plan file layout

```markdown
# Experiment plan
Problem: ...        Method thesis (one sentence): ...        Date: ...

## Claim map            (table above)
## Blocks               (one subsection per block, fields in section 3)
## Run order            (milestone table with gates, cost and risk)
## Budget               (GPU-hours: must-run, total, cap; data preparation; biggest bottleneck)
## Risks and mitigations
## Checklist
- [ ] Every main table is covered by a block
- [ ] The anti-claim has a block that can refute it
- [ ] Each block names its evaluation type and ground truth source
- [ ] Must-run and nice-to-have are separated
- [ ] Baseline tolerance is stated
```

`scripts/plan_check.py` checks the same points on a JSON copy of the plan (see
`examples/plan.json`): at most two claims, an anti-claim, evidence and failure reading for each
claim, blocks that name a claim, a type, a success criterion and a failure interpretation, the four
milestones in order with a stated tolerance for M1, and a budget the must-run blocks fit inside.
It checks that the plan is complete, not that it is a good plan.

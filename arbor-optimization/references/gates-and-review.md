# Gates, scoring and review

## The held-out gate

A candidate becomes the best only when its held-out score beats the current best by more than the margin. The margin is the larger of the measured noise floor and the agreed minimum gain. The gate is a statement about one commit, so it scores the exact hash recorded on the node, in a fresh worktree, with the evaluator from the pinned copy. Run `check-evaluator` and `check-changes` for that commit before it; `merge` refuses a commit with no passing `check-changes` record. The margin is never zero: `min_gain` must be positive. If the evaluator or a protected path changed, stop.

A node is gated once. A rejected candidate is not scored again with a new number, because retrying until a score clears the margin selects on noise; `merge` refuses a second gate on the same node. The run also records every commit the gate has scored, the baseline included, and both `set-evidence` and `merge` refuse a commit already scored, so the same code cannot be re-gated through a new node. Record why it failed and gate a new candidate (a new node and commit).

Do not read the gate as a significance test. It is a noise-aware margin on a single set. Repeated queries make the set selection data, so each is counted, a separate final assessment is recorded once on data no query touched, and the report says how many queries were made. When no untouched set exists, the report says the result was selected by repeated gate feedback.

You see the score when you run the gate. Do not use it to steer ideas: write hypotheses from the pass or reject and the development evidence, keep gate numbers out of executor briefs, hypotheses and insights, and show them in the final report.

## Calibrated subjective scoring

Some scores are judgements: the clarity of an abstract, the elegance of a design, whether a figure persuades. A judgement is gradable if the taste is written down and the scale is anchored.

1. **Named, weighted axes.** Two to seven axes, each with a weight, the weights summing to one. A single holistic number with no axes does not count.
2. **Anchors before scoring.** Score three known-good and three known-bad examples on the same axes first, told which is which. The anchors are pre-existing files a person chose, not examples the executor found or made. If a bad example scores at or above a good one, the rubric is broken; fix it before trusting any score. With no anchors, the score carries the label "calibration: none".
3. **A gap note.** Say which anchor the candidate sits closest to on which axes, and why. A bare number is not enough.
4. **Hard checks come first.** Any machine-checkable requirement (a figure must exist, a file must compile, a count must match) caps the score regardless of the composite.

Calibration narrows the variance of a judge. It does not make the judgement checkable.

## The acceptance rule

Classify every stop or accept condition as one of two kinds.

- **Execution facts.** A script could answer them with the same answer: the command exited cleanly, the job finished, the budget counter hit its limit, the score parsed, the reviewer was invoked. You may judge these yourself, and should prefer an exit code or a file check to a belief.
- **Verdicts of merit.** The result is better, the claim holds, the design is ready, the idea is new, the review is satisfied, or a score above a threshold that you assigned. A loop must not make these about itself.

A merit verdict that ends the search needs a review of the best commit by a different model family or by the person. The reviewer gets paths and the task, not your summary or a story of what changed, and its raw response is saved before you parse it. The record names the model that ran and the session id.

Several reviews by one model family are one opinion with error bars. Agreement among them is shared blind spots, not a majority. If no different family is available at the chat's privacy tier, run a same-family reviewer, label it "same-family, provisional", and end the search only with the person's recorded agreement. `conclude` in the script enforces this. A subagent that is available but would need data to leave the tier is not available.

For compound conditions ("score of at least 6 and the verdict says ready"), split them. The counter and the exit code are yours. The score and the verdict belong to the reviewer.

## What a reviewer is asked

Ask for the severity of each finding by demonstrated consequence, a separate list of untested risks, and an explicit "no material defect" statement with the residual risks when that is the verdict. Ask it to check numbers against raw outputs, not against the summary. A passing review is a second opinion from a differently built reader. It does not prove the result is correct, general or publishable.

## Independent, then cross-critique

When two or three reviewers or planners disagree, show each the others' output after each has written its own, and ask for a short critique from its own standpoint. Record where they disagree. Agreement between passes of one family is not corroboration, and a majority vote is not a method here.

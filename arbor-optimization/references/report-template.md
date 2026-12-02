# Final report

Write this when the search ends: a limit reached, the frontier exhausted, progress stalled past triage, or the person asked to stop. It is an account of what happened, with the audit trail, not a victory lap. Keep the findings short and grounded in the tree.

```markdown
# Search report: [objective]

## Result
- Best artifact: [branch name] at commit [full hash]. Check it out with `git checkout [branch]`.
- Gate score of the best against the baseline, the margin used and the noise floor.
- Final assessment: [score and the set it used, or "no untouched set; the result was selected by repeated gate feedback"].
- Number of gate queries made.
- Review: who reviewed the best commit, their model family relative to the producer, the verdict and the residual risks. Say "provisional" for a same-family review.
- One line on the change that won.

## What was tried
The `status` tree: every direction, which were pruned, which passed the gate.

## How understanding changed
Two to four bullets: which early nodes tested broad mechanisms, what they confirmed or ruled out, and how that shaped the later hypotheses and the final design.

## Development against held-out
- Nodes that improved on the development evaluator: [n].
- Nodes that passed the gate: [n].
- The gap, and what rejecting the high-dev candidates showed.
- Whether the gate set was reused for selection, and what that implies.

## Limits and risks
Evaluator checks done and their numbers (noise floor, headroom, wiring probe, recomputed headline). Anything not checked. Files outside the artifact that the best candidate changes. Outbound calls the artifact makes. Drift log entries.

## Budget
Cycles, time and spend used against the limits. Worktrees created and whether they were removed.

## Open directions
What more budget would buy, and any direction that needed a new formulation rather than refinement. Flag these for the person.
```

Leave the best commit on a named branch and tell the person how to inspect it. Do not push and do not merge into the main line without their confirmation of the full diff.

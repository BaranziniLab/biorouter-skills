# Overfitting signs and stall triage

## Signs that a gain is not real

- **Dev up, gate flat.** The change fits what the development evaluator rewards. This is the usual signature of overfitting to the development set. Prune it with that reason.
- **High-dev candidate not the best at the gate.** Rank by gate result, never by development score.
- **A gain in cases the executor read.** Compare the gain on cases the executor saw with the gain on cases it did not.
- **A jump larger than the change explains.** If a model grades the output, the likeliest cause is the judge rewarding a surface pattern. Read a handful of outputs by hand and note the concern with the result.
- **A gain you cannot trace.** If you cannot point to the behaviour that moved (a different rate of the mechanism firing, specific cases that flipped), the gain is as likely noise or a measurement artifact as an improvement.
- **Train down, held-out up** at low repeat counts is usually noise. Keep the change only if it repeats.
- **Selection from regression to the mean.** A development set chosen from the worst baseline cases will "improve" on rerun by chance.

On a tie, prefer the later, simpler change. If a change regressed on development too, revert it before stacking another.

## When the loop stalls

Two or three cycles in a row with no gate result outside the noise band, despite changes that should have helped, mean you are probably tuning the wrong thing. Stop adding content and spend one cycle sorting the remaining failures by root cause, reading each far enough to tell.

| Bucket | The tell | What to do instead of another content cycle |
|---|---|---|
| Artifact gap | The model lacked a fact or capability the change can supply | Keep going; this is the search's home ground |
| Grader disagreement | The output looks right and is marked wrong, or the prompt and rubric ask for different things | Fix the grader, re-grade every variant from stored outputs, compare old and new grades. If the ranking flipped or the lead collapsed, earlier cycles tuned the wrong signal: show the table and propose a restart from the baseline |
| Harness or infrastructure | The case failed before a scorable output (timeout, rate limit, environment) | Fix the harness; leave these out of the denominator until it is fixed |
| Structural | The content exists but the model did not reach it, the same finding recurs, or one dimension underperforms whatever you try | Reorganise instead of adding more |
| Variance | Flips between identical-code runs are as large as the cycle-to-cycle change | You are at the noise floor on this lever. Report the best so far and offer more repeats or a different target |

A failure that fits none of them is a signal that the artifact may not be the bottleneck for that slice. Offer to change the target.

If a long tail of small gaps each costs one or two cases and none has coverage, one breadth cycle that drafts minimal coverage for each in parallel may beat serial attempts. It deliberately breaks one change per round, so say that you did it.

## Other traps

- Stopping at a stall rule you invented mid-run. Fix stall rules before the first cycle.
- Scoring a refusal, a harness-killed attempt and a capability miss as the same zero. Record the failure class per attempt and report them apart.
- Letting the platform shift mid-run (a changed default, a different model alias). Pin the runner and its dependencies, and check the semantics you rely on from run artifacts.
- Growing the artifact with advice that has no operational content. Cut platitudes before applying a change.
- Reporting a score before every case landed.

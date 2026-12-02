# Budget, check-ins and resuming

This skill takes the two-loop shape of the Orchestra autoresearch skill and replaces its "never stop" rule with a budget the person agreed and checkpoints the person answers.

## Two loops

- **Inner loop.** Fast, measured cycles: pick a hypothesis, write the protocol, run it, record the evidence. This is the observe, ideate, select, dispatch, backpropagate and decide cycle in `search-loop.md`.
- **Outer loop.** Every five to ten cycles, when a pattern shows, or when progress stalls, step back. Read all results since the last reflection, group them by kind of change, ask why each group worked or failed, and rewrite the findings file. Then choose a direction.

The outer loop picks one of four directions.

- **Deepen.** A supported result raises a follow-up. Write sub-hypotheses under it.
- **Broaden.** The result is solid and adjacent questions are untested. Add new roots.
- **Pivot.** A core assumption failed, or something more interesting appeared. Open a pivot checkpoint first.
- **Conclude.** At least one hypothesis is strongly supported, or a coherent set of negative results stands, the ablations are done, and the findings read like the backbone of an abstract. Open a conclude checkpoint first.

A coherent negative result is a valid ending: "X does not help, because Y" is worth recording.

## Before the first tick

Agree and record, in the setup gate:

- the limits on cycles, wall-clock time, spend and compute, from one measured evaluation,
- the stop conditions you will honour besides the limits (frontier empty, stall past triage, a person's stop),
- the check-in interval,
- who answers, and how quickly a reply is expected.

If the person has not agreed, you do not start. A request to "keep going until it works" is not a budget; ask for the numbers.

## Check-ins and checkpoints

At each check-in report: cycles used of the limit, spend, the best line and its gate result, what was pruned and why, the lessons added to the findings file, and the next two hypotheses. Then wait. Record the reply with `resolve` only when the person has written it in the chat.

Three checkpoints apply at any time.

- **Pivot.** Say what the evidence shows, why the direction is exhausted and what the new formulation would be.
- **Conclude.** Say what you recommend as the final artifact, the gate and final-assessment results, the open risks and the review status.
- **Budget change.** Say what more would buy, from the measured rate of progress and the cost per cycle, and what you would drop instead.

None of these is cleared by the schedule or by a timer.

## Waiting and schedules

A long evaluator run is a wait, not a decision. If the person agreed to scheduled ticks in the setup gate, a tick resumes from the files, checks the limits, and carries on with the work in progress. A tick never opens a new phase past a checkpoint, never restarts a verdict on a clock, and never extends a limit. Without that agreement, do not schedule anything.

## The findings file

`assets/findings.template.md` is the coordinator's memory next to the tree. Keep it outside the repository. After every outer loop update:

- what is known so far, in a paragraph a reader could turn into an abstract,
- the patterns that explain the results,
- the **lessons and constraints**: specific things not to repeat ("weight decay above 0.1 diverges at this scale", "the baseline reproduces only with batch size 64"),
- the open questions,
- the drift log.

A quality test: after thirty experiments, a person reading the file should be able to write an abstract. If they cannot, the outer loop is logging, not synthesising.

## Resume

After an interruption, a context reset or a new session, do not rely on memory.

1. Read the findings file.
2. Run `validate`. Exit 4 means the evaluator changed: stop and ask.
3. Run `observe` and `status`. Read the open checkpoint if there is one and ask the person.
4. List the worktrees and branches and match them to node commits. A node marked `running` with no matching worktree is re-queued, not assumed finished.
5. Continue from what the files show. If the files and the chat disagree, trust the files and tell the person.

Write state after every cycle, not at the end.

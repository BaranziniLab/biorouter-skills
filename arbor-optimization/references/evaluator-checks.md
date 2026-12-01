# Checking the evaluator before the search

A search on a broken measurement is worse than none: it improves an artifact of the harness and reports a win. Do these checks before cycle 1, show the results to the person, and record them. They apply the held-out and noise-floor habits from eval-hillclimb in the Anthropic skills repository to the development evaluator of this search.

## 1. Can it see the win you want?

From the baseline at the repeat count you will actually use, put three numbers in front of the person:

- **Noise floor.** Repeat the unchanged baseline at least three times (more if cheap) and run `noise`. The floor becomes the margin on held-out gate scores, so repeat the held-out evaluator and pass `"evaluator": "held_out"`; the baseline is unchanged, so these runs teach nothing about candidates, but report how many there were. If the held-out set is too costly to repeat, repeat the development evaluator, pass `"evaluator": "dev"` with a `gate_scale` of at least 1 that covers the held-out set being smaller or noisier, and say in the report how you chose it. Repeats with no spread at all give a floor of 0: check that the evaluator is not coarse or deterministic, and set `min_gain` from the metric's resolution. For a pass rate over n cases and R repeats, a rough floor is about one over the square root of n times R: 25 cases at 2 repeats is near plus or minus 14 points, 100 at 2 is near 7.
- **Headroom.** The ceiling minus the baseline, in the metric's direction.
- **Smallest gain worth acting on.** The person's number, not yours.

If the floor is larger than the headroom or the smallest worthwhile gain, say so plainly. Offer, cheapest first: more repeats, more cases, a paired design, a finer-grained metric, or trimming to the cases that discriminate for steering (with a full-set confirmation at the gate). Do not start a search that cannot show the answer.

## 2. Is the mechanism wired?

Whatever the score depends on (a tool the agent should call, a memory it should write, a file it should read) needs a one-off probe that it takes effect end to end. Disable it and see the score drop, or write a value and read it back by the path the evaluator uses. If a subagent is involved, confirm the knob you will change reaches it and that traces show its turns.

## 3. Recompute the headline from raw rows

Do not trust an aggregate field. Recompute the number you will report from the per-case results, on the baseline, and check the sum-versus-mean and per-repeat-versus-per-case mixups. A result that looks too good is a measurement bug until a hand check says otherwise.

## 4. Spot-check the grading

For a handful of the lowest-scoring baseline cases, read the output, the grader's reasoning and the expected value. Is the grader fair? Is the ground truth right? Classify every zero as a harness error or a genuine failure and take harness errors out of the scored denominator. Confirm each grader reads the artifact the candidate really writes and that nothing outside the fixture (repository state, seeded files, the clock) can flip it. A grader that escapes its fixture measures the environment.

## 5. What served the requests

Read the model identity from the response, not from your configuration; a silent substitution invalidates every comparison. Confirm retries back off with jitter, are counted, and that a case that passed only on retry is scored as such unless the person decides otherwise.

## 6. Build variance

If the artifact you tune builds something stochastic that the evaluator then scores (a generated index, a synthesised corpus, a trained model), repeats over one build measure only the scoring noise. Rebuild the unchanged baseline two or three times and score each. If the spread across rebuilds is larger than a plausible one-change effect, build several times per candidate and compare pooled results, or move the change closer to the score.

## 7. Split and ground truth

The split between development and held-out data is drawn at random, stratified by the main case tag, never by baseline score. Hand-picking the worst cases for development guarantees regression to the mean and fixes aimed at the tail. At baseline, check that the two sets score alike within noise; if not, redraw before cycle 1. Fix the split once.

Keep answers, labels and scoring keys out of everything a generating executor can read: its prompt, its tool results, its files, its worktree, its container. Say so structurally, by where the files live. An instruction not to look is not a defence. If the evaluator comes from a public benchmark and the executor has web access, the answers are reachable through the network; screen passing runs for fetches of the benchmark or its solutions and treat such a pass as invalid.

## 8. Record the fingerprint

Record the project commit, the lockfile hash, any local patches, disabled tools and the model identity with the baseline. If the fingerprint changes later, re-measure the baseline or score a no-change control beside the candidate and gate against the control.

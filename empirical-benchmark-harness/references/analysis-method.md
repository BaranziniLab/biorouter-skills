# Comparison and analysis method

Adapted for Biorouter from the comparator and analyzer agents of the skill-creator
plugin in anthropics/claude-plugins-official (Apache-2.0,
`plugins/skill-creator/skills/skill-creator/agents/` and its benchmark aggregation
script at commit 0fbfda5; see `LICENSE-UPSTREAM`). The two-step shape (blind
comparison, then unblinded analysis) is kept; the wording, the paired statistics
and the econometric examples are Biorouter's.

Use this to compare two variants (the current skill and an edited one, two
prompts, two models) on the same tasks, and then to learn why one won.

## Step 1: run and score blind

Run both variants on every task under the same conditions (same model, same
tools, same seed where the harness has one, same time limit), several runs per
task if the agent is stochastic. Score each run with `scripts/score_answer.py`
and a grader. The grader sees only the outputs, labelled A and B in random order,
so a variant's name cannot colour a judgment.

## Step 2: paired statistics

Aggregate by task, not by run, and compare variants on the same tasks with
`scripts/paired_stats.py` (see `paired-statistics.md`). Report the mean paired
difference with its interval and the sign test, not only the two means: with a
benchmark of eight tasks, a difference of half a rubric point can be noise.

## Step 3: unblind and analyze

Only after the scores are fixed, read both skills (or prompts) and both
transcripts to explain the difference:

1. What did the winner's instructions make it do that the loser's did not? Quote.
2. What held the loser back: an ambiguous instruction, a missing script, a gap in
   edge cases, a tempting shortcut the text never ruled out?
3. Instruction following, per run: did the agent follow the skill's explicit
   steps, use its scripts, add unnecessary steps? Score 1 to 10 and list issues.
4. Turn the answers into suggestions, each with a priority, a category
   (instructions, tools, examples, error handling, structure) and the change in
   outcome you expect, ordered by impact on the result.
5. Write the pattern you saw across runs (a systematic failure) separately from
   the one-off noise.

## Benchmark summary

For each variant: pass rate and rubric mean with spread across runs, cost (time
and tokens), and the paired comparison. Flag expectations that always pass, always
fail, or have high variance: the first kind add no information, the second may be
a broken check, the third may be a flaky task. Treat an analyst note that "the
skill helped" as a claim until the paired interval excludes zero.

## Keep it honest

A benchmark that the skill's own examples were tuned on measures memorization.
Hold some tasks out, regenerate datasets from new seeds (`generate_tasks.py
--seed-offset N` shifts every seed; the default 0 gives the fixed set), and never
show `expected.json` to the agent under test.

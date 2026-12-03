---
name: requesting-red-team-review
description: "Use after completing an analysis or before reporting a finding, to have a skeptical reviewer attack the conclusion before you believe it"
license: Apache-2.0 AND MIT
user-invocable: true
metadata:
  version: "1.1.1"
  origin: "adapted"
  upstream: "K-Dense-AI/science-superpowers/skills/requesting-red-team-review@0374bdf82c2372bdf1667e3c762146c3a29215f5"
  credit: "Adapted from science-superpowers by K-Dense, Inc. (MIT) and 1 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from K-Dense-AI/science-superpowers (skills/requesting-red-team-review, commit 0374bdf82c23), MIT. Changes: dispatcher and subagent-orchestration skills dropped; references to them and Claude Code tool names replaced with Biorouter equivalents. See LICENSE-UPSTREAM. -->
<!-- 1.1.0 additions adapted from wanshuiyin/Auto-claude-code-research-in-sleep (skills/experiment-audit and skills/result-to-claim, commit da5ccc2a6bdf), MIT; the fallacy reference and the argument-strength note are original wording, with ideas from Imbad0202/academic-research-skills-codex (CC BY-NC 4.0, no text taken) and Toulmin's model of argument. See LICENSE-UPSTREAM and PROVENANCE.md. -->

# Requesting Red-Team Review

Dispatch a reviewer subagent whose explicit job is to find why your conclusion is wrong — before you believe it or report it. The reviewer gets precisely crafted context for evaluation, never your session's history. This keeps it focused on the work product and your reasoning, not on agreeing with you, and preserves your own context.

**Core principle:** Try hardest to break a finding when it's most likely to be right. A result that survives a genuine attack is worth reporting; one that hasn't been attacked isn't.

## When to Request Review

**Mandatory:**
- After each analysis step of executing-analysis whose result matters (a fresh subagent plays the rigor reviewer per step)
- After completing the full analysis, before writing it up
- Before claiming any confirmatory finding

**Especially valuable:**
- When the result is surprising, important, or convenient
- When performance is suspiciously good (possible leakage)
- After resolving an anomaly

## How to Request

**1. Get the git SHAs that bound the work:**
```bash
BASE_SHA=$(git rev-parse HEAD~N)   # before the analysis
HEAD_SHA=$(git rev-parse HEAD)
```

**2. Dispatch the reviewer subagent** with Biorouter's `subagent` tool, filling the template at `reviewer.md`.

**Placeholders:**
- `{DESCRIPTION}` — what you analyzed and the conclusion you're considering
- `{QUESTION}` — the research question
- `{PREREGISTRATION}` — the frozen pre-registration (or note that this is exploratory)
- `{BASE_SHA}` / `{HEAD_SHA}` — commit range
- `{EVAL_PATHS}`: the evaluation scripts, result files and write-up paths for the evaluation-integrity block (write "none: no scoring script" when the result is not from one)
- `{FALLACY_REFERENCE}`: the path of `fallacies.md` in this skill's folder (the reviewer has no access to your session, so give the full path Biorouter printed as the Skill directory)

**3. Act on feedback:**
- Fix Critical issues (a confound, leakage, an assumption violation that changes the conclusion) before claiming anything
- Address Important issues before reporting
- Note Minor issues
- Push back with reasoning if the reviewer is wrong — but verify first

## Review at Three Points, Not Only at the End

A red-team review at the end finds what is already built. Two earlier, cheaper checkpoints catch what the end cannot:

- **Design checkpoint** (after `designing-the-analysis`, before any outcome is touched): give the reviewer the question and the plan only, and ask for the strongest alternative explanation and the assumption most likely to fail. Fix the plan, and register the fix, while that is still free.
- **Result checkpoint** (the review described below): the conclusion and the work behind it.
- **Synthesis checkpoint** (before the write-up, when several results are combined into one story): give the reviewer the claims list and the evidence behind each, and ask which claim rests on a single fragile result and which sentence says more than its evidence.

Use the first and the third whenever the result will be reported outside the chat. They cost one subagent call each.

## What the Reviewer Attacks

The reviewer is prompted to look for:
- **Confounds and alternative explanations** — what else could produce this result?
- **Assumption violations** — does the method fit the data?
- **Data leakage** — did test information contaminate the result?
- **Researcher degrees of freedom** — signs of p-hacking, HARKing, or post-hoc choices
- **Multiplicity** — uncorrected multiple comparisons
- **Reproducibility** — does it reproduce from raw + seed?
- **Over-claiming** — does the conclusion outrun the evidence (causal language from observational data, generalizing beyond the sample)?
- **Evaluation integrity**: was the measurement itself honest? See the block below.
- **Reasoning errors**: the fallacies in `fallacies.md` (ecological inference, Berkson's paradox, base-rate neglect, regression to the mean, reverse causality), each with the question that exposes it.

### Evaluation integrity block

This block is for results that come from a scoring or evaluation script. A coding agent that optimises a number can produce a flattering one without meaning to, and its own review of its own scorer will not catch it. So collect **file paths only**, hand them to the reviewer, and let the reviewer judge. You do not take part in the judgment.

The reviewer checks six things in the scripts and outputs:

1. **Where the reference answer comes from.** Is the "ground truth" read from the dataset, or derived from the model's own outputs? A self-made reference is a proxy and must be labelled as one. Was the benchmark's official scorer used where one exists?
2. **Self-normalised scores.** Is any metric divided by the maximum, minimum or mean of the model's own predictions? Are raw scores shown beside normalised ones? Is anything suspiciously close to 1.0?
3. **Phantom results.** For each number in the write-up: does the file it cites exist, does the key exist in that file, and is the number the one in the file?
4. **Dead code.** Is every metric function that was written actually called, and does its output appear in a result file?
5. **Scope against language.** How many datasets, configurations and seeds were really run? Do "comprehensive", "extensive" or "robust" in the text fit that scope?
6. **Evaluation type.** Label each evaluation `real ground truth`, `synthetic proxy`, `self-supervised proxy`, `simulation only` or `human judged`.

A check is PASS, WARN or FAIL, with the file and line as evidence. This block catches common patterns. It is a safety net and not a guarantee, and it never replaces re-running the analysis from raw data.


## After the Review: Follow-up Step

A review only helps if every point is closed. After the reviewer reports:

1. **Make the minimum fix for each issue.** One issue, the smallest change that removes it, committed with the issue named. Do not use a review as an occasion to redesign.
2. **Re-run from raw.** A fix changes numbers. Re-run the affected analysis fresh and read the output before you describe it.
3. **Write a results-to-claims matrix.** One row per claim in the draft: the claim, the result that supports it, the file and number, the review issue that touched it, and its status (`supported`, `weakened`, `dropped`). A claim with no row has no evidence yet.
4. **Return the fixed work to the reviewer only if a Critical issue was fixed.** Send the diff and the matrix and ask whether the issue is closed. Send it with no argument, because a reviewer who is argued with starts defending.
5. **Pushback needs new evidence.** If the reviewer repeats an objection you disagree with, answer with a new diagnostic, a registered line or a reproduced number. Restating your reasoning, or the reviewer's seeing the same facts twice, does not move a verdict in either direction. If you have no new evidence, the issue stands.

## Argument Strength

A conclusion is an argument: data, a warrant that links the data to the claim, backing for the warrant, a qualifier and the conditions under which it fails (Toulmin, *The Uses of Argument*, 1958). When you write the conclusion for the reviewer, state each of the five. Most review findings are a missing warrant ("the data are real, but why do they bear on this claim?") or an unstated rebuttal condition. Ask the reviewer to name the weakest link and rate each link strong, adequate or weak.

## Example

```
[Completed primary analysis: exposure → outcome, pre-registered]

You: Requesting red-team review before I report this.

BASE_SHA=a1b2c3d  HEAD_SHA=e4f5g6h
[Dispatch reviewer subagent with reviewer.md filled in]

Reviewer returns:
  Critical: Site is associated with both exposure and outcome but isn't in the model — likely confound (Simpson's risk).
  Important: No check of the homoscedasticity assumption.
  Minor: Figure axis unlabeled.

You: [Site WAS pre-registered as a covariate — verify the model actually included it]
[Check: the model formula dropped `site` due to a typo. Reviewer is right. Fix, re-run, re-verify.]
```

## Red Flags

**Never:**
- Skip review because the result "is obviously right"
- Ignore a Critical issue
- Report a finding with unresolved Important issues
- Argue with valid methodological feedback

**If the reviewer is wrong:** push back with technical reasoning and show the verification (the diagnostic, the pre-registration line, the reproduced number) — see `receiving-critical-review`.

## Integration

- **executing-analysis** — runs this review on each important step and on the whole result
- **receiving-critical-review** — how to respond to what the reviewer finds
- **reporting-and-archiving-findings** — only after the result survives review

See template at: `requesting-red-team-review/reviewer.md`, and the fallacy reference at `requesting-red-team-review/fallacies.md`

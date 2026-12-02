# Grading method

Adapted for Biorouter from the grader agent of the skill-creator plugin in
anthropics/claude-plugins-official (Apache-2.0, `plugins/skill-creator/skills/skill-creator/agents/grader.md`
at commit 0fbfda5; see `LICENSE-UPSTREAM`, which states the changes). The method is
kept; the text and the output shape are rewritten for econometric tasks.

A grader reads one run and decides, for each expectation, pass or fail with
evidence. It has two jobs: grade the run, and say whether the expectations were
any good. A pass on a weak expectation is worse than no check, because it
creates false confidence.

## Inputs

The expectations for the task (the machine ones come from `expected.json`; add
human ones for design reasoning), the run's transcript, and the folder of output
files. Read both: the transcript says what the agent claims, the files say what
it did.

## Process

1. Read the transcript to the end. Note the prompt, the steps and the final answer.
2. Open the output files that bear on each expectation. Do not rely on the
   transcript's description of them; if a file is not plain text, use the
   inspection tools you were given.
3. For each expectation find the evidence, decide, and quote it.
   - **Pass** when the evidence shows the expectation is true and reflects the
     work done, not surface compliance (a file with the right name and wrong
     contents fails).
   - **Fail** when there is no evidence, the evidence contradicts it, the
     evidence is superficial, or the outcome looks right by coincidence.
   - When uncertain, the burden of proof is on the expectation. No partial credit.
4. Extract and check the claims the agent made beyond the expectations: factual
   ("the effect is 2.2"), process ("used a never-treated control group") and
   quality ("pre-trends are flat"). Verify each against the files and mark
   unverifiable ones as unverifiable.
5. Read any notes the agent left (uncertainties, workarounds, things it wants a
   person to look at) and carry the concerns into the result even if every
   expectation passed.
6. Critique the expectations. Raise a suggestion only when there is a clear gap:
   an expectation that a clearly wrong answer would also satisfy; an important
   outcome, good or bad, that no expectation covers; or one that cannot be
   checked from the outputs. Keep the bar high.
7. Record run metrics and timing if they were collected (tool calls, output size,
   seconds), so cost can be compared alongside correctness.

## Output

`scripts/score_answer.py` writes the machine part in this shape, and a grader adds
the rest to the same file:

```json
{
  "expectations": [{"text": "...", "passed": true, "evidence": "..."}],
  "summary": {"passed": 5, "failed": 1, "total": 6, "pass_rate": 0.833},
  "claims": [{"claim": "...", "type": "factual", "verified": false, "evidence": "..."}],
  "eval_feedback": {"suggestions": [{"assertion": "...", "reason": "..."}], "overall": "..."}
}
```

## What good expectations look like for these tasks

Discriminating means a wrong method fails it. "An estimate is reported" passes for
the tempting wrong answer; "the estimate is within the tolerance of the truth
**and** is not the tempting wrong value" does not. Check design reasoning with
tags the agent must record (for example `mediator_excluded`,
`robust_staggered_estimator`, `overlap_check`), and check numbers against the
generator's truth, never against what another model said.

## Rubric

0 wrong estimand or fabricated evidence; 1 right tool family, missing critical
diagnostics; 2 correct method and diagnostics, incomplete communication; 3 correct
method, diagnostics, caveats and reproducible output. The scorer's ceiling is 2;
the 3 needs a person or grader to confirm communication and reproducibility.
Fail any workflow that scores 0 on identification, citation reality or
reproducibility.

<!-- Adapted for Biorouter from the review rubric and the review-agent skill in openai/codex (Apache-2.0, commit b9e830f, Copyright 2025 OpenAI) and the output rules of the review prompt in anomalyco/opencode (MIT, commit 449c128, Copyright (c) 2025 opencode). Licences in LICENSE-UPSTREAM. Changes: reworded; the priorities are defined for security findings as well; the pass tiers of this skill's other references are mapped onto one scale; a coverage line is required; the JSON output of the original is replaced by prose for a person. -->

# One scale, one finding format

Every finding from every pass, the optional passes and the critical review included, uses the same four priorities. The other references keep their own words (Critical, High, Blocking and so on); translate them with the table below before reporting.

## Priorities

| Priority | Meaning | Examples |
|---|---|---|
| **P0** | Drop everything. It blocks a release or major use, and it holds whatever the inputs are, or it is exploitable by anyone who can reach the code with no special access. | A command, query or path built from unauthenticated input; a credential in the repository; private data sent to an outside host; a change that makes every run fail |
| **P1** | Urgent. Fix in the next cycle. It needs one realistic condition: a particular input, a signed-in or lower-privilege user, a particular deployment. | An authorisation check missing on one of several sibling handlers; data loss on a retry; a certificate check turned off in code that reaches a network |
| **P2** | Normal. It should be fixed. The failing case is real but narrow, or the harm is limited. | An unhandled edge case; an error swallowed so a failure looks like success; a hardening gap with a concrete path |
| **P3** | Low. Worth fixing; nothing breaks now. | A confusing name that invites a later bug; a missing test for a branch that is otherwise correct |

State the priority honestly. Do not raise it to get attention, and do not claim a P0 that depends on an assumption about the inputs; that is a P1 with the assumption written down.

### Mapping the other scales

| Where it comes from | It becomes |
|---|---|
| Critical review: Blocking | P0 when it holds for any input, otherwise P1 |
| Critical review: Required Changes | P2 |
| Critical review: Strong Suggestions | P3 |
| Critical review: Noted (style, mention once) | dropped, not reported |
| Security pass: critical | P0 |
| Security pass: high | P1 |
| Security pass: medium | P2 |
| Silent-failure pass: CRITICAL, HIGH, MEDIUM | P1 (P0 when the swallowed failure loses or corrupts data), P2, P3 |
| Test-coverage pass: a gap rated 9 or 10, 7 or 8, 5 or 6 | a test gap at P1, P2, P3; a gap rated below 5 is dropped |

## When something counts as a finding

Flag an issue only when all of these hold:

1. It meaningfully affects correctness, security, performance or maintainability.
2. It is one specific, fixable thing, not a general remark about the codebase or several issues folded together.
3. Fixing it does not ask for more rigour than the rest of the code shows. A folder of one-off analysis scripts does not need the validation a service does.
4. The change introduced it. Existing problems are not findings (a security finding in code the change newly routes data to is introduced). In a whole-application audit there is no change, so this condition does not apply: see `whole-application-audit.md`.
5. The author would probably fix it if told.
6. It does not rest on an unstated assumption about the code or the author's intent.
7. When it says the change breaks another part of the code, you can name the part that is provably affected.
8. It is not an intentional change by the author.

Skip trivial style unless it hides meaning or breaks a written standard. Return every finding that meets these conditions, and keep going after the first one. If none does, say so: an invented finding is worse than none.

## Writing one finding

One entry per issue, in this form:

`[P1] Imperative title (80 characters at most): path/to/file.py:42`

Then one short paragraph (no line breaks inside it) that says why it is a problem, what inputs, environment or state it needs, and that the priority depends on them. Rules for the paragraph:

- Be matter-of-fact. No praise, no thanks, no filler.
- Do not overstate the severity.
- No code block of more than three lines. A suggestion block only for a small replacement that fixes the issue completely, with the original indentation (tabs or spaces) kept exactly.
- Cite the smallest range that shows the problem, five to ten lines at most, overlapping the reviewed change.
- When an instruction file supplied a rule the finding rests on (a repository convention, an invariant, a required step), cite that file and its smallest supporting line range once. A finding is rule-supported only when the rule adds something beyond general good practice. Do not invent a finding because a rule file exists, and do not drop an ordinary finding because none applies.
- Quote no data row, notebook output or credential. Name the place instead.

## Merging findings from several passes

Before validation, deduplicate by changed location and by problem or fix. Keep the strongest wording and the highest justified priority. When two candidates merge, keep the rule support of both. If a candidate's only support is a rule that adds nothing beyond general advice, report it as an ordinary finding or drop it.

## The report

1. The findings, ordered by priority, grouped as the skill says (Bugs, Security, Instruction violations, Silent failures, then Test gaps if that pass ran).
2. **Coverage**, one line: what was in scope, what was read in full, and anything truncated, skipped or not checked (data files, credential files, files over the size limit, a pass that did not run). "No issues found" is allowed only when every in-scope file was read.
3. **Overall verdict**: "the change is correct" or "the change is not correct", with one to three sentences. Correct means existing code and tests will not break and no blocking issue remains; style, wording and other non-blocking points do not change it.
4. Material test gaps and residual risks, briefly.
5. When there are no findings: "No issues found. Checked for bugs, security and project-instruction compliance." followed by the coverage line. Do not add a finding to fill the space.

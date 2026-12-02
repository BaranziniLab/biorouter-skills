# Responding to reviews of your own paper

Use this when the person is the author and has reviewer reports, an editor letter or a decision to
answer. It is the second half of the author-side mode of manuscript-peer-review. For a rebuttal under a
character limit at a conference, start from conference-rebuttal.md as well. For the voice of the
letter, read response-letter-voice.md.

Adapted for Biorouter from three published response workflows, rewritten in Biorouter's own words:
the ARIS rebuttal skill (MIT), the AER-Skills rebuttal skill (MIT) and the Nature Skills response skill
(Apache-2.0). Their licences, copyright lines and the changes made are in LICENSE-UPSTREAM and the
skill's provenance record.

## Gate before reading anything

The reports belong to the journal's process, and the manuscript may have co-authors.

1. Work locally. Do not send the reports, the editor letter or the manuscript to a hosted model,
   search engine or service the person has not approved for this paper. Name the model this session
   runs on and let the person decide.
2. Search for literature with keyword groups, never with report text.
3. Reviewers are often anonymous to each other. A reply to one reviewer never names, quotes or
   answers another reviewer's comment, and a reviewer-facing file carries only that reviewer's IDs.
4. If the venue's rules are missing (limit, who sees which reply, whether a revised file may be
   uploaded), ask before drafting.

## Step 1: build the issue board

Split the editor letter and each report into atomic comments. A paragraph with three requests is
three rows. Give each a stable ID: `E1` for the editor, `R1.1`, `R1.2` for reviewer 1, `R2.1` for
reviewer 2. Keep the reviewer's wording verbatim in a separate file; the board holds a short anchor.

| Column | Contents |
|---|---|
| ID | `R1.3` |
| Anchor | A few words of the comment |
| Type | Presentation, evidence or interpretation, method, statistics, data or code, citation, scope, ethics |
| Severity | Minor, major, blocking, unclear (blocking: ethics, integrity, a central claim without support) |
| Stance | Positive, neutral, negative, unknown. Use the stance only to decide where effort goes, never to change what is true |
| Provenance | Where the facts for the reply come from: the paper, the report, a result the person confirmed, a derivation the person confirmed, or future work |
| Move | See Step 2 |
| Commitment | Promised change, with the evidence type and status (Step 3) |
| Location | Section, figure or table in the revised manuscript |
| Status | Open, answered, deferred with reason, needs author input |

Reuse the IDs from a pre-submission audit when the same point was already on that board.

## Step 2: choose a move for each comment

Each comment ends in exactly one of these. A vague middle is not an option.

| Move | Use when | What the manuscript does |
|---|---|---|
| Concede and fix | The reviewer is right and the fix is feasible | Change made, located |
| Concede and narrow | The reviewer is right and the work cannot be done now | The claim is narrowed and a limitation added |
| Clarify | The answer is already in the paper but was hard to find | Move or cross-reference it; do not tell the reviewer they missed it |
| Add evidence | A new analysis or experiment answers it | Only once the work exists and its output is in hand |
| Respectfully decline | The reviewer starts from a factual error, or the request needs a different study | Give the reason, point to evidence, offer what can be said instead |
| Ask the author | A fact, file or decision is missing | Mark the row needs author input and stop |

Rules for the choice:

- Revise the manuscript first and write the letter against the revised text, never the old draft.
- When a reviewer missed something already in the paper, treat that as a presentation problem and
  improve the presentation.
- When two reviewers disagree, answer each in its own reply, state the alternative reading to the
  dissenting one with respect, and do not make the paper worse to satisfy one of them.
- Concede narrowly when the reviewer is right: accept the local point, then say what remains true and
  why. Do not defend what cannot be defended.
- A blocking comment is not answered with confident wording. Stop and ask for what is missing.

## Step 3: the commitment ledger

Every promise in the reply gets a row. Silent omission is the failure this ledger exists to catch.

| Field | Values |
|---|---|
| Promise | The change the reply says was or will be made |
| Evidence type | Revised text, new analysis output, new figure or table, repository record, approval document, or none |
| Status | Fulfilled (artifact in hand and matched), partial (what is missing), not fulfilled, declined with reason |

Rules:

- "Fulfilled" needs an artifact the person can show: the revised passage, the output file, the table.
  A statement that something was done is "reported, unverified" until the artifact is seen.
- A promise to a reviewer that the person has not approved is blocked. Do not promise work the person
  has not agreed to do.
- A comment that has no row in the ledger and no reply is a gap, not a decline. Flag it.

## Step 4: coverage gate

Before any draft is called finished, every comment must end in one of three states: answered,
deferred on purpose with a stated reason, or waiting on the author. Count the rows in each state from
the board and report the counts. If any row is open, the draft is not final. Repeat the same answer
in each reviewer's reply when two reviewers raised the same point; do not write "see Reviewer 2".

## Step 5: draft

Response modes, matched to the move above:

- **Direct clarification:** answer in the first sentence, point to the place in the paper.
- **Grounded evidence:** the answer, the evidence (one number or one figure that maps to this
  reviewer's ask), and what changed in the manuscript.
- **Nearest-work difference:** name the closest prior work and the exact difference.
- **Narrow concession:** accept the point, state what the paper still shows.
- **Boundary of scope:** explain why the request needs a different study and what the paper claims
  instead.
- **Structural distinction:** when a reviewer says the method reduces to a known one, agree on the
  local reduction and show the feature that the known one does not capture, with a mechanism, a
  derivation step or an observed consequence. Never use this without the mechanism.

Per comment: direct answer first, then the evidence, then the consequence for the paper. Quote the new
manuscript text, with section and line. Format the letter's tracking as the journal asks; use the
two-column or quoted format from response-letter-voice.md.

**Never a number a script did not produce.** Every figure in the letter must come from the revised
manuscript or from output the person has. If the reply needs a number that does not exist yet, write
a visible placeholder and stop. Do not compute it by hand, estimate it or recall it.

For a response that needs a new analysis, wait for that analysis. State its method in plain terms
in the letter; that is science the reviewer asked for. Do not describe how the text was edited.

## Step 6: rebuttal audit of an existing draft

When the person already has a draft reply, audit it instead of rewriting it.

1. **Coverage.** Match every reviewer comment to a reply paragraph. List the unmatched ones.
2. **Gaps.** For each reply, check that the evidence it names exists in the revised manuscript, at the
   stated location, with the stated wording.
3. **Commitments.** Every promise in the draft has a ledger row; every ledger row has a matching edit.
4. **Risk flags.** Mark replies that deflect, repeat the paper without new content, overclaim, name
   another reviewer, promise unapproved work, or sound sharp.
5. **Numbers.** Every number is traced to the manuscript or an output file, by location.

Return the findings with IDs and counts from the board. Do not rewrite replies that pass.

## Character budgets

Under a limit, split the budget before drafting: about a tenth for the opening, three quarters for the
per-reviewer replies, a tenth or less for the closing. Spend more on the reviewers whose decision can
move and on the points that matter most. Cut in this order: repetition, praise for friendly reviewers
(keep one line), wording, then the opening. Do not drop a critical answer to save space. Count characters
with a script or the venue's counter, not by estimate.

## Follow-up rounds

When new comments arrive, append them verbatim to the log, link each to an existing row or add a new
one, and draft only the new reply. Update the ledger in place. If a reviewer does not move and there
is no new evidence, stop arguing; escalate with evidence, not tone.

## Before the person submits

- Every ledger row is fulfilled, declined with reason or visibly deferred.
- The coverage counts show no open row.
- The letter quotes the revised text exactly and the page and line numbers match it. Any later edit
  to the manuscript invalidates the quotes; check them again.
- Marked and clean manuscript files agree with the letter.
- A list of the files and services that saw the reports or the manuscript is ready for the person.

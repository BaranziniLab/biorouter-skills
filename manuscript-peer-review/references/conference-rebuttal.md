# Conference rebuttal under a limit

Use this when the person is the author and a conference or open-review venue has released reviews
with a short window and a strict length limit. Start from research-evaluation-venues, which holds the
venue's rebuttal contract (limit, whether a revised file or new figures are allowed, whether each
reviewer sees only their own thread). Then follow responding-to-reviews.md for the board, ledger and
coverage gate. This page adds what is specific to a tight limit.

Written for Biorouter. The board, gates and response modes are adapted from the ARIS rebuttal skill
(MIT) and rewritten; the rest is original. Sources and licences are in LICENSE-UPSTREAM and the
skill's provenance record.

## Gate

The reviews and the submission are confidential until the venue says otherwise. Work locally; do not
send them to a hosted model or service the person has not approved. Search the literature with keyword
groups, not with review text. Never promise an experiment or a revision the person has not agreed to run.

## 1. Start from the contract

Write down, before reading the reviews in detail: the limit and how it is counted, one shared reply or
one reply per reviewer, whether links or new figures are allowed, whether the paper can be changed, the
deadline and the number of discussion rounds. If any item is unknown, ask. A reply that breaks the
contract can be discarded unread.

## 2. Type each concern and pick a move

Split every review into atomic concerns and give each an ID. Type each one, then use the matching move.

| Concern type | Usual move |
|---|---|
| Missing baseline or comparison | Report the comparison if it exists; otherwise say what it would take and what is already known |
| Weak or missing ablation | Point to the ablation, or run it only if the person agrees and the deadline allows |
| Novelty or relation to prior work | Name the closest work and the exact difference |
| Assumption or theory gap | Separate the core assumption from the technical ones, and say which result depends on which |
| Clarity or presentation | Promise the specific edit and say where; no long defence |
| Scope or generality | Narrow the claim honestly and say what the evidence covers |
| Reproducibility | Say what is released and what will be |
| Factual misreading | Point to the exact place in the paper, politely |

## 3. Read the reviewer's stance only to set priorities

Mark each reviewer as supportive, undecided, or negative, and note who the editor or area chair will
weigh most. Use this to decide where the words go, never to change a fact. Supportive reviewers still
get answers: give them one or two lines they can quote when they argue for the paper.

## 4. Triage under the limit

1. Find the two to four themes that several reviewers share. Answer each once, early, in the shared
   part, if the venue allows a shared reply.
2. Rank the remaining concerns by how much they could change the decision, then by how cheaply they can
   be answered with evidence already in hand.
3. Give the undecided reviewers the largest share. Answer a concern that cannot be won once, briefly,
   and move on.
4. Cut in this order: repetition, extra praise, secondary evidence, wording. Never cut the direct
   answer to a decisive concern.
5. Count the length with a counter or script. If the limit is characters, count characters.

Per concern: the direct answer in one sentence, the evidence in one to three sentences, the effect on
the paper in one. Put one numeric anchor per concern, the one that answers that reviewer's ask. Do not
add numbers that other reviewers care about.

## 5. Evidence rules

- Every fact in the reply comes from the paper, the review, or a result or derivation the person has
  confirmed. Anything else is not written.
- Never a number a script did not produce. If a new run is needed and has not happened, say what will be
  added if the paper is accepted, and only if the person agrees to that promise.
- State design choices that a hostile reader could otherwise find and use against you (how a baseline
  was tuned, what split was used, what was held fixed). A short sentence beats a later accusation.
- Say a threshold or hold-out was fixed in advance only when that is true.

## 6. Risk self-check before sending

Read the draft as a hostile area chair and mark any of these:

- a concern with no answer, or with an answer that avoids it;
- a claim in the reply that the paper does not support;
- a promise the person has not approved;
- a line that sounds sharp, defensive or submissive;
- a contradiction between replies to different reviewers;
- a sentence that only makes sense if the reader has seen another reviewer's thread, when threads are
  separate.

Fix each one or take the sentence out. If no strong evidence exists, say less.

## 7. The discussion phase

When a reviewer replies, append the message verbatim to the log, link it to the right concern and answer
only what is new. Concede if the reviewer is right. Escalate with evidence, never with tone. If the
reviewer is not moving and there is no new evidence, stop. Keep the commitment ledger current: any new
promise needs the person's approval and a row.

## Output

Return the issue board with counts by state, the shared reply and each reviewer's reply (or one
reply, per the contract), the character counts from the counter, the commitment ledger, and a list of
points that still need the person's decision.

# Kill argument and devil's advocate

A kill argument is a deliberate attempt to write the single most damaging reason to reject a manuscript,
followed by an honest check of whether the manuscript already answers it. It finds the one paragraph a
senior editor would write to turn a balanced review into a rejection. It is opt-in, it is a lens inside the
panel in `panel-and-re-review.md`, and it can also be run alone.

Made by the Baranzini Lab (Wanjun Gu, UCSF). The memo, adjudication and verdict steps are written for
Biorouter from several adversarial-review workflows; sources and licences are in PROVENANCE.md and
LICENSE-UPSTREAM.

## When to use it

- Author-side: after the ordinary pre-submission audit has settled, before submitting, or while planning a
  rebuttal, to learn the strongest objection in advance.
- Referee-side: only with the gate of `panel-and-re-review.md` satisfied. There it tests the reviewer's own
  draft recommendation: "is the case against this paper as strong as my draft says, and is the case for it
  as weak?" It does not produce text to paste into the report.
- Not for a paper that is still changing. A kill argument says what is wrong with this version. Run it once
  the title, abstract and main claims have stopped moving, and again only when they change. Do not put it
  on a timer or in a loop; a repeat on an unchanged paper adds nothing.

## The gate comes first

The same rules as the panel apply: finish the confidentiality gate of the mode first, run every pass on
this chat's model inside this chat's privacy tier, send nothing to another provider, model or service, and
list at the end what saw the text. Never use a second model family to make the attack "more hostile". If
separate contexts are not available, run the steps in separate invocations and say so.

Label the output: SIMULATED. Uncalibrated. One model family played both sides. It is a stress test of the
text, not a prediction of any real decision.

## Steps

### 1. Freeze the packet

The same immutable packet as the panel: manuscript text, anchor index, assessment boundary, venue criteria.
No earlier review, no fix list, no author notes. The attacker and the adjudicator both start from it, so
that history does not make either of them kinder.

### 2. The attack memo (committed)

One fresh context writes the strongest case for rejection, about 200 words and never more than 250, as one
argument and not a list. It must commit: pick the most damaging line and develop it, do not spread the
words over many small points. It cites locations or equation numbers. It does not hedge and does not
mention mitigations the paper might offer elsewhere; the defence comes later.

The attacker draws on whichever of these axes is most damaging, and may combine at most two:

1. The headline claim against the evidence that is actually shown.
2. The title or abstract against the narrower thing the body really tests.
3. An assumption that the claim needs and the paper does not examine.
4. A comparator, baseline, control or outcome that does not measure what the claim says it measures.
5. A step the argument depends on that is stated but not shown (a derivation, a validation, a missing
   analysis, a missing dataset).
6. Sampling, confounding, leakage or batch structure that could produce the result without the stated
   mechanism.
7. Generalisation from the sample, setting or time window to the population the paper talks about.
8. Reporting that does not let a reader check the result (analysis choices, data or code availability,
   undefined measures).

Grounding rule: the attack must rest on text, tables or figures in the packet. If there is no grounded
rejection argument against the headline claim itself, the attacker says exactly that and gives the best
grounded concern it did find. It does not invent one to fill the word count.

The memo is saved verbatim. It is not edited afterwards.

### 3. Decompose the memo

Split the memo into 3 to 7 atomic rejection points. Each gets a short label and the memo's own words for
the accusation.

### 4. Independent adjudication

A second fresh context, which has the packet and the memo and nothing else, rules on each point from the
manuscript text alone. It is an adjudicator, not a defender of the paper and not a second attacker. For each
point it gives:

- a label: **answered by the current text**, **partly answered**, or **still unresolved**
- the evidence for the label, as anchors into the manuscript (or the plain statement that there is none)
- the severity if unresolved, by decision impact: critical, major or minor
- if unresolved or partly answered, one specific change that would close it (a narrower claim, an added
  analysis, a clearer limitation)

The label "answered by the current text" is deliberately not "fixed": the adjudicator reads the text as a
new reader would, with no knowledge of earlier drafts. A position the authors chose on purpose, such as a
modest scope, is partly answered at best unless the text itself shows the position survives the attack. A
point does not become answered because it was intentional.

### 5. Three discipline checks

Run these before the adjudication is frozen.

- **Surface-form parity.** Judge each point on its substance, not on how it is worded. Pull out the factual
  claim, its scope and the evidence it rests on, then ask whether the ruling would change if the same point
  were written in the opposite style, plain and informal against precise and technical. If it would, the
  ruling is following the style and not the substance: revise it, or mark the point ambiguous when its
  wording really stops a stable judgment. Do not mark down a correct point for casual phrasing, and do not
  treat a technical-sounding term, a named concept or a formula as evidence until it is checked against the
  manuscript. The same check applies in the other direction: a point is not answered because the
  manuscript uses the memo's words (a limitation named in passing is not a limitation examined).
- **Field-norm check on the memo itself.** If the attack leans on what the field expects, the adjudicator
  asks for the checkable source of that expectation, as in the panel's finding contract. An expectation
  taken from the attacker's general knowledge, or from a different subfield, lowers the point to minor.
- **Pressure is not evidence.** The memo's confidence, the repetition of an accusation, the author's notes,
  the adjudicator's own sympathy and the length of a manuscript's response to a point count for nothing.
  Only text, numbers and figures in the packet count. If the adjudicator moves after being pushed and no new
  anchor appeared, the move is reverted.
- **Unexamined premise.** One last pass names the premise that both the attack and the adjudication took
  for granted (that the comparator is the right one, that the outcome is measured the way it is named, that
  the sample stands for the population) and says whether the manuscript tested it. If it did not, add it to
  the list as a point, labelled as found by this check.

### 6. The verdict

The step that runs the exercise derives the verdict from the labels and severities. The adjudicator does
not grade itself.

| Result | Verdict | What it means |
|---|---|---|
| At least one point still unresolved at critical | **blocks** | The self-review gives no favourable signal. Fix or narrow the claim, then rerun. |
| Some point is unresolved at major or minor level, and none is critical | **needs work** | List the changes. A favourable signal is withheld until the major ones are closed. |
| None unresolved, and at least one partly answered at critical or major | **needs work** | Same. |
| None unresolved; any partly answered are minor only | **holds, with notes** | The headline survives this attack. It says nothing about other attacks. |
| None unresolved or partly answered | **holds** | Same limit. |

A critical finding here blocks a favourable self-review signal in `pre-submission-audit.md` and in the
panel's synthesis. "Holds" never means the paper is good, only that this memo did not break it.

## Output

Write a working note in a folder the person chose, treated as confidential text and deleted or retained
under the same rule as the manuscript:

```
SIMULATED. Uncalibrated.
Packet: files and sizes
Attack memo (verbatim)
Points: label | accusation | ruling | evidence anchors | severity if unresolved | change that would close it
Discipline checks: parity, pressure, unexamined premise (one line each)
Verdict and the rows that produced it
Limits: what could not be read
```

Then tell the person the two or three changes that would move the verdict most. Keep any claim that the
paper is at risk tied to those anchors.

## Related files

- `panel-and-re-review.md`: the panel, the finding contract and re-review
- `pre-submission-audit.md`: the ordinary audit this follows
- `conference-rebuttal.md`: planning replies once real reviews arrive

<!-- Written for Biorouter in version 1.1.0. The fatal-flaw gate, scoring discipline and competition check are original, with ideas from the idea-evaluator skill of HKUSTDial Supervisor-Skills (a non-commercial share-alike licence, so ideas only and no text). The conclusion-first test follows andrehuang's research-companion (MIT), which builds on Nicholas Carlini's essay. The pre-mortem, bias counter-questions, opportunity cost and scenario matrix adapt the balanced and decision-toolkit skills of glebis (Gleb Kalinin, MIT) with corrected examples. See LICENSE-UPSTREAM and PROVENANCE.md. Line budget: under 220 lines. -->

# Idea stress test (selection mode)

Use this to judge one idea, or to choose among a few. It ends with a verdict the person can act on: go, go with conditions, or pivot, plus three next actions. It is a conversation aid. The person decides.

The rules in SKILL.md apply: concept-only searches, the ledger stays in the conversation, every gate starts `undetermined`. This file is never used for a decision about an individual patient's care; send that to `clinical-decision-support-review`.

## 1. One sentence and a contribution type

Ask the person to write, in one sentence, what they would do and what would be learned. Then name the contribution type: an empirical finding, a method, a resource, a diagnostic, or a theory. If one sentence cannot hold it, the idea is not ready; say so and go back to Skill 1.

**Conclusion-first test.** Ask for the two or three sentences the person would most like to be able to write at the end ("so what?"), before any work. If the conclusion comes out hollow or generic, say that plainly. It is a signal about the idea, not about the person.

## 2. The fatal-flaw gate

Each gate starts `undetermined`. It becomes `clear`, `serious` or `fatal` only with a reason the person can see. A `fatal` gate stops the scoring: report the flaw, the evidence for it, and what would remove it, then go to the verdict.

| Group | Gate | The question | Severity if it holds |
|---|---|---|---|
| Premise | Premise already contradicted | Do existing data already contradict the central mechanism? | fatal |
| Premise | Nothing to measure | Is there any observation that would separate success from failure? | fatal |
| Access | Data, samples or approvals | Can the team reach the data and hold the approvals before the budget runs out? | fatal if no path, serious if slow |
| Access | Capability | Does the team have the method, or a realistic way to get it in the time? | serious |
| Comparison | Wrong comparator | Is the result compared with the real current standard, or with a weak or dated one? | serious |
| Comparison | Already answered | Does the closest prior work already give the answer? (See step 3.) | fatal if confirmed |
| Scope | Stacked miracles | Does success need several independent long shots in sequence? | serious |
| Scope | No decision value | Is there no result, positive or negative, that would change the plan? | serious |
| Ethics and safety | Governance | Is there a consent, privacy, biosafety or dual-use problem the plan does not address? | fatal until addressed |

A **refuted premise** is the highest-risk gate. If existing data already contradict the mechanism, do not score the idea. Stop and route to `investigating-anomalous-results` first, and return here only if the premise survives it.

## 3. The novelty check

Novelty is a claim about the literature, so it needs a record.

- When `literature-landscape-review` is installed, run its novelty mode with the one-sentence story and concept-only queries.
- Otherwise run the search yourself: concept-only queries, two or more sources (PubMed and Europe PMC, plus a preprint server), and write down the queries, the sources and the dates.
- Report "not located within the documented search", never "novel" or "no prior work exists", and say what the search could not reach: other languages, grey literature, work behind a paywall, very recent preprints.
- Ask a domain colleague or the person to name the nearest neighbours the search might have missed. Novelty is a judgment that an expert confirms.

## 4. Scoring discipline

Use scores only to organise a conversation. Do not add them into a total, and do not rank ideas by a sum. Score five questions from 1 to 5:

1. Importance if true.
2. Chance of success.
3. Distinctiveness from the closest prior work.
4. Reach: can this team do it with the data and skills it has?
5. Learning if it fails.

Rules:

- **The midpoint is the default.** Score 3 when there is no evidence either way. Move off 3 only with a quoted ground: the person's own words, or a cited source.
- **Anti-inflation.** At most one score of 5 per idea. A 5 needs two grounds. If every score is 4 or above, re-read the grounds, because the profile is probably flattering.
- **Attribution cap.** When the idea says an effect works through a specific mechanism, the score for the mechanistic claim stays at 3 or below until a control that isolates that mechanism is named.
- **Show the profile, not the sum.** A 5 on importance with a 1 on reach says something a total would hide.

## 5. Competition window and execution fit

- **Competition.** How fast is the area moving? Who is near this idea, with what advantage (data, method, access)? A crowded area is a sign the problem matters, not by itself a reason to stop; the question is whether this team has an edge or a different angle.
- **Fit.** What does this team have that makes it a natural group to do this: a cohort, an assay, a method, a collaborator, a long record in the system?
- Assess the arrangement (team, data, time), never the person. Do not rate a named individual's ability.

## 6. Pre-mortem

Ask: "It is twelve months from now and this project failed. Why?" Let the person write the causes first, then add any the person missed.

1. List every cause that comes to mind, without arguing.
2. Mark each as within the team's control or outside it.
3. For each, name an early warning sign.
4. For each controllable cause, name what the team will do when the sign appears.

A pre-mortem is a planning tool. The technique comes from Klein's project pre-mortem (Klein G. Performing a project premortem. Harvard Business Review, September 2007), which builds on research on prospective hindsight (Mitchell DJ, Russo JE, Pennington N. Back to the future: temporal perspective in the explanation of events. Journal of Behavioral Decision Making 2:25-38, 1989).

## 7. Bias check

Scan for the biases that most often bend a project choice. Ask the counter-question aloud.

| Bias | How it shows up | Counter-question |
|---|---|---|
| Sunk cost | "We have already put a year into it." | If we had spent nothing yet, would we start this today? |
| Optimism and planning | Timelines that assume nothing goes wrong. | What did similar projects here actually take? |
| Confirmation | Only the supporting papers have been read. | What result would change my mind, and have I looked for it? |
| Authority | The idea is backed by a famous name. | Does that person's expertise cover this exact question? |
| Availability | The last paper or talk is driving the choice. | What does the whole record show, not the latest item? |
| Anchoring | The first number or framing is still in charge. | What would I say if I had heard a different first figure? |
| Survivorship | Only the successes in the area are visible. | How many tried this and left no paper? |
| Status quo | Staying put because switching is effort. | If I were choosing fresh today, would I pick this? |
| Novelty attraction | A newer idea feels better than a month-old one. | Is it better, or only newer? |
| Fear of missing out | A sense that the window closes tomorrow. | What is the evidence this is a one-time chance? |

The last two are everyday heuristics, not established laboratory effects, so use them as prompts and not as diagnoses.

## 8. Opportunity cost

The cost of choosing an idea is the best alternative the same time would have bought, not the idea's own price. Compare the idea's expected value with the best alternative the person would really pursue.

Example. A lab with two aims in progress is tempted to add a third. The third aim's own value is real, but the cost is the best use of that effort otherwise: for instance, finishing aims 1 and 2 two months sooner and having a clean dataset for the next application. Write the two side by side: value, chance, time, switching cost. Count what can be reused from work already done; effort already spent is sunk and does not enter the comparison.

## 9. Scenario matrix with probability anchors

Use it when two options have different payoffs under uncertain outcomes.

1. List outcomes that are **mutually exclusive and cover every case**. Their probabilities then sum to 100 percent. Overlapping outcomes (for example "the competitor publishes" and "our assay works") are not a partition and cannot be added.
2. Give each outcome a probability using the anchors below.
3. Give each option a payoff under each outcome, in one unit (weeks, effort, cost).
4. Multiply and add for each option, then change the most doubtful probability and see whether the order flips.

| Probability | Roughly means |
|---|---|
| 5% | Unlikely, but I would not be shocked |
| 20% | Could well happen |
| 50% | A coin flip |
| 80% | Probably |
| 95% | Almost certain |

If a probability will not come, ask what odds the person would accept on a bet.

**Worked example.** Run the pilot on the existing 96-well assay now, or wait six weeks for the automation platform? Payoffs are weeks gained against waiting.

| Outcome | Probability | Run now (weeks vs waiting) |
|---|---|---|
| Clear signal | 30% | +6 |
| Ambiguous, must repeat on the platform | 45% | -3 |
| No signal, stop early | 25% | +4 |

Expected value of running now: 0.30 x 6 + 0.45 x (-3) + 0.25 x 4 = +1.45 weeks. If the ambiguous case is really 60% (20% clear, 20% none), the same sum gives +0.20 weeks, so the choice rests on one doubtful probability. Say that, and do not report +1.45 as if it were measured.

## 10. The verdict

End with one of three, in the person's decision language:

- **Go**: the idea clears the gate, and the named risks are acceptable.
- **Go with conditions**: go, if the listed conditions are met by the listed date. Each condition is a checkable fact.
- **Pivot**: the gate or the scores say this idea as stated should not go ahead. Name a concrete reframing that keeps what is good (for example "same cohort, narrower question X") and add the dropped idea to the killed-ideas log with the reason.

Then give three next actions. Each is specific ("run the 5-sample pilot on dataset Y and compare to Z"), targets the assumption most likely to kill the project, and fits in one to two weeks. State a confidence level and what evidence would change the call.

Save a record only if the person asks, to an absolute path they name or the chat's working folder.

<!-- Written for Biorouter in version 1.1.0, adapting the project-triage, opportunity-cost and scooping-risk modes of the research-strategist agent in research-companion (Andre Huang, MIT), rewritten for biomedical research. The ideas trace to Nicholas Carlini's essay "How to Win a Best Paper Award" (https://nicholas.carlini.com/writing/2026/how-to-win-a-best-paper-award.html); none of its text is quoted. See LICENSE-UPSTREAM and PROVENANCE.md. Line budget: under 140 lines. -->

# Project triage (continue, pivot or stop)

Use this when a project is already running and the question is whether it is still the right use of the next months. It ends with a recommendation to continue, pivot or stop, and the first concrete step. It is advice for the person to weigh, not a verdict.

The rules in SKILL.md apply: concept-only searches, the ledger stays in the conversation, absolute paths. Never use it to decide an individual patient's care.

## What to gather first

Ask for these, in the person's words, and skip what is already known:

- **Results so far**: what is working, what is not, and what is surprising.
- **Remaining work**: what is left, the honest time, and the chance it succeeds.
- **The original reason**: why the project started, and whether that reason still holds.
- **What changed outside**: new papers, new methods, new data resources, or a competitor's preprint since the start.
- **Energy**: how the person feels about doing the next stretch. Low energy is a signal worth hearing, but it is also what a hard month looks like, so weigh it with the rest.

## The signals

| Signal | Points to continue | Points to pivot | Points to stop |
|---|---|---|---|
| Results | The core hypothesis is holding up | Side results are more interesting than the plan | The core assumption has been refuted |
| Competition | Still ahead, or a distinct angle | Others are close from a different angle | The main contribution has already appeared |
| Conclusion-first test | A strong conclusion can still be written | The first framing is weak but the results support a different one | No convincing conclusion can be written even from the results in hand |
| Effort remaining | Clear and manageable | Moderate, toward a different goal | Large, with success still unlikely |
| Energy | Engaged and believes in it | Curious about the new direction | Dreading it |

No single row decides. Say which rows point which way, and which one matters most for this person.

**The conclusion-first test.** Ask the person to write the two or three sentences they would most like to put at the end of the paper. If those sentences cannot be written, or come out generic, the project's payoff is unclear, and that is true before any more data arrive.

## If the advice is pivot

Be specific about what to pivot to. "Try a different angle" is not advice. Name a concrete new framing, target or question that keeps the results already in hand. Say which of the existing data and code carry over and what has to be redone.

## If the advice is stop

Say what can be saved: a short report of the negative result, a released dataset or pipeline, a method note, a collaboration for a part of it. Not everything needs a full paper. Record what was learned and which sub-ideas are worth keeping. Add the project to the killed-ideas log with the reason and the date.

## Opportunity cost

Compare the current project with the best two or three things the same time could buy.

For each: expected value (what it would be worth if it works, times the chance), time to a first real result, risk, the competitive position, and the cost of switching (what is lost from the work already done, and what must be learned).

- New ideas always feel brighter than month-old work. Say so out loud before recommending a switch. Sometimes the right answer is to finish what was started.
- Effort already spent is sunk: it should not bring the project forward, but the reusable part of it should count as value on the project's side.
- The cost of an option is the best forgone alternative, not the option's price.

For a longer comparison with probabilities, use the scenario matrix in `10-idea-stress-test.md`.

## Scooping risk and a watch list

Ask how many groups have both the ability and the reason to do the same work, how fast the area is publishing, whether the central insight is "in the air" (several groups converging), and how long this team needs against how long a competitor would.

Ways to reduce the risk: narrow to the core contribution and finish it first; look for an angle others are not taking; or accept that independent work arriving at the same point still counts as confirmation.

End with a watch list the person can set up. Searches reveal the topic, so the person sets up any alert themselves and chooses what to reveal.

- **Queries to watch**: three to five concept-only queries for PubMed, Europe PMC, bioRxiv and medRxiv. Do not use Google Scholar.
- **Groups to watch**: two or three, with the reason for each.
- **Venues to watch**: one or two conferences, journals or preprint categories where close work would appear.
- **How often to look**: monthly or quarterly.

## Output

```
Situation: two or three sentences.
Reading of the signals: which rows point where.
Recommendation: continue, pivot or stop, and why.
Biggest risks to that path: two or three.
Next steps: the single riskiest assumption to test first (one to two weeks), then two more.
Watch list: if scooping was discussed.
```

Keep the output in the conversation. If the person wants it saved, ask where, and write it to the absolute path they name.

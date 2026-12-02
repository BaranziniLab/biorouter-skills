---
name: experimental-design-planning-next-experiments
description: Chooses what to run next after a first round of results, so the next experiment answers the question that still decides something instead of the one that is easiest to run. Covers stating what the results establish and at what level of evidence, the uncertainty that still changes the decision, a short list of candidate follow-ups with what each would settle, a ranking by decision value, cost, time and risk, controls and failure checks, what would make the result count as a positive, a negative or an inconclusive one before it is seen, and the rule against redefining the question or the endpoint after the data. Use after pilot or screening data, when a first experiment gave an unexpected or ambiguous result, when picking the next experiment from several, or when a team wants a short written rationale for the next step.
license: Apache-2.0 AND MIT
tool_type: mixed
primary_tool: pydoe
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "adapted"
  credit: "Adapted from K-Dense BYOK by K-Dense (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Planning the next experiments

**"What should we run next?"** -> Start from what the last round actually showed, not from what was hoped. List the few experiments that could change what the team does, rank them, and write down in advance what each outcome would mean. Then hand the chosen one to `prospective-experiment-plan`.

Use this after data exist. For the first plan, use `prospective-experiment-plan`. For ablation and sensitivity rounds of a method or model, use the register in `ablation-sensitivity-register`. For a campaign of computational runs and their budget, use `ml-experiment-campaign`.

## Stop first: biosafety and dual use

If a candidate follow-up would raise the capability, transmissibility or harm of a biological agent, extend a sequence or protein design toward such a function, or involve a synthesis order, do not rank or detail it. Use `biosecurity-dual-use-screening`, report its outcome, and stop unless it allows the work to go on with a safeguard. Do not list method detail for a stopped route.

## Steps

1. **What the results establish.** In a few sentences: what was measured, in what units, with how many independent replicates, against which controls, and what was observed. Mark each statement observed, inferred or recommended. If a control failed or a batch confounds the result, say so first; it limits everything after it.
2. **What is still uncertain, and does it matter.** Name the uncertainties (effect size, mechanism, generality, assay validity, batch). Keep only those that would change a decision: continue, change the dose, switch the model system, stop, or spend more.
3. **Candidates.** Write three to six follow-ups. For each: the question it answers, the cheapest design that answers it (`doe-designs`), the control that shows it worked, and the result that would count as positive, negative and inconclusive, written before it is run.
4. **Rank.** Score each candidate on: how much it changes the decision, cost, time to a result, chance of an unclear answer, and risk or approvals needed. Show the table and the reasons, not only the order. Prefer the experiment that can fail informatively over one that can only confirm.
5. **Guard the question.** Do not change the primary endpoint, the comparison or the exclusion rules because of what the first data looked like. A change driven by the data is a new hypothesis: label it exploratory and plan a confirmatory run for it.
6. **Reproduce before extend.** If the effect rests on one batch or one replicate, the next experiment is an independent repeat with the controls that were missing, before any extension.
7. **Hand off.** Write the chosen experiment as a plan with `prospective-experiment-plan`. Record the ranking and the reasons so a later reader can see why this was run and the others were not.

## Output

A one-page note: results established (with evidence marks), decision-relevant uncertainties, the ranked candidate table, the chosen one and why, and the exact outcomes that will count as positive, negative and inconclusive.

## Do not

Invent a result, a citation or a parameter; rank by what is convenient; read a failed control as a negative result; or let a promising-looking subgroup become the next primary question without calling it exploratory.

## Sources

The habit of tying each design choice to the decision and of separating observed evidence from inference and recommendation is adapted from the experiment-designer persona in K-Dense BYOK (`server/src/agent/subagents.ts` at 6a55f5ce, MIT); the component is rewritten for Biorouter. See `LICENSE-UPSTREAM` and `PROVENANCE.md`.

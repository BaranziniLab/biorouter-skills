---
name: experimental-design-prospective-experiment-plan
description: Writes a prospective experiment plan before any data exist, so that the plan can be reviewed, pre-registered and later checked against what was done. Covers the decision the experiment serves, estimand, experimental unit, population, primary endpoint and timing, smallest effect worth detecting, conditions and the positive, negative, vehicle, sham or benchmark controls, allocation and blinding, replication and batch handling, inclusion and exclusion rules, quality gates, stopping rules, a prespecified analysis with multiplicity and missing data, a sample size or precision calculation from stated assumptions with sensitivity, and the feasibility, safety and ethics limits. Separates what was observed from what is inferred and recommended, never invents a parameter, and names any design feature that stops the experiment from answering its question. Use when someone asks for an experimental plan, a study protocol outline, a pre-registration draft, or a review of a plan before it is run.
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

# Prospective experiment plan

**"Plan this experiment"** -> Write the plan as a short document that a reviewer could approve or reject line by line. Every field is either filled from something the person told you or read from a file, or marked as an open question. A plan with an invented number is worse than a plan with a gap.

This component writes and reviews plans. It does not run anything, does not size a study alone (it calls `power-analysis` or `clinical-biostatistics`), and does not approve work on people or animals: those go to `human-subjects-research-protocols` and `animal-research-protocols`.

## Stop first: biosafety and dual use

If the plan touches a pathogen, toxin, select agent, work that could raise the transmissibility or harm of an agent, a sequence or protein design with such potential, or a synthesis order, do not draft the protocol. Use `biosecurity-dual-use-screening`, report its outcome, and stop unless it says to go on with a safeguard. A plan is a method; the stop applies to method detail too.

## How to work

1. Ask for or find the inputs: the decision the result will inform, any pilot data, the budget and time, the materials available, the analysis the person expects to run. Read the files you are given before asking. Do not guess a missing value; list it under "Needed from you" with the most useful way to get it.
2. Fill the template in `references/plan-template.md` field by field. Keep each field to the sentences a reviewer needs.
3. Choose and generate the layout with `doe-designs` (or `randomization-blocking` and `batch-design` for omics). Give the seed to the person who will hold the allocation, not in the plan text.
4. Get the sample size or precision from `power-analysis` (omics) or `clinical-biostatistics` (trials), with the code shown, the assumptions stated, and a sensitivity table over the uncertain inputs. Parameters that are not known come from a pilot, a cited study, or are left as a stated range, never from memory.
5. Run the review list below on your own draft and fix what it finds, then say which findings remain.

## The fields that decide whether the plan works

- **Decision and estimand.** What will be done differently depending on the result, and the exact quantity being estimated (difference in means, hazard ratio, a dose that reaches a target). An experiment that cannot change a decision is not worth its cost.
- **Unit and replicate.** The unit that receives the condition, and the level at which a repeat is independent. Count n at that level, not at the level of the measurements.
- **Primary endpoint, timing, smallest worthwhile effect.** One primary endpoint, measured at a stated time, with the smallest effect that would matter in practice, written before the data.
- **Controls.** Name the positive control (shows the assay can detect an effect), the negative or vehicle control (shows what no effect looks like) and a sham or benchmark where the handling or a competing method needs one.
- **Allocation.** Randomisation method, blocks or strata, concealment of the schedule, who is blinded and how blinding is kept. State which of these cannot be done and what that costs.
- **Replication and batches.** Number of independent replicates, how samples are spread over days, plates, operators and instruments, and the plate map or run order rule.
- **Eligibility and quality gates.** Inclusion and exclusion rules fixed in advance, and the quality checks that decide whether a sample or run is analysed. A sample cannot be dropped for a reason that was not written here.
- **Stopping rules.** Futility, harm and any interim look, with the correction for repeated looks (see `references/sequential_and_adaptive.md` in `doe-designs`).
- **Analysis plan.** The model, the contrast tied to the estimand, how multiple endpoints or comparisons are controlled (`multiple-testing`), how missing data and failed runs are handled, and which results would count as no effect, a positive effect or an inconclusive result.
- **Feasibility, safety, ethics, limits.** Materials, time, cost, approvals, hazards, and what the experiment will still not be able to say.

## Review list: features that stop an experiment from answering

Run it on every plan, including one a person brings you.

- The unit of analysis is smaller than the unit of treatment (pseudoreplication).
- A nuisance factor is aligned with the condition (all treated on one day, all controls on one plate).
- No control that could show the assay working, or the endpoint chosen after seeing data.
- The smallest worthwhile effect is below what the stated n can detect, or n was chosen by convention.
- Several primary endpoints with no multiplicity plan; exclusions not written in advance.
- Allocation can be guessed by the people who enrol or measure.
- The estimand named in the aim differs from what the analysis estimates.
- A fractional or screening design whose aliasing hides the effect the question depends on.

## Say what kind of statement each line is

Mark each substantive statement as observed (from a file, a result or a source you read), inferred (reasoned from what was observed) or recommended (a choice you suggest). Never invent a file, a result, a citation or a check you did not run. When evidence is missing, name the blocker, say how it limits the plan and give the most useful next check.

## Output

A plan in the template's order; then a short list headed "Open questions and blockers"; then "Review findings" from the list above. Keep the document in the person's files (a new file, not an overwrite), and keep any seed or allocation table out of it.

## Sources

The plan outline and the habit of marking evidence are adapted from the experiment-designer persona in K-Dense BYOK (`server/src/agent/subagents.ts` at 6a55f5ce, MIT), rewritten and extended for Biorouter. See `LICENSE-UPSTREAM` and `PROVENANCE.md`.

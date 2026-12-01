<!-- Adapted for Biorouter from K-Dense-AI/k-dense-byok, server/src/agent/subagents.ts (the statistical-reviewer
     persona and the shared reviewer contract) at commit 6a55f5ce6f4bd9ac7ff75d01ec20d7f27073a9f0. Licence: MIT,
     Copyright (c) 2026 K-Dense; authors Aubrey M. Brueckner, Darshil Patel, Yuhuan He and Timothy Kassis (CITATION.cff).
     Licence text is in LICENSE-UPSTREAM at the skill root. Changes: the persona prompt became a review procedure for a
     person or a Biorouter subagent; the critique order was made explicit; the three-way verdict, the report layout
     and the privacy rules were written for Biorouter. The BYOK agent files, verifier routing and sandbox runtime were not taken. -->

# Reviewing an existing analysis

Use this when someone hands you finished or half-finished work (a script, a notebook, a results table, a draft
paragraph) and asks whether the statistics hold up. The job is to say what the evidence can and cannot support,
not to rewrite the analysis. Do not edit the person's files unless they ask for fixes. An independent review is
the point: a review by whoever wrote the analysis is a self-check, so say so when that is the situation.

Read everything locally. Data under review may be sensitive; do not paste rows or identifiers into outside
services, and quote only what a finding needs.

## Critique order

Work down this list. Stop and write up a defect as soon as it changes the conclusion; keep going for the rest.

1. **Question, estimand, unit, scope.** What is the scientific question? What exactly is estimated (an average
   effect, a hazard ratio, a prevalence), in whom, and over what scope? What is the unit of analysis, and what
   was the unit of replication? What does the claim say it applies to?
2. **How units got into the analysis.** Cohort construction, inclusion and exclusion, selection on something
   caused by the outcome, linkage, dedup. Missing data: how much, which mechanism was assumed, what was done
   (`references/missing-data.md`).
3. **Independence and clustering.** Repeated measures, shared donors, litters, sites, families, time series
   treated as independent. Is the standard error computed at the level that was replicated?
4. **Model or test, and its assumptions.** Does the model match the outcome type and design? Were the assumptions
   checked against this data (residuals, dispersion, proportional hazards, overlap)? Is the functional form
   reasonable? Is the model the field's standard one?
5. **Multiplicity, selection and stopping.** How many tests were run, and how many does the report show? Were
   the hypotheses fixed before looking? Variable, transformation or subgroup chosen after seeing results; optional
   stopping; an exploratory finding written as confirmatory (`references/reporting-conventions.md`).
6. **Effect sizes and uncertainty.** Estimates with intervals in the outcome's units? Intervals of the right
   kind? A p-value alone, or a "significant" versus "not significant" contrast read as a difference?
7. **Diagnostics and sensitivity.** What if the outliers, the covariate set, the family or the prior changed?
   Was any sensitivity analysis run, and does the conclusion survive the plausible alternative?
8. **Power and precision.** Was the study able to detect what it claims to have excluded? An interval, not a
   post hoc power figure, shows what a null result rules out.
9. **Claims against results.** Does every sentence in the text match a number in the output? Causal language
   without a causal design; "no effect" from a wide interval; a number in the text that differs from the table.

Recompute key quantities from the data rather than trusting the printed output, inspect model diagnostics, and when
a suspected defect is cheap to test, test it: a quick simulation (`references/simulation-studies-ademp.md`), a refit with the
clustering handled, a permutation check. Never invent files, results or checks, and say when something was not run.

## A three-way verdict

Close with one of these, in these words, and a sentence of reasons:

- **Invalid for the claim.** A defect changes the conclusion: the wrong unit of analysis, ignored clustering that
  shrinks the standard error by a large factor, selection on the outcome, a test that does not match the design,
  a number in the text that the output does not support.
- **Valid but fragile or underpowered.** Nothing is wrong enough to overturn the conclusion, but it depends on a
  choice the data do not decide, or the precision cannot support what is claimed. Say which choice, or how wide
  the interval is.
- **Sound for the claim as scoped.** The analysis supports the claim stated, within the scope stated. Say what
  scope that is, and list residual risks and anything not examined.

The distinction between the first two matters: an invalid analysis must be redone; a fragile one needs a
sensitivity analysis or more data, and can be reported with its limits.

## Findings, in severity order

Group findings as critical, major and minor, most severe first. For each: the exact location or the quoted
claim, the failure mode, the likely effect on the conclusion, the check you ran (or that you did not run it),
and a concrete fix. Keep confirmed defects apart from risks that still need a test. If you find no material
defect, say so plainly and list the residual risks and the parts you did not look at. Evidence about what the
analysis does, what you inferred and what you recommend are different things; label them.

Critical means the conclusion is wrong or unsupported. Major means the result could change under a reasonable
alternative, or a required check is missing. Minor means clarity, reporting form or a harmless inconsistency.

## Keeping the review honest

- Stay on inference for the analysis you were given. Flag a consequential design problem in a line, but do not
  grow into a full methods review of the study.
- A reviewer works from the files and the stated question, not from the author's account of why it should pass.
  If the person gives their reasoning first, read the code and output before the explanation.
- When something about the data or the question is unclear, ask one precise question rather than guessing.
- Bayesian analyses add: prior predictive and posterior predictive checks, convergence, power-scaling sensitivity,
  and what the intervals are conditional on (`references/bayesian-workflow-guardrails.md`).

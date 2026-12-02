# ARRIVE 2.0 mapped to manuscript sections

> **What this is.** Where each of the 21 ARRIVE 2.0 items belongs in a manuscript and what the text must hold.
> **Status:** Current, 2026-12-01.
> **Audience:** the agent and the author.

ARRIVE 2.0 (Percie du Sert et al., 2020, PLoS Biol 18(7):e3000410) has the Essential 10, the
minimum a reader needs to judge reliability, and the Recommended Set, which adds context. Item
numbers and names follow arriveguidelines.org (read 2026-12-01). The item checklist with published
item text is `replication-package-audit/checklists/ARRIVE_2.md`; use it to mark each item
`PRESENT`, `PARTIAL` or `MISSING`, with its location. This file adds the mapping and the content
cues. Report per experiment where the guideline asks for it.

## Essential 10

| # | Item | Manuscript section | The text must hold |
|---|---|---|---|
| 1 | Study design | Methods | Groups compared, controls (or why none), the experimental unit |
| 2 | Sample size | Methods | Number of units per group and total, how the number was decided, the calculation if any |
| 3 | Inclusion and exclusion criteria | Methods | Criteria for animals and data, whether set in advance, and numbers excluded per group in Results |
| 4 | Randomisation | Methods | Whether and how animals were allocated, with the method and any stratification; what else was randomised (order, cage position) |
| 5 | Blinding | Methods | Who knew the allocation at each stage and how masking was kept |
| 6 | Outcome measures | Methods | Primary and secondary outcomes, how and when measured, and which was primary |
| 7 | Statistical methods | Methods | Tests, software, the unit of analysis, assumption checks, handling of missing data and multiplicity |
| 8 | Experimental animals | Methods | Species, strain, sex, age or weight, source, genetic background and health status |
| 9 | Experimental procedures | Methods | What was done, how, when, where and why, including drugs, doses and routes, with enough detail to repeat it |
| 10 | Results | Results and figure legends | For each analysis, the summary with the measure of variability and the effect size with its interval, and the number analysed in each group |

## Recommended Set

| # | Item | Manuscript section | The text must hold |
|---|---|---|---|
| 11 | Abstract | Abstract | Species, key methods, main findings |
| 12 | Background | Introduction | Scientific background and rationale, and why the animal model fits |
| 13 | Objectives | Introduction | Aims, hypotheses, and the primary and secondary objectives |
| 14 | Ethical statement | Methods | The committee that approved the work, the reference number, and the guidelines followed |
| 15 | Housing and husbandry | Methods | Housing, lighting, temperature, bedding, enrichment, diet, access to food and water, and health monitoring |
| 16 | Animal care and monitoring | Methods | Welfare monitoring, supportive care, humane endpoints, adverse events, and the fate of animals |
| 17 | Interpretation and scientific implications | Discussion | Interpretation in light of the aims and the limits, including bias and imprecision |
| 18 | Generalisability and translation | Discussion | How the findings may apply to other species or settings |
| 19 | Protocol registration | Methods | Whether the protocol was registered, where, and when |
| 20 | Data access | Availability statement | Where the data and code are, or why not |
| 21 | Declaration of interests | End matter | Funding and conflicts of interest |

## Workflow

1. Mark each item against the manuscript, per experiment, using the shared checklist.
2. For each `PARTIAL` or `MISSING` item, say which section should carry it and what it needs.
3. Check the numbers: groups, animals started, animals analysed and exclusions must agree across
   Methods, Results and legends.
4. Ethical statement: record the approval number and committee only as the author states them.
5. Report the tally of items by status. Do not claim the paper complies with ARRIVE.

## Related documentation

- `../SKILL.md`
- `rigour-design.md`
- `sources.md`

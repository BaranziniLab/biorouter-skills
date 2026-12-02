# FAERS caveats and study design

> **What this is.** Why a spontaneous report signal is a hypothesis, which biases to name for a given drug and reaction, what to declare before looking at any count, and the wording for each level of claim.
> **Status:** Current.
> **Audience:** an agent using the drug-safety-pharmacovigilance skill.

## Caveats to apply and name

FAERS collects reports that a manufacturer, a clinician, a pharmacist or a member of the public chose to send. Name the ones that plausibly matter for the question, not all of them as boilerplate.

| Caveat | What it does to a number |
|---|---|
| Spontaneous and stimulated reporting | Only some events are reported, and reporting rises after safety alerts, publicity, litigation and new-drug attention. Rates of reports are not rates of events. |
| No exposure denominator | The database has no count of people who took the drug, so no incidence or risk can be computed from it. |
| Duplicates and follow-up versions | One case can appear as several reports or versions, which inflates `a` and the totals. |
| Notoriety and Weber effects | A drug under scrutiny gets more reports of the scrutinised reaction, and reporting is often highest in the first years after approval. A window that mixes launch years with later years mixes reporting regimes. |
| Masking | A drug with very many reports of a reaction can hide the signal of another drug for the same reaction by raising the background. |
| Confounding by indication and by co-medication | People take a drug because of a condition that can itself cause the reaction, and many reports list several drugs. The reaction may belong to the disease or to another product. |
| Many drugs and many reactions in one report | A report does not say which drug caused which reaction. Restricting to a suspect role helps and also drops information. |
| Name matching | Brand, generic and salt names, spelling variants and combination products mean a name search misses or merges reports. A report whose drug carries no harmonised name can still be about that drug. |
| Coding | Reactions are MedDRA preferred terms chosen by the reporter's coder. A clinical concept can sit under several terms, and grouping them is a declared choice. |
| Multiple testing | Screening many reactions or drugs produces false alarms by chance. A shortlist from a screen is hypotheses, and the number screened must be reported. |
| Source differences | A manufacturer-sourced report and a consumer report differ in quality and detail. Reports from outside the United States are in FAERS too. |

## Declare before counting

Write these down first, and change them only by starting over and saying so. Nothing after the first count may depend on a choice that was not declared here.

1. **Source and extraction date.** The database or tool, the route, the exact date of every retrieval.
2. **Drug definition.** Active ingredient or class, every name included, the comparator products if any, and why that comparator.
3. **Window.** Start and end dates, matched to when the product was on the market. Consider whether a launch period should be separated.
4. **Reaction definition.** One preferred term or a listed set, and how the set was chosen. State that the hierarchy was supplied by you, not by the API.
5. **Case definition.** All reports or serious only; suspect-drug rule; whether reports listing other suspect products are kept or dropped; duplicate handling.
6. **Subgroups.** Indication or sex or age groups, only if the field is available through the tools and the groups are declared.
7. **Statistic and rule.** Which measures, which threshold convention, and the labels "nominal" and "stronger" used in tables, with the exact cutoffs, written before any result.
8. **Dependencies.** Every later step names the earlier declaration it needs. A subgroup result with no subgroup declaration, a comparator result with no declared comparator, or a "strong signal" with no declared cutoff is a defect: remove the result or go back and declare.

## The claim ladder

| Rung | Evidence needed | Wording to use |
|---|---|---|
| Descriptive | Counts of reports with filters and dates | "N reports in this window named the drug and the reaction." |
| Reporting signal for review | A complete table and a measure meeting the declared rule | "The reaction was reported disproportionately for the drug in these reports. This is a hypothesis." |
| Comparator-qualified | The same against a declared comparator | "Compared with [comparator], the reporting ratio was ..." |
| Prioritised for follow-up | A ranking by a rule declared in advance, with reasons | "These reactions are the best candidates for case review or for another data source, because ..." |

Never use: causes, risk of N%, incidence, safe, riskier than, ranking of risk, "confirmed". A claim above the descriptive rung needs the four counts, the table, the date and the caveats that apply. Moving up from a signal to a causal or clinical claim needs other evidence (case review, controlled data, mechanism), which this skill does not supply.

## Reading list for a design

Evidence for a design comes from the methods literature (the papers in `disproportionality.md`, the CIOMS Working Group VIII report on signal detection, and Hauben and Aronson on what a signal is) and from precedent studies of the same drug class. Two references for the design itself: CIOMS Working Group VIII, Practical Aspects of Signal Detection in Pharmacovigilance (Geneva: CIOMS; 2010), and Hauben M, Aronson JK. Defining "signal" and its subtypes in pharmacovigilance based on a systematic review of previous definitions. Drug Safety 2009;32:99-110. Cite only references you have checked against a DOI or PMID. If you cannot verify one, name the evidence gap instead of citing it.

## Review the design before reporting

Answer these in the write-up:

- What is the strongest part of the design, and what assumption would hurt it most if wrong?
- Where is a false alarm most likely to enter (duplicates, launch-period reporting, indication, co-medication)?
- Which result is easiest to over-read, and what sentence guards against that?
- What would a reviewer challenge first, and what is the fallback if the signal disappears under a stricter case definition or a different comparator?

## Related documentation

- `disproportionality.md`, `openfda-access.md`, `labels-recalls-shortages.md`

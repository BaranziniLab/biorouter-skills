# Process contracts for a review run by an agent

> Original wording, adapted in structure from pinjun99's systematic-review-skills (Apache-2.0,
> Copyright 2026 Ooi Pin Jun; see `LICENSE-UPSTREAM` and the carried NOTICE). Nothing in it
> requires running that project's code.

A review run in a chat has many hands: you, the person, subagents, scripts. These contracts keep
the hands from contradicting one another.

## Five human milestones

The person approves in chat at five points. Between them the work runs on without asking.

| Milestone | Binds | Unlocks |
| --- | --- | --- |
| M1 Protocol | Question, eligibility, outcomes, planned analyses, codes | Searching |
| M2 Search | Final strings, sources, dates, counts, de-duplicated set | Screening |
| M3 Selection | Included studies, one reason per excluded report, retrieval failures | Extraction |
| M4 Evidence and synthesis plan | Extraction table, appraisal, how each outcome will be synthesised | Final results |
| M5 Package | The manuscript, tables, figure and supplement | Submission |

Each approval records who approved, when, and a digest of the exact subject approved. Approvals are
recorded by the host in the chat, never created by a script or typed into a file by the agent.
A change to a bound subject invalidates the approval and only the work that depends on it.

## States

| State | Meaning |
| --- | --- |
| READY | Validated; may continue without a scheduled approval. Never holds an unresolved issue |
| NEEDS_HUMAN | Blocked on a scientific exception or a milestone |
| APPROVED | The person approved this subject |
| SUPERSEDED | Kept for history, no longer current |

## Rules that hold in every phase

- Give every study and every report a stable identifier that survives every phase. A study can have
  several reports; count each separately in the flow.
- **A report that cannot be retrieved is an access outcome, never an exclusion.** Record it in its
  own column. It is not a scientific reason.
- Use one primary exclusion reason per record or report. Stop assessing criteria once exclusion is
  established.
- Evidence tiers for a decision:
  - Tier 0: a structured record, no quotation, for routine inclusions.
  - Tier 1: one decisive, verified span for an exclusion; a full-text exclusion also names a page,
    section, table or figure.
  - Tier 2: precise evidence for uncertain or consequential decisions.
- Send to a person: disagreement, a missing abstract, several plausible readings, low confidence,
  conflicting sources, poor text extraction, a protocol deviation, and any consequential doubt.
- Never exclude, include or change a method because of the direction or significance of a result.
- Hash a milestone subject and the final dataset. Do not hash every draft.
- When something is corrected, register it against the record that owns it and re-run only the
  work that consumed that record. A corrected sentence does not invalidate extraction data. A
  corrected study value invalidates the analyses and claims that used it.

## Phase map

| Phase | Input | Output | Done when |
| --- | --- | --- | --- |
| Protocol | Question | Registered protocol, eligibility, closed code list | M1 approved |
| Search design and execution | Protocol | Strings per source, dates, hit counts | Counts logged for every source |
| De-duplication | Raw records | One record per report | Duplicates counted and listed |
| Title and abstract screening | De-duplicated set | Decisions with reasons | Audit script passes |
| Retrieval | Records to read in full | Reports, retrieval failures | Every sought report has an outcome |
| Full-text screening | Reports | Included studies, one reason per exclusion | M3 approved |
| Extraction | Included studies | Table with source locator for each value | Second extractor or checker agrees |
| Risk of bias | Included studies | Judgment per domain per study | Each judgment cites the report |
| Synthesis plan | Extraction and appraisal | Route per outcome, fixed before results | M4 approved |
| Synthesis | Plan and data | Pooled or structured results | Checks in the pipeline guide pass |
| Reporting | Everything above | Manuscript, flow, tables | Claim ledger reconciles |
| Independent check | Package and source records | Findings against owning records | No unresolved finding; M5 approved |

## Synthesis route

Decide the route for each outcome group at M4 and write why: meta-analysis, another quantitative
synthesis, structured synthesis (SWiM), evidence map, or no synthesis. For each nontrivial group
write a short codebook with an inclusion rule, an exclusion rule, a negative example and states that
must stay apart ("not reported" is never "no harm observed"). Amend the route afterwards only for a
property of the evidence that could not have been foreseen, and record the reason, date, who
decided and whether results had been seen.

## Reporting package

- Pick the reporting guideline and the journal's rules first.
- Get the person's approval of a short blueprint (what each section is for, how the Discussion is
  organised) before drafting.
- Keep working language out of the manuscript: no phase names, control identifiers or audit
  vocabulary, except a truthful disclosure of AI use.
- Keep a claim ledger for published numbers, primary outcomes, certainty statements, deviations,
  major limitations and conclusions only. Use `claim-evidence-integrity` for the ledger and for
  every reference.
- Call a reconciled draft "technically checked, ready for author review" until the person approves.

## Independent check

A fresh subagent, at the same or a higher privacy tier as the chat, receives only the package and
the source records, never your reasoning. It checks every published number, outcome, certainty
statement, deviation and flow count against its source, takes a reproducible sample of routine
claims, checks consistency across text, tables, figure, supplement and declarations, and registers
each finding against the record that owns it with a severity. It does not rewrite.

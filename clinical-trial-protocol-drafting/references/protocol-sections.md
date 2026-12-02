# Protocol section map

> **What this is.** What each section of the NIH and FDA clinical trial protocol template must
> say, who supplies the content, and the checks to run on the draft.
> **Status:** Current.
> **Audience:** the agent.

The template is the NIH and FDA suggested format for phase 2 and 3 trials of a drug, biologic or
device run under an IND or IDE. It asks for every section, in the same order; a section that does
not apply stays in with the words "not applicable" and a reason. This map is the skill's own
description of the template's structure. It does not reproduce the template. Tell the person to
use the current template from the NIH or FDA, or their institution's own, as the formatting
source, and to check that the section numbers below still match it.

Use `[TBD: owner]` for any fact the person has not supplied. Owners: investigator, clinical
lead, biostatistician, regulatory, pharmacy, IRB, sponsor. Write instruction text of the
template nowhere in the draft.

## Front matter

Title, protocol identifier, version and date, sponsor and funder, and the signature page are the
sponsor's. Fill only what the person gives. The statement of compliance names the standards the
study will follow (the human subject regulations, the good clinical practice guideline the
sponsor adopts, and the IND or IDE rules); write the names the person's regulatory lead confirms,
and `[TBD: regulatory]` otherwise.

## Sections

| No. | Section | What it must state | Who supplies |
|---|---|---|---|
| 1.1 | Synopsis | A one-page summary matching the rest of the draft, written last | drafted from the other sections |
| 1.2 | Schema | The study flow from screening to end of follow-up as a diagram in text | investigator |
| 1.3 | Schedule of activities | A table of visits against procedures, matching section 8 | investigator, clinical lead |
| 2.1 to 2.2 | Rationale and background | The unmet need, the intervention, what earlier studies showed, with sources read in this run | investigator |
| 2.3 | Risk and benefit | Known and potential risks, benefits, and the balance, from the person's documents | clinical lead |
| 3 | Objectives and endpoints | Primary, secondary and exploratory objectives, each with an endpoint and its justification, in one table | investigator, biostatistician |
| 4.1 to 4.4 | Overall design, rationale, dose justification, end of study | Design type, arms, allocation, blinding, why this design, why this dose or setting from named documents, the definition of the end of the study | investigator, pharmacy |
| 5.1 to 5.5 | Population | Inclusion and exclusion criteria, lifestyle considerations, screen failures, recruitment and retention | investigator, clinical lead |
| 6.1 to 6.5 | Intervention | Description, administration, acquisition and accountability, packaging and labelling, storage, preparation, randomisation and blinding, compliance, concomitant therapy and rescue | pharmacy, clinical lead |
| 7 | Discontinuation | Stopping the intervention, leaving the study, loss to follow-up | investigator |
| 8.1 to 8.2 | Efficacy and safety assessments | Each assessment, when, how, by whom | investigator, clinical lead |
| 8.3 to 8.4 | Adverse events and unanticipated problems | Definitions, classification, follow-up, reporting. See `safety-and-oversight-sections.md` | clinical lead, regulatory |
| 9 | Statistical considerations | Hypotheses, sample size, analysis populations, analyses, interim analyses, subgroups. See `statistics-handoff.md` | biostatistician |
| 10.1 | Regulatory, ethical and oversight | Informed consent process, closure, confidentiality, future use of data and specimens, roles, safety oversight, monitoring, quality, data handling, deviations, publication, conflicts of interest | sponsor, IRB, investigator |
| 10.2 to 10.4 | Additional considerations, abbreviations, amendment history | Anything extra, an abbreviation list, a table of changes by version | sponsor |
| 11 | References | Only sources retrieved in this run, or `[TBD]` | from `research-notes.md` |

## How to write each section

- State what is planned in the future tense, in short plain sentences. Define each term once.
- Do not paste example text from any template. Write from the person's facts.
- Put numbers only when the person or a returned calculation supplies them. Never round up a
  number to look complete.
- Give the endpoint, its timing and its measurement method in section 3 once, and refer to it by
  name elsewhere, so a later edit cannot split it.
- Write each eligibility criterion as one testable statement. Never write a criterion that no
  assessment in section 8 can test.
- Where the template points to a policy of the sponsor or institution, name the policy and mark
  `[TBD: sponsor]` when the person has not given it.

## Checks before hand-over

1. Every template section is present, or present as "not applicable" with a reason.
2. Each objective has an endpoint, each endpoint has an analysis in section 9, and each
   assessment in section 8 appears in the schedule of activities.
3. The synopsis matches the body on design, population, intervention, endpoints, sample size and
   duration.
4. Inclusion and exclusion criteria match the stated population and can be tested.
5. Every identifier cited appears in `research-notes.md`.
6. No dose, window, threshold or number appears that the person or a retrieved record did not give.
7. Every `[TBD]` is in `open-items.md` with an owner.
8. The hand-over text says the draft is unreviewed and names the experts who must review it.

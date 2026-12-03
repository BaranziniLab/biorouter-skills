# Data sources, cohort definitions and governance

## Choose the source by what it captures

| Source | Often captures well | Often weak or missing |
|---|---|---|
| EHR | Labs, vitals, clinician-recorded diagnoses, timing within one health system | Care outside the system, whether a prescription was filled or taken, uniform coding between sites |
| Claims | Billed encounters, procedures, dispensed drugs, utilisation over time across providers | Clinical severity, symptoms, most lab values, chart-level adjudication |
| Registry | Disease or procedure specific structured variables, curated outcomes | Care outside the registry, broad comorbidity, full medication history |

State why the source fits the exposure and the outcome, not why it was convenient, and state its main
gaps. Linked sources count as linked only if the person says so or the data dictionary shows it. A
mortality source, a pharmacy source and a second health system are all unverified until stated.

## Cohort definitions on OMOP

For UCSF data, use the UCSF OMOP extension before the UCSF Clinical Data Warehouse extension. The
OMOP copy is de-identified and covers what a design usually needs: conditions, drugs, procedures,
measurements, visits and observation periods. The warehouse is identified and also holds notes and
imaging, so it needs the extra approvals for identified data and a reason the OMOP copy cannot serve.

Rules for either:

- Run nothing until the person approves the exact query text. Schema and concept lookups first, then
  aggregate counts.
- Counts only come back to the chat. No rows, no free text from notes.
- Both extensions are private-tier, so using one makes the chat private. Do not work around that, and
  de-identify before a table goes anywhere else (`phi-deidentification`).
- Define the cohort by concept sets, not hand-typed codes: record every concept set with its
  vocabulary, the vocabulary release or version, the inclusion and exclusion logic (descendants, domain,
  whether source codes were mapped), and the date it was built. A change in the vocabulary version can
  change a cohort.
- Use the observation period to require enough look-back before time zero for the washout and
  confounder windows. People with no observed history before time zero are not new users.
- Write the attrition table: the count at each eligibility step in order, with the step that removed
  them. Report it in the paper, with small cells handled as below.

## Code lists

Keep each code list as a file in the project folder with its name, purpose (eligibility, exposure,
outcome, confounder, negative control), vocabulary, version, build date, who reviewed it and any
published validation. If validation is not published, say it is unverified. Never claim a code set is
valid because it is common.

## Governance line

Every design records:

- the IRB or privacy board determination (approved, exempt, or a not-human-subjects decision);
- the data use agreement or terms for the source, and whether it limits what leaves the environment;
- whether the source is identified or de-identified;
- the minimum necessary data: only the variables and years the design needs;
- the small-cell rule for anything exported.

If one is pending or unknown, the design can proceed on paper, but no data are touched. The IRB
submission, consent text and data security plan belong to `human-subjects-research-protocols`.

## Small cells

In anything written for export, a count of 1 to 10 shows as "fewer than 11", and any cell that could be
recovered by subtraction from a total or an adjacent cell is also hidden. Eleven is a common
convention. Confirm the rule against the site policy and each data source's agreement before writing it
as the rule, and record the threshold chosen in the protocol table so the checklist script can check it.
Percentages with a small denominator reveal the count and are treated the same way.

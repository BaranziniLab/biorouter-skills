# PyHealth task definitions and what each one leaves out

> **What this is.** A short map of the prediction tasks PyHealth defines, what each one means, and the leakage and label problems to check before you use one on a real cohort.
> **Status:** Current. Written for Biorouter, 2026-12. Task behaviour is as K-Dense checked it against PyHealth 2.0.2; Biorouter has not re-run it.
> **Audience:** anyone starting a clinical prediction project on MIMIC, eICU or OMOP data with PyHealth.

Adapted from the PyHealth skill in K-Dense's Scientific Agent Skills (MIT, K-Dense Inc.). See PROVENANCE.md and LICENSE-UPSTREAM. PyHealth's interface changed between version 1 and version 2: do not mix `Visit`-style examples from the old interface with the event-based API of 2.x, and read the installed version before trusting this table.

A task name identifies code, not proof that its cohort and outcome fit your question. Before you train, print the task's input and output schema and run it on a handful of patients to see the raw samples.

## Pipeline

PyHealth runs `dataset -> task -> model -> trainer -> metrics`. A task turns each patient's records into samples with a declared input schema and output schema. Everything you decide about the cohort (who is in, when the prediction is made, what counts as the outcome) is in the task, so review it as you would a study protocol.

## Common clinical tasks

| Task family | Data | What it does, as checked in 2.0.2 |
|---|---|---|
| Mortality, MIMIC-III and MIMIC-IV | MIMIC | Uses the current admission's conditions, procedures and drugs to predict death in the **next** admission. It drops the last admission of each patient and needs a later one. It is not an early-warning model for the current stay. |
| Mortality, eICU and OMOP | matching source | Mortality is defined by that source's own fields, and the label's meaning and missing values differ from MIMIC. They are not interchangeable. |
| In-hospital mortality, MIMIC-IV | labs | Uses selected labs from the first 48 hours for adults with a stay longer than 48 hours, and keeps a lab only if its store time is not after the prediction time. Keep that availability rule. |
| Readmission, MIMIC and OMOP | matching source | A binary label for a return within a window (default 15 days, not a universal 30). The eICU version has a different constructor and no such window. |
| Length of stay | MIMIC, eICU, OMOP | Ten classes: under 1 day, whole days 1 to 7, 8 to 14, and over 14. It uses codes and prescriptions from the whole stay, so using it as an admission-time prediction leaks the future. |
| Drug recommendation | MIMIC, eICU, OMOP | Predicts the current medication set from history. Check the drug vocabulary and what counts as a drug. |
| Diabetic ketoacidosis, ICD coding from notes, EHRShot | MIMIC-IV, MIMIC-III notes, EHRShot | Task-specific cohorts and labels. Discharge-note coding is a documentation task, not risk prediction. |

For the MIMIC mortality, readmission and length-of-stay tasks, load the three tables the task reads (diagnoses, procedures and prescriptions). A missing table can drop every admission silently.

## Signals, images, text and other tasks

PyHealth also defines tasks for sleep staging on SleepEDF, EEG event and abnormality classification, chest X-ray classification (binary and multilabel), clinical-note classification and de-identification, ClinVar and COSMIC variant tasks, TCGA-PRAD outcomes and several older callable cardiology functions that do not follow the current task schema. K-Dense read these from the source and did not run clinical experiments on them; treat the list as an inventory. For SleepEDF the task keeps six sleep-stage labels and does not merge N3 and N4, so state any remapping you apply and check the channels, sampling rate, annotation boundaries and the grouping of nights by patient.

## Label and cohort problems to check before training

1. **Unknown is not zero.** The next-admission mortality task in the MIMIC-III version treats a missing or invalid future flag as survival. Audit the count of those and drop or model them. A small subclass that keeps the built-in features and filters to a known label is enough for this one problem.
2. **The selected cohort is not your population.** Readmission and next-visit mortality condition on a later admission existing. Patients without one, transfers, overlapping stays and censoring need an explicit decision.
3. **Time of prediction.** Discharge diagnoses and notes are not available early in the stay. Use both the measurement time and the store time of each feature.
4. **Window and class balance.** Print the number of samples, the positives, and the patients. A development subset can produce only a handful of samples and may lack a class, which makes AUC meaningless.
5. **Metric choices.** Pick the metric's averaging rule deliberately, and remember the no-skill value of average precision depends on prevalence, not on 0.5.

## Splits, caches and learned vocabularies

- Partition by patient. A visit-level random split can put one person's admissions on both sides. PyHealth's patient split is random, not chronological or stratified; choose the split that matches the deployment claim and use a time-respecting or site-wise split for a transport claim (`recalibration-and-transportability.md`).
- `set_task` fits processors, including code vocabularies, on the whole cohort before you split. For a strict held-out result, split patients first, fit processors on the training samples only, and reuse them for validation and test. Learned structures such as drug-interaction graphs belong to the training records alone.
- PyHealth caches processed data and does not hash the raw files or your task code. After you change data, a configuration or a task, point to a fresh cache folder.
- Medical-code tables download on first use. Mappings can be one-to-many or empty, so record the coding system version.
- Attention weights and interaction penalties are modelling tools. They do not show causal explanation, prescribing safety or readiness for use.

## Custom tasks

In 2.x a custom task subclasses the base task, declares its schemas and returns a list of dictionaries per patient (an empty list excludes the patient), each holding the patient and record identifiers and every schema field. Query a patient's records with an event type, a time range and filters; the old `visits` and `next_visit` attributes are gone. Define the thresholds, units, missing-value rule, observation window and censoring inside the task. Give a changed task a new cache identity.

## Restricted data

MIMIC and eICU need credentialed access, and their licences usually forbid sending the data to an outside service. Do not paste rows into a chat. Run PyHealth where the data is allowed, and bring only counts and metrics back. For any UCSF patient data, follow the privacy tier of the chat and use `phi-deidentification` on a table before reading it. A PyHealth install and a first run on the public synthetic MIMIC-III set need network access; the data you analyse should not.

## Related documentation

- `reporting-checklists.md`, `sample-size.md`, `recalibration-and-transportability.md`, `time-to-event.md` in this folder.
- `scientific-machine-learning` for the ML frameworks and leakage-safe splits.

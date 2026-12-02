---
name: clinical-ai-modeling
description: "Plan, build and review clinical prediction and risk models on EHR data: cohort and label gates, minimum sample size, validation, calibration and recalibration across sites, time-to-event metrics, fairness and subgroup checks, TRIPOD+AI, TRIPOD-LLM and PROBAST+AI reporting, PyHealth task definitions, and research-only safety limits with no PHI in the chat. Use when users ask about clinical prediction models, risk scores, prognostic or diagnostic models, treatment-response ML, or evaluating a clinical model, including an LLM-based one."
user-invocable: true
license: Apache-2.0 AND MIT
metadata:
  version: "1.2.0"
  origin: "adapted"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Clinical AI Modeling

Use this skill when the core work is a model that predicts something about a patient: its design, sample size, evaluation, transport to another site and reporting. Its output is research output. Mark it research only unless validation, governance and monitoring are documented elsewhere.

## Where this skill stops

| The work is | Use |
|---|---|
| Documents around a model or rule: care recommendations, evidence profiles, decision-logic traceability, treatment-plan or report drafting, release review | `clinical-decision-support-review`. This skill checks the modelling; that one checks the documentation. |
| A patient table that must be de-identified before anyone reads it | `phi-deidentification`. It works on the table before analysis; this skill never receives raw identifiers. |
| A finished clinical document that must be checked for identifiers | `clinical-decision-support-review` |
| Trial analysis, survival plans for a trial, Kaplan-Meier, log-rank, power for a trial | `clinical-biostatistics` (its survival-analysis and sample-size parts) |
| Survival and other ML models for omics or biomarker panels | `machine-learning` (its survival-analysis, model-validation and biomarker parts) |
| ML frameworks, leakage-safe splits and evaluation mechanics in general | `scientific-machine-learning` |
| Imaging models on pathology slides or microscopy | `biomedical-imaging-pathology`, then back here when the model predicts a clinical outcome |
| Effect of a treatment, not a prediction | `causal-identification-gates` or `causal-heterogeneity-policy-learning` |

## Intake

Collect:

- Clinical task: diagnosis, prognosis, readmission, mortality, treatment response, phenotyping, summarization or triage.
- The decision the prediction would inform, who would use it and when.
- Cohort definition, index time, prediction time, horizon and outcome definition.
- Data source: OMOP, FHIR, CDW, claims, notes, imaging, labs, vitals, medications or multimodal data.
- De-identification and PHI constraints, and the privacy tier of the chat.
- Model type and evaluation target.
- Deployment status: research prototype, retrospective validation, prospective validation or operational decision support.

## Cohort and label gates

1. Define index time before features.
2. Prevent label leakage from future notes, orders, procedures, outcomes or discharge artifacts.
3. Capture inclusion and exclusion criteria and censoring.
4. Preserve code sets and vocabulary versions.
5. Separate development, validation and external test cohorts, and say whether the split is by patient, time or site.
6. Treat an unknown outcome as unknown, not as zero. Count how many there are.

PyHealth tasks bake these decisions in. Read `references/pyhealth-tasks.md` before you rely on a named task.

## Sample size

Do not justify a sample with events per variable. Compute the minimum for the planned number of candidate parameters, the outcome frequency and an anticipated R squared, and report the range. `references/sample-size.md` explains the Riley criteria, and `scripts/sample_size.py` reproduces the closed forms for a binary outcome. Use the R package pmsampsize for time-to-event outcomes and for any number that goes into a protocol.

## Evaluation gates

- Discrimination: AUROC and AUPRC where appropriate, with intervals. For censored outcomes, use the censoring-aware metrics in `references/time-to-event.md`, with the time unit and the direction of the score stated.
- Calibration: curve, slope, intercept and observed-over-expected ratio, before any threshold or net-benefit claim. `scripts/calibration_check.py` computes them.
- Clinical utility: decision curves or threshold-specific confusion matrices at thresholds chosen for clinical reasons beforehand, and only for a model with acceptable calibration.
- Fairness and subgroups: site, race and ethnicity, sex or gender, age, insurance, language and disease severity where available, with calibration in each group and the precision each group's size allows.
- Robustness: temporal validation, site validation and missingness stress tests.
- Explainability: supporting evidence only, never proof of safety.

## Transport to another site or period

A good result at one hospital does not carry to the next. Check mean and weak calibration in each new setting, ask whether the cohort or the coefficients differ, update the model only with enough local events, and score any update on separate data. Version every updated model. See `references/recalibration-and-transportability.md`.

## Reporting and appraisal

Report with TRIPOD+AI. Use TRIPOD-LLM when a language model is the thing under study. Appraise bias and applicability with PROBAST+AI. `references/reporting-checklists.md` is the working guide to all three. Leave an item you cannot answer in the output as an open gap.

## Scripts

All use the Python standard library, read at most one local file and make no network calls. Run them as `python3 -I scripts/<name>.py`, and give each `--selftest` to run it on invented data.

| Script | Does |
|---|---|
| `scripts/sample_size.py` | Minimum sample under the three Riley criteria for a binary outcome |
| `scripts/calibration_check.py` | O:E ratio, calibration-in-the-large, intercept, slope, Brier before and after an update |
| `scripts/time_to_event_metrics.py` | Harrell and Uno C, AUC at horizons, Brier and integrated Brier, with explicit time units |

## Biorouter routes

- Use `CDWAgent`, `UCSFOMOPAgent` or other BRXT extensions for authenticated data access, in a chat that is allowed to hold the data. Bring only counts and metrics out of a private environment.
- Use `causal-identification-gates` when causal treatment language appears.
- Use `statistical-modeling-bayes` for uncertainty and hierarchical validation.
- Use `claim-evidence-integrity` for manuscripts or model cards.
- Use `regulatory-quality-systems` for SaMD, design controls or audit readiness.

## Safety boundaries

Never present an unvalidated model as clinical advice. Mark research-only outputs clearly unless prospective validation, governance, monitoring and deployment controls are documented. A model's output is not a diagnosis, a dose or an instruction to a patient. Never paste person-level patient rows into a chat that is not approved for them.

## Output shape

Return: task framing, cohort and label definition, sample-size justification, model plan, leakage checks, evaluation table with intervals, calibration and subgroup results, transport plan, reporting checklist status, deployment and safety status, and open validation gaps.

## Reference files

| Need | Read |
|---|---|
| TRIPOD+AI, TRIPOD-LLM and PROBAST+AI as working checklists | `references/reporting-checklists.md` |
| Minimum sample size and validation size | `references/sample-size.md` |
| Calibration, recalibration, dataset shift and multi-site results | `references/recalibration-and-transportability.md` |
| Censoring-aware metrics, time units, score direction, horizons | `references/time-to-event.md` |
| PyHealth task definitions and their label and leakage traps | `references/pyhealth-tasks.md` |

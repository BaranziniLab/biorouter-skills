# Reporting and risk-of-bias checklists for clinical prediction work

> **What this is.** A working guide to three published instruments: TRIPOD+AI and TRIPOD-LLM for reporting, and PROBAST+AI for appraising bias and applicability. It tells you what each one covers and how to run it on a study. It does not reproduce their items.
> **Status:** Current. Written for Biorouter, 2026-12.
> **Audience:** anyone writing up or reviewing a clinical prediction model, including an LLM-based one.

Use the published checklists themselves as the record. Item numbers and wording change between versions, so before you cite an item number, open the current version from the journal or the TRIPOD and PROBAST sites and confirm it. The lists below are organised by what you must be able to say, so they work as a drafting aid and as a review pass.

## Which instrument

| Situation | Use |
|---|---|
| A prediction model built or tested with regression or machine learning, reported in a paper or preprint | TRIPOD+AI (Collins et al., BMJ 2024;385:e078378) |
| A study of a large language model used for a clinical or biomedical task (summarising, coding, triage, question answering, extraction) | TRIPOD-LLM (Gallifant et al., Nature Medicine 2025;31:60-69), a modular guideline whose parts depend on the task |
| Appraising a published model, or auditing your own, for risk of bias, quality and applicability | PROBAST+AI (Moons et al., BMJ 2025;388:e082505), the successor to PROBAST (Wolff et al., Ann Intern Med 2019;170:51-58) |
| Writing the same study for a trial of the model's effect on care | A trial guideline such as CONSORT-AI, not these; route to `clinical-biostatistics` |

TRIPOD+AI replaces TRIPOD 2015 and covers both development and evaluation of a model. If a paper both builds a model and tests it on new data, report both parts.

## Reporting pass (TRIPOD+AI)

Walk a draft through these questions. A "no" is a gap to fix or to state as a limitation.

1. **Aim and setting.** Does the abstract say whether this is development, evaluation or both, the target population, the intended use and the intended user? Is the clinical decision the model would inform named?
2. **Data sources and participants.** Where did the data come from and over what dates? Which eligibility rules applied, and how many people were excluded at each step? Is the data collection design (cohort, registry, routine records, trial) stated? Is the time of prediction defined, so a reader can see what was known at that moment?
3. **Outcome.** How was it defined, who or what assessed it, with what window, and was the assessor blind to the predictors? Are competing events and censoring handled and stated?
4. **Predictors.** Is each predictor defined with its timing and measurement method, including any derived from notes, images or signals? Were any measured after the prediction time or by the outcome process?
5. **Sample size.** What reasoning justified the number of participants and events (see `sample-size.md`)? Reporting events per variable alone is not enough.
6. **Missing data.** How much, by variable; the method used to handle it in development and again at use; and whether missingness could itself carry information.
7. **Analysis, development.** Pre-processing, feature selection, the model family and why, hyperparameter tuning and the data used for it, class imbalance handling, how the data were split or resampled, and the exact code or settings.
8. **Analysis, evaluation.** Which metrics at which horizon: discrimination, calibration (slope, intercept, plot), overall error and, if a threshold is proposed, clinical usefulness with the threshold's reason. Intervals for every metric. Results in prespecified subgroups, and a fairness assessment with the groups and measures named.
9. **Evaluation data.** Was the test set separate from development in time, place or both? Describe how it differs from the development data and from the intended population (see `recalibration-and-transportability.md`).
10. **Results.** Participant flow, characteristics, the full model (coefficients or a way to run it), apparent and corrected performance, and any updating.
11. **Interpretation.** Limitations, what is and is not claimed, and the gap between this evaluation and use in practice.
12. **Open science and governance.** Where the code, the model and the data can be had or why they cannot; funding and conflicts; ethics approval or exemption; and how patients or the public took part, if they did.

## LLM add-on (TRIPOD-LLM)

For a study that uses a language model, add what a reader needs to rerun or doubt it:

- **The model.** Name, version or snapshot identifier, provider, whether weights are open, and the access date. A model name alone is not a version.
- **The task and the reference.** The exact task, the reference standard and who produced it, how many raters, how they agreed, and how disagreements were settled.
- **The prompts and settings.** Full prompt text or its template, system instructions, decoding settings, any retrieval source, the number of runs and how run-to-run variation was handled.
- **The data.** Whether any test text could have been in the model's training data, and what was done about it; how patient text was de-identified and by whom before it reached the model (`phi-deidentification` for tables) and where it was processed.
- **The error profile.** A taxonomy of failures (fabrication, omission, wrong attribution, unsafe advice), their rates with intervals, and an analysis of the worst ones, not only a mean score.
- **Human oversight and deployment.** Who checks the output, what happens when the model is wrong, and whether any of this was tested in the setting it would run in.
- **Equity.** Performance across the groups the language or content might differ for.

## Risk-of-bias pass (PROBAST+AI)

PROBAST organises a model study into domains, and PROBAST+AI extends them for machine learning and for studies that only evaluate. Run it per model and per outcome, and rate each domain as low, high or unclear risk.

| Domain | Ask |
|---|---|
| Participants and data sources | Does the sample represent the target population? Were inclusions and exclusions applied without using the outcome? Is the data source suited to the stated use? |
| Predictors | Were predictors defined and measured the same way for everyone, without knowledge of the outcome, and available at the time the model would be used? |
| Outcome | Is the outcome definition appropriate, applied the same way for all, determined without the predictor values, and measured at a suitable interval? |
| Analysis | Enough events for the number of candidate parameters? Missing data handled sensibly? Selection of predictors by univariable screening avoided? Overfitting and optimism accounted for? Complexities such as censoring and competing risks handled? Calibration and discrimination both assessed? Fairness examined? Is the model that is evaluated the model that is reported? |

Then rate **applicability** separately, domain by domain: would a clinician in your setting be right to apply this model to your patients, given the participants, predictors and outcome used? A study can be low risk of bias and still not apply to you.

State the overall judgement in one line and attach the reason for each domain rated high or unclear. A single high domain makes the study high risk overall.

## How to report this inside Biorouter

- Put the filled checklist in the output of the work, with the item you could not answer listed as an open gap rather than skipped.
- When the study uses person-level clinical data, the checklist holds counts and descriptions only. Do not paste rows into a chat that is not approved for them.
- For the documents that sit around a model (an evidence profile, a decision-logic trace, a release review), use `clinical-decision-support-review`. It checks documentation; this skill checks the modelling.
- For claims in a manuscript that cite the model's numbers, run `claim-evidence-integrity` after the checklist.
- Say plainly in the result that these are research outputs, not clinical advice.

## Related documentation

- `sample-size.md`, `recalibration-and-transportability.md`, `time-to-event.md` in this folder.
- `clinical-decision-support-review` for documentation and release review.
- `claim-evidence-integrity` for checking the numbers in a manuscript.

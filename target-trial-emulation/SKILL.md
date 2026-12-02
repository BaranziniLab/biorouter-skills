---
name: target-trial-emulation
description: "Plans an observational comparative-effectiveness or safety study of treatment strategies in EHR, claims or registry data as the emulation of a target trial (Hernan and Robins). Writes the target trial protocol table first, emulates each element and lists where the emulation falls short, chooses new-user, active-comparator, grace-period and clone-censor-weight designs, plans propensity score and inverse-probability estimation, runs a bias table with the design fix for each bias, plans negative controls and hands quantitative bias analysis to robustness-and-sensitivity-analysis, sets cohort definitions on OMOP before the identified warehouse, and reports to TARGET and RECORD-PE. Use when someone asks whether drug A is better than drug B in health records, how to define time zero or a cohort, or how to avoid immortal time bias. Works from a data dictionary only, never from record-level data. Research and design aid: it never gives patient-level advice."
license: Apache-2.0 AND MIT
compatibility: "Needs only Python 3 for the optional checklist script, which runs offline and reads one JSON file. Cohort counts come from the UCSF OMOP or UCSF Clinical Data Warehouse extension only after the person approves each query."
user-invocable: true
metadata:
  version: "1.0.0"
  origin: "adapted"
  credit: "Adapted from medical-research-skills by AIpoch (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Target Trial Emulation

Use this skill to design, review or report an observational study that compares treatment
strategies in routine-care data: electronic health records, claims or a registry. The method is to
write down the randomised trial you would run if you could (the target trial), then emulate each
part of it with the data you have, and say plainly where the emulation is imperfect (Hernan and
Robins, 2016; Hernan and Robins, *Causal Inference: What If*). The deliverable is a design: a
protocol table, the emulation with its imperfections, the design choices, the estimation and bias
plan, the cohort and governance plan, and a pass, caveat or fail checklist record. It does not fit
the models, run queries on its own, or decide what a person should take.

It is not for interventional trial protocols (use `clinical-trial-protocol-drafting`), for a
randomised trial's analysis (use `clinical-biostatistics`), for prediction models (use
`clinical-ai-modeling`), or for how an effect varies across people (use
`causal-heterogeneity-policy-learning`).

## Data and privacy rules, first

1. **Work from a data dictionary.** The design needs variable names, code sets with their
   vocabulary and version, date ranges as years, and the approvals in hand. Never ask for rows,
   sample records, or a pasted extract. If record-level data appear in a chat that is not private,
   stop using them, say why, and point to a private chat and `phi-deidentification`.
2. **Governance line in every design.** Record the IRB or privacy board determination (or the
   exempt or not-human-subjects decision), the data use agreement or terms of the source, whether
   the source is identified or de-identified, and the minimum necessary data. If any is pending or
   unknown, the design can be written but no data are touched until it is settled. Hand the
   submission itself to `human-subjects-research-protocols`.
3. **No data query without approval.** Run no query unless the person asks for one. With their
   go-ahead, do schema and concept lookups and aggregate counts only, and show the exact query
   text for approval first. Use the UCSF OMOP extension (the de-identified copy) before the UCSF
   Clinical Data Warehouse extension (identified data, notes and imaging). Use the warehouse only
   when the design needs what the OMOP copy lacks and the person confirms the approvals for
   identified data. No row-level extraction and no clinical-note text at the design stage.
4. **Counts only in the chat.** Bring back counts, balance statistics and effect estimates, never
   records. Anything written for export (a memo, slide, draft or post) shows counts of 1 to 10 as
   "fewer than 11" and also hides any cell that can be recovered by subtraction. Eleven is a common
   convention: confirm the threshold against the site policy and the data agreement.
5. **De-identify before anything leaves a private chat.** A table that leaves a private chat goes
   through `phi-deidentification` first.
6. **Never invent what the data hold.** Do not assume a field, a linkage, follow-up completeness,
   coding validity or a mortality source unless the person states it or the data dictionary shows
   it. Treat unstated linkage as unverified. Do not invent code-validation studies, event rates,
   guideline support or citations.

## The workflow

1. **Fit.** Decide whether the question is descriptive, associational or causal-leaning, and
   whether target trial emulation applies. Say one of: recommended, partly approximable (name what
   cannot be emulated), or not appropriate (for example no treatment strategy, no way to set time
   zero, or a question that needs randomisation). A longitudinal study is not an emulation by
   itself. See `references/protocol-table.md`.
2. **Write the target trial protocol table before opening data.** Eligibility, treatment
   strategies, treatment assignment, time zero, follow-up, outcome, causal contrast, analysis plan.
   One row each, in the person's words. If the person has no protocol, draft it with them.
3. **Emulate each element and list the imperfections.** For each row say how the data emulate it,
   rate it exact, approximate or not emulable, and write what differs from the target trial. An
   element that cannot be emulated stops the design until the question, the data or the contrast
   changes.
4. **Choose the design** (`references/design-choices.md`): new users with a washout, an active
   comparator, one time zero shared by eligibility, assignment and follow-up, a grace period
   stated in days, clone-censor-weight when a long grace period or a sustained strategy would
   otherwise build in immortal time, and intention-to-treat or per-protocol analogues named for
   what they are.
5. **Plan the estimation** (`references/estimation.md`): confounders measured at or before time
   zero, propensity score with overlap and balance diagnostics, inverse probability and stabilised
   weights, marginal structural models for time-varying confounding, the parametric g-formula, and
   pointers to TMLE and LTMLE. Name an analysis family that matches the outcome and the data; do not
   name a model the data cannot support.
6. **Run the bias table** (`references/biases.md`): immortal time, prevalent user, confounding by
   indication, collider and index-event bias, selection on post-treatment variables, informative
   censoring, with the design fix for each. Say which bias is likely strongest, which design
   element depends most on assumptions, and which result is easiest to over-read.
7. **Plan negative controls, then hand over** (`references/negative-controls-and-handoff.md`):
   negative control exposures and outcomes, then quantitative bias analysis goes to
   `robustness-and-sensitivity-analysis`. Whether the design can bear causal wording at all is
   `causal-identification-gates`, which sends observational treatment comparisons here.
8. **Define cohorts** (`references/data-sources-and-cohorts.md`): capture limits of the source,
   code lists recorded with vocabulary and version, counts at each step of the attrition table,
   OMOP before the warehouse.
9. **Record the checklist** with `scripts/protocol_checklist.py` (below), then **report** to TARGET
   and RECORD-PE with STROBE as the base (`references/reporting.md`).

## The checklist script

`scripts/protocol_checklist.py` turns the protocol table into a pass, caveat or fail checklist
record. The table is a small JSON file of design words and yes or no answers, with no record-level
data: text is length-limited and screened for emails, phone numbers, long record numbers and
national-identifier shapes, and a table that carries one fails. A missing answer counts as a fail.
The script reads the one file you name, writes one new `.json` file only when you pass `--out` (it
never overwrites), opens no network connection, starts no program and runs no query.

```bash
python3 scripts/protocol_checklist.py template > protocol.json
python3 scripts/protocol_checklist.py checks
python3 scripts/protocol_checklist.py check protocol.json --out record.json
```

Verdicts: `fail` (fix the design before estimating), `caveated pass` (state each caveat beside the
result) and `pass`. A pass means the table says the design handles the point; it does not show that
the data do. Run its tests from the skill folder with `python3 -I -m unittest discover -s tests`.

## Hard rules

- Time zero is explicit, and eligibility, assignment and the start of follow-up share it.
- Variables measured after time zero are not baseline confounders.
- A prevalent-user design needs a stated reason and its limits written beside the result.
- Propensity scores, weights and machine-learning learners do not solve unmeasured confounding. A
  weak design is not rescued by a strong model.
- Association-only results are worded as association. Causal wording follows only a design that
  passed `causal-identification-gates` with its caveats stated.
- The skill never decides treatment for a patient and never states a dose, a safety threshold or a
  guideline recommendation as fact.

## Routes: where each question goes

| If the work is | Go to |
|---|---|
| Whether the design supports causal language at all | `causal-identification-gates` |
| How far unmeasured confounding or misclassification could move the result | `robustness-and-sensitivity-analysis` |
| How the effect varies, forests, policy learning | `causal-heterogeneity-policy-learning` |
| Randomised trial analysis, sample size, survival models for trials | `clinical-biostatistics` |
| Prediction, risk scores, model validation | `clinical-ai-modeling` |
| An interventional trial protocol | `clinical-trial-protocol-drafting` |
| IRB submission, consent, data security plan | `human-subjects-research-protocols` |
| De-identifying a table before it leaves a private chat | `phi-deidentification` |

## Output format

Return:

1. `Fit`: question type, and whether emulation is recommended, partly approximable or not appropriate.
2. `Protocol table`: the eight rows, written before data.
3. `Emulation`: each row's rating and imperfections.
4. `Design`: users, comparator, time zero, grace period, strategy and contrast.
5. `Estimation plan`: confounders, diagnostics, estimator family.
6. `Bias table`: each bias, whether it applies, the fix, and the strongest, most assumption-dependent and easiest-to-over-read items.
7. `Controls and hand-off`: negative controls and the bias-analysis hand-off.
8. `Data and governance`: source, code lists, approvals, small-cell rule.
9. `Checklist`: the record from the script, with every fail and caveat.
10. `Next action`: one step and the skill or extension it goes to.

## References

- `references/protocol-table.md`: the eight protocol rows, how to emulate each, and the fit ratings.
- `references/design-choices.md`: new-user and active-comparator designs, time zero, grace periods, clone-censor-weight, intention-to-treat and per-protocol analogues.
- `references/estimation.md`: propensity scores, weighting, marginal structural models, the g-formula, TMLE and LTMLE, and analysis families.
- `references/biases.md`: the bias table with the design fix for each bias.
- `references/negative-controls-and-handoff.md`: negative controls and the hand-off to quantitative bias analysis.
- `references/data-sources-and-cohorts.md`: EHR, claims and registry capture, cohort definitions on OMOP, code lists, attrition, governance and small cells.
- `references/reporting.md`: TARGET, RECORD, RECORD-PE and STROBE.
- `references/sources.md`: the literature this skill cites, and what was not re-read.

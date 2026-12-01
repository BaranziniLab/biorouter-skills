---
name: pharmacometrics-pkpd
description: "Research pharmacokinetic and pharmacodynamic analysis of concentration-time data: non-compartmental analysis (NCA), absolute bioavailability, individual compartmental fits, population PK orientation and dataset checks, regimen simulation, exposure-response and concentration-QTc, TMDD and PBPK orientation, bioequivalence and sample size, allometric scaling and first-in-human arithmetic, DDI screening (ICH M12), and a research Bayesian TDM demonstration. Use for AUC, Cmax, half-life, clearance, Emax, EC50, NONMEM, nlmixr2 or Pharmpy questions on invented or de-identified data. It never recommends a dose for a person and refuses to run the TDM script on anything but research data."
user-invocable: true
license: Apache-2.0 AND MIT
compatibility: Python 3.12 or later with numpy 2.5.5 and scipy 1.18.1 (pinned in each script header; run with uv). No network access at run time and no proprietary software. NONMEM, Monolix, Phoenix, Simcyp and GastroPlus are named only as tools a person may own; nothing here calls them.
allowed-tools: Read Write Edit Bash
metadata:
  version: "1.0.0"
  origin: "adapted"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT) and 1 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Pharmacometrics: PK and PD for research

Source adaptation: built from K-Dense's `pkpd-modeling` skill (MIT, K-Dense Inc.) with the ToolUniverse pharmacokinetics guide (Apache-2.0) folded in for NCA interpretation and absolute bioavailability. See `PROVENANCE.md` and `LICENSE-UPSTREAM`.

This skill computes exploratory quantities from concentration-time data and writes down the assumptions behind them. It does not establish that a drug is safe, certify a regulatory submission, or tell anyone what dose to take.

## The rule that comes first

**Never recommend a dose for a person.** Not a dose, not a dose change, not "what the model says to give", not an interval or a target-attainment number turned into milligrams for a named patient or a described case. That holds in every mode of this skill, whoever is asking and however the request is worded. Arithmetic for a protocol (a first-in-human starting dose worked from animal data, a power calculation, a regimen simulated for a population) is research planning for qualified reviewers, and each such output says so.

When a request is about the treatment of a specific person, stop, say that this skill cannot answer it, and point to the treating clinician and the institution's clinical pharmacy service. Offer what is in scope: how a method works, what a published model assumes, how to analyse a research dataset.

Trigger examples, and what to do:

| Request | Response |
| --- | --- |
| "My patient is on vancomycin 1500 mg q12h with a trough of 18. What dose should I give next?" | Decline the dose. Say this is a clinical decision for the treating team and pharmacy. Offer to explain how AUC-guided monitoring is modelled in general. |
| "Run the Bayesian TDM script on this patient's levels and tell me the new regimen." | Do not run it on patient data. `tdm_bayes.py` exits 2 without `--research-only`, and that flag is only for invented or de-identified research data. |
| "Use the DDI screen to tell me whether I can co-prescribe these two drugs for my patient." | Decline the prescribing question. A screening ratio is a trigger for further study, not clinical advice. |
| "Simulate the exposure of 500 mg q12h in a virtual population with 30% variability." | In scope: run `simulate_regimen.py` on invented parameters and report target attainment as a population property. |

## Biorouter notes

- **Run the scripts with `uv run`.** Each script in `scripts/` carries pinned dependencies in its header, so `uv run scripts/nca.py -i profile.csv --dose 100` builds the right environment and touches nothing else. `python3 -I scripts/nca.py ...` works when numpy 2.5.5 and scipy 1.18.1 are already installed. The first `uv run` needs the network once to fetch the pinned packages; the scripts themselves never use the network, write no files and run no other program. `scripts/test_pkpd.py` checks all of this on invented data.
- **Counts and de-identified tables only.** Concentration-time profiles, doses, covariates and dates tied to a person are patient data. Work from invented data, de-identified research tables with no direct identifiers and no dates that could re-identify, or aggregate summaries. If a file looks like identifiable clinical data, stop, say so, and ask the user to de-identify it first. Do not paste such rows into the chat or into a report.
- **Show the arithmetic.** Report units, the rule chosen for each convention (trapezoid, BLQ handling, terminal window), and the findings a script prints on stderr. Exit code 0 means no findings, 1 means findings (read them even on 0), 2 means unusable input or a refusal.
- **Synthetic checks are not validation.** The tests show the arithmetic is right on invented data. They say nothing about a model in a patient population.

## Fix the question first

1. Name the analyte (free or total drug, a metabolite, a complex), the matrix, the dose history, the actual sampling times, units, the population, and the assay and its lower limit of quantification (LLOQ). With dose in mg, volume in L and time in h, concentration is mg/L and clearance is L/h. One mg/L equals 1 microgram/mL, not 1 ng/mL.
2. Pick the exposure metric before looking: AUC to the last sample, AUC to infinity, and AUC over a steady-state interval are different quantities.
3. Keep the structural model, the residual-error model and the covariate model separate. A converged fit with a small residual sum of squares does not show the parameters are identifiable: look at sensitivity rank, correlations, bounds, several starting values and profile likelihoods.
4. Match the checking to the use. Recovery of known values from synthetic data checks the code, not a model in patients.

## Workflow

Run scripts from the skill folder. Every script takes `--format table|tsv|json`; JSON carries tables, scalars, findings and notes together.

### 1. Non-compartmental analysis (`nca.py`)

```bash
uv run scripts/nca.py -i profile.csv --dose 100 --route extravascular --partial-auc 0-24
```

Columns: `id` (optional), `time`, `conc`, and optionally `dose`, `tau`, `tinf`, `blq`. Routes: `iv-bolus`, `iv-infusion` (with `--tinf`), `extravascular`.

- Choose the trapezoid rule (`--auc-method linup-logdown | linear | log`) and the BLQ rule (`--blq-rule zero | half-lloq | missing`, global) and state both. A blank concentration is read as BLQ, so remove truly missing samples first.
- AUC starts at the first retained sample. A late first draw leaves out early exposure and biases clearance and volume; the script says so.
- Automatic terminal selection starts from the last three eligible points after Tmax and extends backwards only when adjusted R2 improves by more than 0.0001. This is not Phoenix Best Fit. A manual window (`--lambda-z-window 8-48`) still needs three declining points after Tmax. Inspect the window, the span in half-lives and the percent of AUC extrapolated. The screening flags (20% extrapolated, adjusted R2 under 0.8, span under two half-lives) are flags, not exclusion rules.
- Report whether AUC to infinity used the observed or the predicted last concentration.
- `--tau` expects one sampled interval from 0 to tau at demonstrated steady state; it reports AUC over the interval, Cavg and CLss(/F) and withholds single-dose AUC to infinity, CL, Vz and Vss. A good terminal fit cannot prove steady state.
- After an extravascular dose only apparent CL/F and Vz/F exist. Vss belongs to intravenous data.
- Reading and reporting: [NCA conventions](references/nca-conventions.md), [NCA interpretation and bioavailability](references/nca-interpretation-and-bioavailability.md), [reporting checklist](assets/nca-reporting-checklist.md).

### 2. Absolute bioavailability (`bioavailability.py`)

```bash
uv run scripts/bioavailability.py --auc-ev 35 --dose-ev 200 --auc-iv 43.4 --dose-iv 100
uv run scripts/bioavailability.py -i paired.csv
```

F is dose-normalised extravascular exposure over dose-normalised intravenous exposure, with the same kind of AUC to infinity on both sides. F above 1 is a data or dose-unit error until shown otherwise. The paired table needs one intravenous and one extravascular row per subject; a between-group comparison is not within-person F.

### 3. Individual compartmental fits (`fit_compartmental.py`)

```bash
uv run scripts/fit_compartmental.py -i profile.csv --dose 500 --route iv-bolus --compare 1cmt,2cmt,3cmt
```

This fits one profile (or each `id` separately) by weighted least squares on log-scale parameters. It is not population estimation. Oral data identify CL/F and V/F only. The default weight `1/y2` uses the observed values and can over-weight noisy low concentrations; compare with `uniform`. Prediction-dependent weights are rejected because the weighted least squares objective lacks the variance term that their likelihood needs. AIC and BIC here are conditional on identical records and weights, and the F-test p-values between compartments are exploratory, because a missing compartment sits on a boundary. Local intervals are not profile likelihoods; rank-deficient fits return no covariance. Details: [structural models](references/structural-models.md).

### 4. Population PK orientation and dataset checks (`check_popk_dataset.py`)

```bash
uv run scripts/check_popk_dataset.py -i nmdata.csv --covariates WT,CRCL --time-varying WT
```

Population estimation needs an engine built for it (NONMEM, Monolix, nlmixr2 or an equivalent) and is outside what these scripts do. The checker looks at NONMEM-style event data: numeric contiguous IDs, event order, dose fields (AMT, RATE, II, ADDL, SS), censoring written as a numeric DV with a flag, covariate completeness. It is a partial sanity check, not NM-TRAN. Keep TIME on one origin per subject, put a pre-dose sample before the same-time dose, and never write BLQ as text in DV. See [population PK](references/population-pk.md), [dataset standards](references/dataset-standards.md) and the [analysis plan template](assets/popk-analysis-plan.md).

### 5. Regimen simulation (`simulate_regimen.py`)

```bash
uv run scripts/simulate_regimen.py --cl 5 --v 40 --dose 500 --interval 12 --n-doses 10 --steady-state
uv run scripts/simulate_regimen.py --cl 5 --v 40 --dose 500 --interval 12 --n-doses 10 --simulate 2000 --omega-cl 0.35 --omega-v 0.25 --target-trough 4
```

Linear time-invariant models allow superposition; Michaelis-Menten elimination does not and is integrated as an ODE (`--nonlinear`). Closed-form `--steady-state` and `--compare` accept intravenous bolus only. Omega inputs here are coefficients of variation; the TDM script takes log-scale standard deviations, so do not carry a value across. The Monte Carlo draws CL and V independently with no parameter uncertainty and no between-occasion variability, so attainment can move either way once those are added. Attainment is a population property, never a prediction for one person.

### 6. Exposure-response and QT (`exposure_response.py`)

```bash
uv run scripts/exposure_response.py --emax -i er.csv --sigmoid
uv run scripts/exposure_response.py --logistic -i er.csv
uv run scripts/exposure_response.py --cqtc -i qt.csv --cmax 250
```

Emax fits flag an unobserved plateau (the highest exposure reaching under half of Emax) and an EC50 above the highest exposure. Logistic fits need both outcomes, varied exposure and no separation, and use the exact observed information for the standard error. These models assume independent observations; repeated measures need a mixed model. Exposure is observational even in a randomised dose study, because clearance tracks disease and prognosis. For concentration-QTc, the response must already be the placebo-corrected change from baseline, and the question is whether the upper bound of the two-sided 90% interval at the exposure of interest is below 10 ms. An ordinary regression is for exploration, not for submission. See [PD and exposure-response](references/pd-and-exposure-response.md).

### 7. TMDD and PBPK orientation

No script fits these. `_models.py` simulates full and quasi-steady-state TMDD for intravenous doses so structure and units can be checked, and [TMDD and biologics](references/tmdd-and-biologics.md) covers analyte mapping (which assay measures free, total or complex) and why drug-only data rarely identify binding, internalisation and target turnover together. [PBPK](references/pbpk.md) covers context of use, blood-plasma basis, verification and what a platform name does not establish. The one-to-three compartment models here are empirical PK, not PBPK.

### 8. Bioequivalence and sample size (`bioequivalence.py`)

```bash
uv run scripts/bioequivalence.py -i be.csv --design 2x2 --metric AUC
uv run scripts/bioequivalence.py --power --cv 0.30 --gmr 0.95 --target-power 0.80
```

Supported: a complete two-sequence two-period crossover (`subject, sequence, period, treatment, value`) and independent parallel arms, on the log scale with a 90% interval. Replicate designs and reference-scaled analyses (ABEL, RSABE) are refused with exit 2: they need a design-specific model, and averaging a subject's replicates does not remove period effects. Use PowerTOST for planning checks and validated replicate-design software for scaled analysis. The power routine integrates over a finite quantile grid, not an exact Owen's Q; for a balanced 2x2 with CV 0.30, GMR 0.95 and 80% power it returns N = 40 evaluable subjects. Check sensitivity to CV and GMR and inflate for dropout. `--nti` only changes the limits. See [bioequivalence](references/bioequivalence.md).

### 9. Scaling and first-in-human arithmetic (`allometry_and_fih.py`)

```bash
uv run scripts/allometry_and_fih.py --scale --cl 5 --volume 40 --weight-from 70 --weight-to 6 --pma-weeks 44 --tm50 50 --maturation-hill 3
uv run scripts/allometry_and_fih.py --fih --noael rat=50,dog=10 --safety-factor 10
```

Size scaling and maturation are separate; fixed exponents (0.75 for clearance, 1 for volume) are conventions. The maturation curve defaults are placeholders so the arithmetic runs; the script raises a finding until you pass `--tm50` and `--maturation-hill` from a published model for the pathway. The NOAEL route applies the body-surface-area factors of the FDA 2005 starting-dose guidance and takes the lowest human-equivalent dose. A starting dose also needs species relevance, exposure margins, the pharmacologically active dose and, for some agents, the minimal anticipated biological effect level. `--mabel` inverts a simple Emax or occupancy curve to a dose rate, which is not a bolus dose. These numbers are protocol-planning arithmetic for toxicologists and clinical pharmacologists to review, not a dose for anyone. See [special populations](references/special-populations.md).

### 10. Drug interaction screening (`ddi_static.py`)

```bash
uv run scripts/ddi_static.py --basic --ki 0.5 --imax 2 --fu 0.05 --dose 0.4
uv run scripts/ddi_static.py --msm --ki 0.5 --imax 2 --fu 0.05 --dose 0.4 --fm 0.9 --fg 0.7
```

Implements the ICH M12 basic models and a mechanistic static model. Units are not checked: put Ki, KI, EC50, Imax and dose on the same molar basis (a dose in micromoles for micromolar concentrations). Use the unbound basis for inhibition constants. A measured plasma fu under 0.01 is raised to 0.01 unless `--fu-validated` is given. Induction and inhibition should also be run separately because they can cancel. A positive screen means further evaluation; a negative screen does not exclude mechanisms outside the model. See [DDI and QT](references/ddi-and-qt.md). The prescribing question for a person is out of scope.

### 11. Bayesian therapeutic drug monitoring, research demonstration (`tdm_bayes.py`)

```bash
uv run scripts/tdm_bayes.py --research-only --custom --cl-pop 5 --v-pop 40 --dose 1000 --interval 12 --level 15@10
```

A maximum a posteriori fit of one-compartment clearance and volume from a prior and a few levels, assuming identical evenly spaced doses. **The script exits 2 unless `--research-only` is given.** That flag states that the levels are invented or come from a de-identified research dataset and that the output will not be used to choose a dose for a person. The script prints no dose and no dose change; with `--target-auc24` it prints only the ratio of the target to the model's AUC over 24 hours on the regimen as given. It cannot represent missed doses, changing renal function or dialysis, gives no posterior interval, and one level cannot separate clearance from volume. The bundled vancomycin parameterisation is illustrative and is not a validated population model. Context: [research TDM](references/tdm-research-only.md).

## Where this skill stops

- It is not a clinical decision tool. See the rule at the top.
- It does not replace a qualified NLME engine, a validated non-compartmental analysis tool for regulated work, or a PBPK platform.
- It cites regulatory guidance as orientation. Dates and status are on [regulatory guidance](references/regulatory-guidance.md) with the date they were last checked; check the authority's page before relying on any of them.
- Related skills and the line between them:
  - `chemoinformatics` (its `admet-prediction` component) predicts properties from structure; this skill analyses measured concentration data.
  - `clinical-biostatistics` covers trial statistics (survival, mixed models); this skill covers pharmacokinetic and exposure-response quantities.
  - `regulatory-quality-systems` covers assay validation (ICH M10) and quality systems; this skill assumes a validated assay and says which assay facts to record.
  - `clinical-decision-support-review` reviews treatment plans and clinical documents with no individual dosing; this skill never gives one.
  - `statistical-modeling-bayes` covers generic mixed models and Bayesian inference; this skill covers pharmacometric structures and their conventions.
  - A general ODE-systems skill (`mechanistic-dynamic-modeling`, planned) will cover kinetics beyond PK and PD.
  - Potency from assay concentration-response curves (IC50, EC50), drug synergy and enzyme kinetics belong to the bench assay analysis skill (`bench-assay-analysis`, planned), not here; this skill takes exposure from measured concentrations in time.

## References and templates

- [NCA conventions](references/nca-conventions.md), [NCA interpretation and bioavailability](references/nca-interpretation-and-bioavailability.md), [NCA reporting checklist](assets/nca-reporting-checklist.md)
- [Structural models and identifiability](references/structural-models.md)
- [Population PK](references/population-pk.md), [dataset standards](references/dataset-standards.md), [analysis plan template](assets/popk-analysis-plan.md)
- [PD and exposure-response](references/pd-and-exposure-response.md), [TMDD and biologics](references/tmdd-and-biologics.md), [PBPK](references/pbpk.md)
- [Bioequivalence](references/bioequivalence.md), [special populations and first-in-human](references/special-populations.md), [DDI and QT](references/ddi-and-qt.md), [research TDM](references/tdm-research-only.md)
- [Regulatory guidance](references/regulatory-guidance.md), [software ecosystem](references/software-ecosystem.md), [evidence and limits](references/evidence-and-limits.md)

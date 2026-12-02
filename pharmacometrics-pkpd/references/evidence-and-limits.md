# Evidence and limits

> **What this is.** What the scripts were checked against, what was corrected in the source, and what was never done.
> **Status:** Current. Scripts as of skill version 1.0.0.

## What was checked

`scripts/test_pkpd.py` runs every script on invented data and compares the result with a value worked out independently: a closed-form identity (one-compartment decay, AUC equal to dose over clearance, the Bateman equation, the flip-flop limit, steady-state accumulation), a quantity the test builds into the data (a known clearance, a known GMR, a known Emax), or a second implementation written in the test (the logistic information matrix, the C-QTc interval). It also checks the exit codes, the refusals (replicate bioequivalence, prediction-dependent weights, separation, the TDM gate), that the scripts import no network, process or serialisation module, call no `open`, `eval` or `exec` and write no file, and that the pinned dependencies are in every script header.

Run it with `uv run scripts/test_pkpd.py` or `python3 -I scripts/test_pkpd.py`. It passed with Python 3.15, NumPy 2.5.5 and SciPy 1.18.1.

This is numerical verification. It is not clinical validation, and it is not qualification of the code for a regulated submission.

## What was corrected in the source

The K-Dense source was read line by line before adaptation. Changes that fix or tighten it:

- **Logistic exposure-response standard errors.** The source minimised with BFGS and read the optimiser's running `hess_inv` as the covariance. That is an approximation that need not equal the Hessian, so the slope's standard error, z and p could be wrong while the slope was right. The fit now uses Newton iterations on the standardised exposure with step halving and takes the covariance from the exact observed information. A test compares it with an independent calculation.
- **Bayesian TDM gate and output.** The source printed a model-target daily dose and a dose per interval beside a patient-style vancomycin prior. This skill removes both. The script refuses to run without `--research-only`, rejects patient covariates with a custom prior, and reports only the ratio of a target AUC24 to the model's AUC24.
- **Placeholder maturation constants.** The source called its TM50 and Hill defaults "widely used generic clearance values". They were not re-derived here, so they are labelled placeholders and the script raises a finding while they are in use.
- **Rule of exponents, low end.** The source said exponents under 0.55 mean clearance is likely overpredicted. The direction of the bias was not established, so the text now says only that the case lies outside the rule.
- **Dataset checker.** A non-numeric ID was reported once per row; it is now one finding with the row numbers.
- **Run claims and dates.** Statements that the source executed Pharmpy or other software now say the source reports it, and the regulatory table is labelled as carried over from the source's 2026-10-01 review.

## What was not done

- No NONMEM, Monolix, nlmixr2, Phoenix, Simcyp, GastroPlus or PK-Sim run. The references to them are orientation.
- No Pharmpy call was run here. The snippets in the references are the source's, labelled as such.
- No external regulatory page was re-read. Dates and guideline status are the source's.
- No patient data of any kind, and no prospective or retrospective clinical validation.
- No outcome, dose or interval was compared with a clinical reference. The skill does not produce one for a person.

## Limits worth repeating

Sparse-data identifiability, priors, censoring assumptions, parameter uncertainty and extrapolation stay the analyst's responsibility. A converged optimiser and a small residual do not resolve them.

---
name: bench-assay-analysis
description: "Analyse bench assay data from measured values: concentration-response fits (4PL and 5PL, relative and absolute IC50 or EC50 with intervals), two-drug synergy reference models, enzyme kinetics and inhibition mechanism, qPCR (efficiency, ddCq, Pfaffl, geNorm reference genes, MIQE reporting), ELISA and other standard curves (back-calculation, LLOQ, ULOQ, dilution linearity, spike recovery), plate-reader quality control (blanks, Z-prime, CV, edge effects), western blot densitometry, growth curves, and the experimental unit. Use when a person has plate, gel or culture numbers and needs a fit, a potency, a fold change or a QC verdict. It never simulates, defaults or fills in an input and never reports a value outside the tested range."
user-invocable: true
license: Apache-2.0
compatibility: Python 3.12 or later with numpy 2.5.5 and scipy 1.18.1 (pinned in each script header; run with uv or python3 -I). No network access at run time. Optional R cross-checks use base R (nls) or the drc package; none is required.
allowed-tools: Read Write Edit Bash
metadata:
  version: "1.0.0"
  origin: "adapted"
  credit: "Adapted from ToolUniverse by ToolUniverse team (Shanghua Gao and colleagues; lead Marinka Zitnik) (Apache-2.0)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Bench assay analysis

Source adaptation: the concentration-response, synergy and enzyme-kinetics pages are rewritten from the ToolUniverse guides of the same topics (Apache-2.0, Shanghua Gao and the ToolUniverse team). The fitters, the qPCR, standard-curve, plate, blot and growth tools and every test are Biorouter's own. See `PROVENANCE.md` and `LICENSE-UPSTREAM`.

This skill turns measured assay numbers into estimates and says how far to trust them. It does not design the experiment, validate the method, or interpret the biology.

## The rules that come first

1. **No simulated, defaulted or filled-in input.** A missing, blank, "undetermined", non-numeric or non-finite value stops the run and names the row. A constant the result depends on (an enzyme concentration, a reader's linear limit, a blank, an efficiency) is given on the command line or the run refuses. If a person asks you to "just assume" one, say what the assumption is, pass it explicitly (the scripts have flags such as `--assume-doubling` and `--od-unchecked` so it is written into the result), and do not present it as measured. Never invent data to demonstrate a method on a person's question; use the invented files under `assets/example-data/` and say so.
2. **No extrapolation.** A potency, a Km or a concentration outside the range that was tested is not reported as a number. The scripts print "not reported" and a finding. Say "above the highest tested concentration" or "below the lowest standard", and recommend what to run next.
3. **The unit is the biological replicate.** Wells, technical repeats and lanes on one blot are not n. Average technical replicates first, or fit each independent experiment and summarise across experiments. See `references/experimental-unit.md`.
4. **Intervals describe what was measured.** With fewer than 3 independent units a script gives the estimate and no interval or p value. A goodness-of-fit number such as r squared is printed but never used to approve a result.
5. **Patient-derived assay data.** If rows carry sample ids, dates or any identifier, de-identify them first (`phi-deidentification`) and work in a private chat. The scripts keep only the columns they name and write no file, but nothing here can make an identifier safe once it is in a public chat.

## What to run

All scripts run as `python3 -I scripts/<name>.py ...` (or `uv run`), read a local CSV, print JSON (`--format json`, default) or a table (`--format table`), write nothing, and exit 0 (nothing flagged), 1 (findings) or 2 (unusable input). Findings are also in the JSON. Read the findings before the numbers.

| Question | Script | Reference |
| --- | --- | --- |
| Potency, Hill slope, efficacy, relative potency of two compounds, 4PL or 5PL, fixed plateaus, absolute IC50 | `dose_response.py` | `references/dose-response.md` |
| Is a two-drug combination above, at or below additivity (Bliss, HSA, Loewe, interaction index) | `synergy.py` | `references/synergy.md` |
| Km, Vmax, kcat, substrate inhibition, inhibitor mechanism, Ki from an IC50 | `kinetics.py` | `references/enzyme-kinetics.md` |
| Amplification efficiency, relative expression, reference-gene stability | `qpcr.py` | `references/qpcr.md` |
| ELISA or other standard curve, LLOQ and ULOQ, dilution linearity, spike recovery | `standard_curve.py` | `references/standard-curves.md` |
| Z-prime, signal window, CV per replicate set, edge or position effect on a plate | `plate_qc.py` | `references/plate-qc.md` |
| Western blot linear range and normalisation | `densitometry.py` | `references/densitometry.md` |
| Growth rate, lag, doubling time, plateau | `growth.py` | `references/growth-curves.md` |
| Collapse technical replicates and compare groups on biological units | `replicates.py` | `references/experimental-unit.md` |

`references/known-answers.md` lists the invented files, the exact answer each must give and the independent route that gives it. `python3 -I scripts/test_bench.py` runs all of them (73 tests).

## Workflow

1. **Name the experiment's unit and layout before any fit.** Ask what one independent replicate is, how many there are, how wells were assigned, and what the controls are. If that is unclear, stop and settle it (`experimental-design`).
2. **Look at the raw data once** (a plot, `ggplot-visualization`) for obvious problems the fits will not tell you about: a plate gradient, a drifting baseline, a point that is a pipetting miss.
3. **Run the QC script for the assay first** (`plate_qc.py`, `qpcr.py efficiency`, `standard_curve.py fit`, `densitometry.py linear-range`). A failed QC changes what the fit means.
4. **Fit**, with the weights and fixed parameters stated, never tuned to get a nicer curve. Fixing a plateau needs a reason from controls and is written in the report.
5. **Report** the estimate, its interval, what the interval is over (wells or independent experiments), n, the model, constraints, units, the findings, and the tested range. Say what was excluded and why.

## Boundaries

| Neighbour | Where the line is |
| --- | --- |
| `pharmacometrics-pkpd` | That skill analyses exposure from concentrations measured over time (NCA, compartments, exposure-response). This one fits potency, synergy and kinetics from assay data. PK NCA stays there. |
| `regulatory-quality-systems` | Validating or qualifying an analytical method (ICH M10, GxP, acceptance criteria that are binding) is there. Here the LLOQ, recovery and CV limits are research conventions, labelled as such. |
| `experimental-design` | Power, replicate number and plate layout before the run are there. Here the data already exist. |
| `statistical-modeling-bayes` | Mixed models and hierarchical Bayesian fits for nested designs are there. `references/experimental-unit.md` shows when to move to one. |
| `microscopy-image-analysis` | Segmenting and quantifying images is there. This skill starts from the exported numbers (band volumes, well values). |
| `lab-protocol-sop-writing` | Writing the bench protocol or SOP is there; it points here for the analysis section. |
| `laboratory-automation-planning` | Liquid-handler layouts and worklists are there. |
| `chemoinformatics` | Predicting activity from structure is there; this skill analyses measured activity. |

## What this skill will not do

- Pick a model because it gives the smallest p value or the nicest curve, or drop points to improve a fit without saying so.
- Report an IC50 as an affinity (Ki) without the stated mechanism and the Cheng-Prusoff conditions.
- Call a pair synergistic or antagonistic without a noise estimate.
- Certify an assay as validated, or a plate as release-quality. The thresholds in the scripts are conventions and are printed with every result.
- Read images, fetch data from the network or a URL, or write files.

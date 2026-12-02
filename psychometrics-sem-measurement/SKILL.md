---
name: psychometrics-sem-measurement
description: Develop, validate and model measurement instruments and latent variables, from construct definition and item writing through expert and cognitive review, item analysis, reliability (alpha, omega), exploratory and confirmatory factor analysis, validity evidence (AVE, HTMT, method effects), structural equation models, mediation and moderation of observed variables written as PROCESS-style lavaan models, latent interactions, multi-group SEM, measurement invariance, item response theory, adaptive testing, differential item functioning, and patient-reported outcomes (COSMIN, PROMIS, meaningful change), with R lavaan, psych, semTools and mirt or Python semopy and factor_analyzer. Use for questionnaires, scale development, item wording, CFA or SEM, mediation or moderated mediation, fit indices, comparing latent means across groups, or choosing and scoring a patient-reported outcome measure.
user-invocable: true
license: Apache-2.0 AND MIT
metadata:
  version: "1.2.0"
  origin: "adapted"
  credit: "Adapted from Diverga by Hosung You (MIT) and 3 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Psychometrics, SEM, and Measurement

A scale score is only as meaningful as the evidence that it measures one thing, the same way for
everyone it is compared across. This skill builds that evidence step by step, from writing the
first item to scoring and comparing groups. The core is written for Biorouter; the guides under
`references/` adapt MIT-licensed upstream work where `LICENSE-UPSTREAM` and `PROVENANCE.md` say
so.

## Match the question to the model

| Question | Model | R | Python |
| --- | --- | --- | --- |
| How do I write or check items and plan a new scale | Instrument development: construct, item pool, expert and cognitive review, pilot, validation | `references/instrument-development.md`, `scripts/content_validity.py` | `scripts/content_validity.py` |
| Do these items hang together; how reliable is the total | Item analysis, coefficient omega (and alpha for comparison) | `psych::alpha`, `psych::omega`, `semTools::compRelSEM` | `pingouin.cronbach_alpha`, `factor_analyzer` |
| How many dimensions are there | Exploratory factor analysis with parallel analysis | `psych::fa.parallel`, `psych::fa` (oblique rotation) | `factor_analyzer.FactorAnalyzer` |
| Does a hypothesised structure fit | Confirmatory factor analysis | `lavaan::cfa` | `semopy` |
| Are the factors valid and distinct | AVE, composite reliability, Fornell-Larcker, HTMT, method effects | `scripts/validity_indices.R`, `references/validity-evidence.md` | not supported here |
| How do latent constructs relate | Structural equation model | `lavaan::sem` | `semopy` |
| Does X affect Y through M, and does a moderator change it | PROCESS-style mediation, moderation, moderated mediation of observed variables | `scripts/process_models.R`, `references/process-models.md` | not supported here |
| Does an effect between latent variables depend on a group or another latent variable | Multi-group SEM, latent interaction | `lavaan` with `group =`, `semTools::indProd`; `scripts/latent_moderation_example.R` | `semopy` (limited) |
| Is the measure equivalent across groups or time | Multi-group CFA invariance (configural, metric, scalar, strict) | `lavaan` with `group.equal`, `semTools::measEq.syntax` | `semopy` multi-group (limited) |
| Item difficulty and discrimination; adaptive tests; short forms; DIF | Item response theory (Rasch, 2PL, graded response), CAT, DIF | `mirt`, `difR`, `lordif`; `references/irt-cat-dif.md` | `girth` |
| Change in a latent construct over time | Latent growth curve model | `lavaan::growth` | `semopy` |
| Choose, adapt or appraise a patient-reported outcome measure | COSMIN appraisal, PROMIS scoring, meaningful change, licensing | `references/patient-reported-outcomes.md` | none |

R's ecosystem (lavaan, semTools, mirt) is the most complete; use Python when the project is
Python-only and the model is supported. The R packages are not bundled: check what is
installed before promising a model, and say which version ran.

## Workflow for a new or adapted scale

1. **Look for an existing instrument** validated in the same population, and read its licence.
   Use it with its original wording (`references/instrument-development.md`).
2. **Construct definition**: what the scale measures, its intended population and use, and its
   expected dimensions, written before looking at data.
3. **Item pool, expert review and cognitive interviews**: write items by the rules in
   `references/instrument-development.md`, rate them with content experts (I-CVI, S-CVI), and
   interview people from the target population.
4. **Item screening**: distributions, floor and ceiling effects, missingness, corrected
   item-total correlations, and response categories that nobody uses.
5. **Split the sample** when both exploring and confirming: EFA on one sample, CFA on a new one.
6. **EFA**: decide the number of factors with parallel analysis and interpretability, not
   eigenvalues above one; use an oblique rotation (oblimin, geomin) because constructs correlate;
   use polychoric correlations for ordinal items.
7. **CFA**: specify the model from theory; for ordinal items (fewer than about five categories)
   use WLSMV (`ordered = TRUE` in lavaan); for continuous items with non-normality use MLR.
8. **Reliability**: report omega for each factor (alpha assumes equal loadings and is a lower
   bound otherwise), test-retest where stability matters, and the standard error of measurement.
9. **Validity evidence**: convergent and discriminant values against hypotheses written
   beforehand, known groups, criterion relations, method-effect checks, and invariance where
   groups will be compared (`references/validity-evidence.md`).
10. **Item-level checks when needed**: IRT calibration, test information, short forms, DIF
    (`references/irt-cat-dif.md`).

## Reading fit honestly

Report chi-square with degrees of freedom, CFI, TLI, RMSEA with its 90% interval, and SRMR. Common
benchmarks (CFI and TLI near 0.95, RMSEA below about 0.06, SRMR below about 0.08) are guides
from simulation studies, not pass marks; with ordinal estimators they behave differently.
Modification indices are hypotheses: add a parameter only with a substantive reason, report every
change, and confirm modified models on new data.

## Measurement invariance

Test in order: configural (same structure), metric (equal loadings), scalar (equal intercepts or
thresholds), and strict (equal residuals) if needed. Compare nested models with the change in CFI
(a drop greater than about 0.01 suggests non-invariance) and scaled chi-square difference tests.
Latent means can be compared only under at least partial scalar invariance; identify which items
are non-invariant and say so. Comparing observed sum scores across groups assumes invariance
that has not been shown.

## SEM, mediation and moderation

Draw the model first (a path diagram makes assumptions explicit). Check identification (at
least three indicators per factor, or constraints), Heywood cases (negative variances) and
convergence warnings before reading results.

**Mediation and moderation of observed variables** (Hayes model numbers 1, 4, 6, 7, 8, 14, 15,
21): write the model as lavaan syntax, centre continuous moderators, define the indirect and
conditional indirect effects with `:=`, bootstrap them (percentile intervals, a seed, 10,000
draws for a reported result), test moderated mediation with the index of moderated mediation,
and report the Johnson-Neyman region for a continuous moderator. `scripts/process_models.R`
does this and `references/process-models.md` has the syntax and the checks. Mediation is a
causal claim: with cross-sectional data, say so and run `causal-identification-gates`.

**Moderation between latent variables.** For a categorical moderator, fit a multi-group SEM:
establish measurement invariance first, then compare the structural path across groups with
an equality constraint and a chi-square difference test. For a continuous moderator, a latent
interaction by matched, double mean-centred product indicators (`semTools::indProd`) with
simple slopes at stated values of the moderator. Both are in
`scripts/latent_moderation_example.R`. Latent interactions need larger samples and reliable
indicators; report the model without the interaction beside it, and prefer bootstrap or
robust standard errors, because product terms are non-normal by construction.

## Missing data and samples

Use full-information maximum likelihood (`missing = "fiml"` in lavaan) or multiple imputation
rather than listwise deletion. Survey data with weights and clusters need `sampling.weights` and
`cluster` in lavaan (see `survey-weights-complex-samples`). Rules of thumb for sample size are
weak; simulate power for the planned model when it matters (`simsem`, or `statistical-modeling-bayes`).

## Reporting

Report the model specification (or syntax as a supplement), estimator, handling of missing data,
fit indices with intervals, standardised loadings with standard errors, factor correlations,
reliability per factor, invariance steps and decisions, and software versions. Instruments under
copyright (many clinical and cognitive scales) need the owner's licence to reproduce items; see
`references/patient-reported-outcomes.md`. For a patient-reported outcome, name the COSMIN
properties established and the ones missing.

## Scripts

All run on invented data when started with `Rscript` or `python3 -I`; none reads or writes files
unless you give it a path.

| Script | Does |
| --- | --- |
| `scripts/process_models.R` | PROCESS-style models 1, 4, 6, 7, 8, 14, 15, 21 as lavaan syntax with bootstrap effects and a Johnson-Neyman region |
| `scripts/validity_indices.R` | AVE, composite reliability, Fornell-Larcker and HTMT from a CFA |
| `scripts/latent_moderation_example.R` | Multi-group path comparison and a latent interaction with simple slopes |
| `scripts/irt_dif_example.R` | Graded response model, item fit, information, scores and DIF with purification |
| `scripts/content_validity.py` | I-CVI, S-CVI/Ave, modified kappa and Lawshe's CVR from an expert rating CSV |

## Related skills

- `survey-weights-complex-samples` for estimates from weighted survey samples.
- `statistical-modeling-bayes` for Bayesian SEM (`blavaan`) and models of observed variables.
- `qualitative-thematic-analysis` for cognitive interviews during item development.
- `causal-identification-gates` before any mediation claim.
- When gptr is installed, fit lavaan and mirt models in the person's live R session; R style
  follows `r-scripting`.

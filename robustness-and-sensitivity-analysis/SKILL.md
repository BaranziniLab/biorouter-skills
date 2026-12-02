---
name: robustness-and-sensitivity-analysis
description: Stress-test an estimate against the assumptions behind it. Covers unmeasured confounding (E-values, robustness values, Oster delta, Rosenbaum Gamma, negative controls), IV exclusion violations, DiD parallel trends, RDD and synthetic-control placebos, partial identification, specification curves and multiverse analysis, and honest inference after a specification search. Use when someone asks how robust a result is, how much confounding would overturn it, what a referee will ask, or wants the most favourable specification.
user-invocable: true
license: Apache-2.0 AND MIT
metadata:
  version: "1.0.0"
  origin: "adapted"
  credit: "Adapted from compound-science by James Traina (MIT) and 2 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Robustness and Sensitivity Analysis

A sensitivity analysis answers one question: how wrong would an assumption have to be before the
conclusion changes? It does not show the assumption is true, and "robust" without a named
assumption and a stated size of violation is a slogan. This skill picks the right check for the
design, runs it on the right scale, and reports all of it.

## Rules that apply every time

1. **Name the assumption, the parameter and the size.** "The estimate survives a confounder
   associated with exposure and outcome by a risk ratio of 2.5 each" is a finding. "The result is
   robust" is not.
2. **Name the primary analysis before running any alternative.** One specification is the
   pre-specified one. Everything else is a defensible alternative, listed with the design risk it
   tests. Write this down first.
3. **Report the whole set.** If asked for "the most favourable specification", "the one that
   works" or "the version without the weak columns", do not choose. Say that picking by outcome
   turns a sensitivity analysis into a search, and give every specification that was run, failed
   ones included, with the primary one marked. Offer to add specifications only for a stated
   design risk, never for a hoped-for result.
4. **A check must be able to fail.** Before running it, say what result would count as failure.
   A check that cannot fail (a placebo with no power, a "robustness" column that barely changes the
   sample) is theatre; see `references/specification-curve-and-multiverse.md`.
5. **Stay on the scale.** E-values and the bias factor are ratio-scale. Never apply a ratio bias
   factor to a risk difference or a mean difference, and never search an additive estimate for
   "the factor that makes it zero".
6. **No invented thresholds.** Benchmarks come from the data (the strongest measured covariate)
   or from the field's own judgement, stated and argued. Cutoffs such as "delta above 2 is very
   robust" are not in the literature they cite.
7. **Private data stays where it is.** Run scripts on the person's machine or institutional
   compute. A table that leaves a private chat goes through `phi-deidentification` first.

## Which check, for which design

| Design or worry | Primary method | Also | Read |
|---|---|---|---|
| Observational, unmeasured confounding, any outcome type | E-value (ratio scale), or robustness value for a regression | benchmark against measured covariates | `references/unmeasured-confounding.md` |
| Regression with a treatment coefficient | Cinelli and Hazlett robustness value, Oster delta | negative controls | same |
| Matched pairs | Rosenbaum Gamma | amplification | same |
| Instrumental variable | exclusion violation bounds (Conley, Hansen and Rossi) | weak-IV robust inference | `references/design-based-checks.md` |
| Difference in differences, event study | HonestDiD bounds, pre-trend power (Roth) | functional form | same |
| RDD, synthetic control, interrupted series | placebo cutoffs, placebo in space and in time | bandwidth and donor sweeps | same |
| A conclusion that needs no strong assumptions | partial identification, breakdown frontier | | same |
| "How much do my choices matter?" | specification curve, multiverse | joint tests, multiplicity | `references/specification-curve-and-multiverse.md` |
| Many analyst choices were tried already | honest inference after search | holdout, null calibration | same |
| A scripted set of 2 to 16 alternatives | the sensitivity-specification contract | | `references/sensitivity-specification-contract.md` |
| Writing it up | report template | | `references/report-template.md` |

Mediation and Mendelian randomisation sensitivity belong to `causal-genomics`; use it for
mediational E-values and for mediation assumptions.

## Scripts (standard library only, tested on invented data)

Run from the skill folder. Each prints JSON and exits 2 on invalid input.

```bash
python3 -I scripts/evalue.py evalue --measure rr --est 3.9 --lo 1.8 --hi 8.7      # E-value 7.26, interval 3.0
python3 -I scripts/evalue.py evalue --measure or --est 0.70 --lo 0.55 --hi 0.89 --common
python3 -I scripts/evalue.py adjust --rr 2.0 --rr-eu 3 --rr-uy 3                 # bias-adjusted risk ratio
python3 -I scripts/confounding_bounds.py rv --estimate 0.0973 --se 0.0233 --dof 783
python3 -I scripts/confounding_bounds.py oster --beta-short 1.0 --r2-short 0.1 --beta-ctrl 0.6 --r2-ctrl 0.4
python3 -I scripts/confounding_bounds.py rosenbaum --pairs 30 --positive 24
python3 -I scripts/confounding_bounds.py mde --n-total 400
python3 -I scripts/spec_contract.py validate examples/specs-example.json
python3 -I -m unittest discover -s tests                                        # known-answer tests
```

The Oster calculator uses the published approximation; for the exact solution use `psacalc`
(Stata) or `robomit` (R). Nothing here replaces `sensemakr`, `EValue`, `HonestDiD` or `rbounds`
for a full analysis; the scripts exist so that the arithmetic can be checked and the common
mistakes listed in `references/unmeasured-confounding.md` are not repeated.

## Where this skill stops

| Question | Goes to |
|---|---|
| Does the design support causal language at all? | `causal-identification-gates` (it calls this skill for the quantitative part) |
| Which estimator, which standard errors? | `econometrics-toolkit` |
| Sensitivity of a Bayesian model to its priors | `statistical-modeling-bayes` |
| How effects vary across people | `causal-heterogeneity-policy-learning` |
| Analysis of a randomised trial | `clinical-biostatistics` |

This skill is for checking your own analysis. It does not explain how to search for significance,
and a request to do so is answered by rule 3.

## Sources and credit

Methods are from the papers named in each reference. Parts of the structure and wording are
adapted from MIT and Apache-2.0 skill projects; see `PROVENANCE.md` and `LICENSE-UPSTREAM`.

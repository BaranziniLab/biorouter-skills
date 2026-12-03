# Appraisal lenses, keyed to design

A paper is appraised with the lens for the design it actually used, not the design its title
claims. State the design and, for a hybrid paper, one primary and at most one secondary lens. Then:

1. Name the bias tool for that design and its version. Record the result you are judging (outcome,
   time point, comparison, estimate), because bias is judged per result.
2. Name the reporting guideline that fits and note which of its items the paper does not report.
   Reporting is not the same thing as validity: a well-reported study can be biased and a briefly
   reported one can be sound.
3. Write the "supports" and "does not support" lines from the table below.
4. Report each domain with its judgement and the reason for it. A tally of passed items is not a quality score and is never reported as one.

Tools and guidelines are named, never reproduced: their items belong to their authors. Versions
move, so look at the guideline's own site or the EQUATOR Network library for the current one before
you cite a version, and say which version you used. This is research reading, not clinical advice.

## The lenses

| Design | Bias or quality tool (check version) | Reporting guideline | Look hardest at |
|---|---|---|---|
| Randomised trial: parallel, cluster, crossover | Cochrane RoB 2 (the variant for the design); domains: randomisation process, deviations from intended interventions, missing outcome data, outcome measurement, selection of the reported result | CONSORT (2025 update; extensions for cluster and crossover) | which estimand (assignment or adherence), who was analysed, missing data, prespecification, subgroup claims |
| Non-randomised study of an intervention | ROBINS-I; a revised version (V2) has been in circulation, so state which one you used; domains include confounding, participant selection, classification of interventions, deviations, missing data, outcome measurement, selection of the reported result | STROBE; TREND for non-randomised evaluations | confounding and how it was handled, immortal time, time zero, selection into the study |
| Cohort, case-control, cross-sectional | ROBINS-I or ROBINS-E where the exposure is the question; Newcastle-Ottawa is widely used and coarse | STROBE (design-specific checklists) | exposure measurement, confounders measured and not, loss to follow-up, temporal order |
| Diagnostic accuracy | QUADAS-2; a newer QUADAS version exists, so check which is current; domains: patient selection, index test, reference standard, flow and timing | STARD (2015) | spectrum of patients, threshold chosen on the same data, verification bias, who read the reference |
| Prediction model, development or validation, including machine learning | PROBAST (and its AI extension); domains: participants, predictors, outcome, analysis | TRIPOD+AI (2024); TRIPOD-LLM for language-model work | leakage across the split, events per predictor, calibration, external validation, clinical use stated |
| Systematic review or meta-analysis | AMSTAR 2 for the review; ROBIS for bias in the review process; certainty of the body of evidence per outcome with GRADE | PRISMA 2020; MOOSE for observational reviews | search, selection, risk of bias in the included studies, heterogeneity, small-study effects, which studies drive the pooled estimate |
| Qualitative study | CASP qualitative checklist or the JBI checklist | COREQ (interviews and focus groups); SRQR | sampling logic, reflexivity, whether the themes are shown in data, transferability |
| Animal study | SYRCLE risk-of-bias tool | ARRIVE 2.0 | randomisation, blinding, sample size basis, the unit of analysis (animal, cage, litter), sex |
| Laboratory or mechanism study (cells, tissue, biochemistry) | no single tool; use the design lenses in `reading-note.md` and the controls list below | the venue's reporting checklist; MDAR where the journal uses it | controls, replicates (biological versus technical), reagent identity, whether an effect is measured or only inferred |
| Omics or computational discovery | no single tool; check the items below | the closest of STROBE, STREGA for genetic association, REMARK for prognostic markers | batch and confounding by design, multiple testing, validation in independent data, leakage |
| Genetic association and Mendelian randomisation | instrument assumptions stated and tested; no single tool | STREGA; STROBE-MR | instrument strength, pleiotropy checks, population stratification, overlap of samples |
| Economic evaluation | an economic-evaluation quality checklist, for example the BMJ Drummond checklist | CHEERS 2022 | perspective, time horizon, source of effect estimates, uncertainty analysis |
| Case report or case series | JBI case series or case report checklist | CARE | what a single case cannot show; follow-up; consent |

Use `systematic-review-prisma` when the person needs a formal extraction table across studies, and
`manuscript-peer-review` for a manuscript that is under review.

## What each design can and cannot support

Write one "Supports" and one "Does not support" line in the note for the design at hand.

| Design | Can support | Cannot support without more |
|---|---|---|
| Randomised trial | the effect of assignment on the measured outcome in the people studied, if randomisation, follow-up and outcome measurement hold | the effect of actually taking the treatment unless analysed for it; effects beyond follow-up; subgroup effects without a prespecified interaction test; people unlike those enrolled |
| Cohort or case-control | an association, adjusted for what was measured | cause, unless the design addresses confounding, time zero and selection; effects of an intervention the data do not isolate |
| Cross-sectional | prevalence and association at one time | order in time, incidence, cause |
| Diagnostic accuracy | sensitivity and specificity at the threshold, in a spectrum like the study's | usefulness for patients, performance in another spectrum or setting, a threshold chosen on the test data |
| Prediction model | discrimination and calibration in the validation data | that the model changes decisions or outcomes; transport to another site or period without external validation; that a feature importance is biology |
| Meta-analysis | a pooled estimate of the included studies, with the review's search and bias limits | more than the included studies' quality allows; cause from pooled observational studies |
| Qualitative | what participants said and the themes drawn from it | how common a view is; effects |
| Animal or cell work | an effect in that model under those conditions | an effect in people; a mechanism from a phenotype alone; sufficiency from necessity |
| Omics or computational discovery | a candidate list or pattern in these data | that a gene or signature is a target; function from expression; results in a platform or cohort unlike this one |
| Mendelian randomisation | an estimate under stated instrument assumptions | cause if pleiotropy or stratification is not addressed; effects of treating in adults for a lifelong exposure |
| Economic evaluation | cost and effect under the stated model and perspective | savings in a setting with other prices or care pathways |

## Questions that apply to every design

- What is the question, the unit, the estimand and the comparator, in the paper's own terms?
- Which results were prespecified (registration, protocol, statistical plan) and which are
  exploratory? Where is the registration, and does the paper match it?
- Are the effect sizes shown as absolute as well as relative, with intervals and denominators?
- Is a significant p value taken for importance, or a non-significant one for no effect?
- Were many outcomes, subgroups or models tried? Which one is reported and why?
- Was a threshold, cutoff or hyperparameter chosen on the data used to judge it?
- Do the abstract, the text, the tables and the figures report the same numbers?
- Who funded it, who is employed by the sponsor, and what do the authors declare?
- What does it leave out: people, settings, outcomes, harms, follow-up?
- Is the data, code or protocol available, and is the statement specific?

## Controls and checks for mechanism work

Negative, positive and vehicle controls; rescue or add-back; perturbation efficiency; reagent
identity and validation; biological replicates versus repeated measures of one sample; blinded
scoring; the same effect by an independent method; an in vitro result connected to the in vivo
claim. A phenotype is not a mechanism, and an expression change is not function.

## Certainty across several papers

When the person has several papers on one question, certainty is judged per outcome across the
body of evidence (GRADE), by the domains risk of bias, inconsistency, indirectness, imprecision
and publication bias. One paper's note never assigns a certainty rating to a question on its own.

## Severity words

Rank what you find by effect on the paper's own claim: *changes the conclusion*, *weakens the
conclusion* (direction holds, size or reach does not), *limits the scope*, or *presentation only*.
This is a reading judgement. It is not a score and not an acceptance decision.

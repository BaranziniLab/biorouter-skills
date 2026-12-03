# Evaluation types and claim ceilings

A claim about performance is only as strong as the evaluation behind it. Before judging a claim,
write down which kind of evaluation produced it, then check that the wording stays under that
kind's ceiling. This guide is original to Biorouter; the idea of declaring an evaluation type per
claim comes from HKUSTDial/Supervisor-Skills and Imbad0202/academic-research-skills-codex
(CC BY-NC-SA 4.0 and CC BY-NC 4.0), taken as an idea only and written here in new words.

## The types

| Type | What was done | Ceiling on the wording | Prohibited patterns |
| --- | --- | --- | --- |
| Silver standard | Labels come from another model, a rule, a database or an automatic pipeline, not from expert review | "agrees with", "recovers", "reproduces the annotation of" | "accurate", "correct", "validated", "diagnostic accuracy" |
| Gold standard, single reader | One expert or one assay defines truth | "agrees with the reference reader" | "ground truth" without saying whose; no agreement statistic |
| Gold standard, adjudicated | Several experts with a stated adjudication rule | "accuracy against the adjudicated reference" with the rule | Dropping the cases that were not adjudicated |
| Retrospective, internal | Hold-out from the development data or cohort | "in this cohort", "internally validated" | "generalises", "clinically useful" |
| External, retrospective | Different site, period or population, fixed before looking | "externally validated in X" | Tuning on the external set, then calling it external |
| Prospective, observational | Predictions recorded before outcomes, no change to care | "prospectively evaluated" with the registration | Calling a retrospective replay prospective |
| Randomised or impact study | Care is changed or compared | Effect on the outcome the study measured | A different outcome than the registered one |
| Benchmark | A named public set with a fixed protocol | Rank or score on that benchmark and version | "best", "state of the art" without conditions (see `claim-strength.md`) |
| Simulation | Data generated from a stated model | "recovers the simulated effect" | Applying the result to patients |
| Case study or example | A chosen instance | "illustrates" | Any rate, any comparison |
| Self-evaluation | The method's authors, or the method itself, grade the output | "self-assessed" | Treating the score as independent evidence |

## Biomedical silver-standard examples

- Cell types called by a reference-mapping tool, then used as the truth for a new classifier.
  The result is agreement with that tool, not accuracy.
- Diagnoses taken from billing codes or an NLP extraction of notes. Claims are about the code
  or the extraction, unless a chart-review sample gives a measured positive predictive value.
- Variant pathogenicity from a database that was itself built from predictors. Circularity
  limits the claim to consistency.
- A large language model grading another model's answer. Report it as a model-graded score and
  give the agreement with a human-graded sample.

## How to apply it

1. For each headline claim, add an `evaluation_type` column to the claims ledger. The ledger checker
   ignores extra columns, so it is a note for the reader, not a rule the script enforces.
2. Check that the type is stated in the methods and again where the claim is made (abstract,
   conclusion). A type that appears only in the methods is a finding.
3. Check that the verbs stay under the ceiling. Replace "accurate" with "agrees with" for silver
   standards; replace "validated" with the narrower thing that was done.
4. Check that data leakage is ruled out for the type: tuned thresholds, shared patients across
   splits, labels derived from features used by the model, and test sets that the developers
   looked at.
5. When a ceiling is exceeded, the status is `OVERCLAIM` (see `claim-strength.md`), with the
   sentence and the proposed weaker wording.

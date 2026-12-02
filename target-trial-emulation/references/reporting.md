# Reporting

Report in this order of authority, and check current versions of each guideline before submission,
because they are revised.

1. **TARGET** (Transparent Reporting of Observational Studies Emulating a Target Trial; Cashin and
   colleagues, 2025). A reporting checklist for studies that emulate a target trial. Report the target
   trial protocol table, how each element was emulated and where it fell short, as the first part of
   the methods.
2. **RECORD** (Benchimol and colleagues, 2015) or **RECORD-PE** for pharmacoepidemiology (Langan and
   colleagues, 2018). They extend STROBE for routinely collected data: how the data were gathered, the
   code lists and algorithms, the validation of the codes, the linkage and the data cleaning. Use
   RECORD-PE for a drug study.
3. **STROBE** (von Elm and colleagues, 2007) as the base for any observational study.

## What the report must say

- The target trial protocol table, and the emulation with its imperfections, rated exact, approximate
  or not emulable.
- Time zero for each arm, the washout, the grace period in days, and what ends follow-up.
- The cohort attrition table with the small-cell rule applied.
- Code lists with vocabulary and version, and any published validation (or that none is known).
- Confounders, when they were measured, the propensity score model and the overlap and balance
  diagnostics before and after weighting.
- The estimator, the weight distribution and any truncation.
- Negative controls chosen in advance and what they showed.
- The sensitivity analyses and the quantitative bias analysis from `robustness-and-sensitivity-analysis`.
- Absolute and relative effects with intervals.
- The bias most likely to be strongest, the most assumption-dependent element and what the result does
  not show.
- Data source, approvals (IRB determination and agreement) and who can reach the data.
- Causal wording only as the gate allowed it (`causal-identification-gates`).

## Wording

Describe the estimate as the observational analogue of the trial contrast, name the analysis as
intention-to-treat analogue or per-protocol analogue, and state that residual confounding remains
possible. Do not describe a weighted association as a causal effect without the design support, and do
not describe an emulation as equivalent to a randomised trial.

## Before anything leaves a private chat

Every table, figure and sentence in an export holds counts only, with small cells handled, and has gone
through `phi-deidentification` if it came from identified data. Do not paste output from the warehouse
into a public chat, a shared document or a manuscript draft without that step.

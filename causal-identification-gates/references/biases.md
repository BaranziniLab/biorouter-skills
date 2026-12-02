# Biases that break causal comparisons

Each entry gives the bias, how it arises, how to spot it, and the design fix. The fix is a change to
the design or the estimand, not a regression adjustment: most of these biases cannot be adjusted away.
Observational comparisons of treatments in health records are laid out step by step in
`target-trial-emulation`; this file is the lookup.

## Immortal time bias

Follow-up time during which the outcome cannot occur is assigned to the treated group. Typical case:
treatment is defined as "ever received drug X during follow-up", so a person must survive long enough
to receive it. Spot it: a gap between cohort entry (or diagnosis) and the start of exposure, or
exposure defined by something that happens after time zero. Fix: set time zero where eligibility,
assignment and follow-up start together, assign strategies at that moment (clone and censor for
strategies that unfold over time), or treat exposure as time-varying, with unexposed person-time
before the first dose counted as unexposed.

## Prevalent user bias

People already on a treatment at the start of follow-up are survivors of its early risks and
tolerators of its side effects. Their outcomes understate early harm and overstate the benefit. Spot
it: exposure defined as "current user" at entry, or no look-back window to establish a new start.
Fix: a new-user design, with a washout period before first use and the same index rule for comparators.

## Confounding by indication

The reason a treatment is given is itself linked to the outcome: sicker people get the drug, so the
drug looks harmful. Spot it: an untreated comparator that is healthier by selection. Fix: an active
comparator for the same indication, restriction to people for whom the choice was a real one, and
adjustment for severity measured before the decision. Where severity is poorly recorded, say so and
quantify the leftover.

## Collider bias and index-event bias

Conditioning on a common effect of two causes opens a spurious path between them. Index-event bias is
the case where a cohort is defined by an event (hospitalisation, a diagnosis), so exposure and outcome
causes become associated within it. Spot it: restricting to, stratifying on, or adjusting for something
both exposure and outcome influence. Fix: do not condition on it; if the cohort must be defined by an
event, state it and look for negative-control associations that should be null.

## M-bias

A pre-treatment variable that is a collider of two unmeasured causes, one of the exposure and one of
the outcome, creates bias when adjusted for. It is real but usually small, and it is not a reason to
skip adjustment for variables that plausibly cause both exposure and outcome. Fix: decide by the
graph (see `dag-in-code.md`), not by a rule of thumb; when a variable is ambiguous, report the estimate
with and without it.

## Table 2 fallacy

Reading the coefficients of the covariates in an outcome model as their own causal effects. The model
was chosen to estimate one effect; the other coefficients are adjusted for different things and often
include mediators or colliders of their own. Fix: report one estimand per model, and give a separate
adjustment set to each effect that is to be read causally.

## Post-treatment selection and bad controls

Adjusting for, restricting to, or selecting on a variable the treatment changes (opened the email,
completed the programme, survived to follow-up, was admitted) blocks part of the effect or opens a
collider path. Fix: define the population and covariates at or before time zero; if the question needs
the effect among those who respond, that is a principal-stratum estimand and needs its own assumptions.
The intention-to-treat comparison of everyone assigned is the safe default.

## Informative censoring and loss to follow-up

People leave follow-up for reasons tied to the outcome, so the people who remain are not a random
sample. Spot it: censoring rates that differ by arm or covariate. Fix: record the reasons, model
censoring and weight, run an analysis under worse-case assumptions, and say how much of the follow-up
was lost.

## Reverse causation and protopathic bias

Early signs of the outcome change the exposure: a drug given for symptoms of the disease it is blamed
for. Spot it: exposure shortly before diagnosis. Fix: a lag window that discards exposure in the period
before the outcome could be detected, and a check of how the estimate moves with the lag.

## Measurement error and misclassification

Exposure, outcome and confounders recorded with error. Non-differential error in exposure usually
biases toward no effect for a binary exposure, but not always, and error in a confounder leaves residual
confounding. Spot it: validation data or a recording process that differs by group. Fix: validation
substudy or a quantitative bias analysis; state that the direction is not guaranteed.

## Time-varying confounding affected by earlier treatment

A confounder at one time is itself changed by earlier treatment, so ordinary regression adjustment is
wrong either way (adjusting blocks an effect path, omitting leaves confounding). Fix: methods built for
it (marginal structural models with inverse probability weights, the parametric g-formula, or
sequential g-estimation).

## Selection into the sample

The people in the data got there through a process tied to exposure and outcome (a clinic population,
volunteers, those with a recorded lab test). Fix: define the target population, compare it with the
study sample, and weight or restrict where the data allow; otherwise state that the estimate applies to
the sample.

# Negative controls, then the hand-off to bias analysis

Adjustment makes a result less biased only if the adjustment set is right. Negative controls are a
way to look for the bias that remains, and quantitative bias analysis is a way to say how large it
would have to be to change the answer.

## Negative control outcomes

An outcome the strategies cannot plausibly affect, but that shares the same confounding and the same
ascertainment structure as the real outcome (Lipsitch, Tchetgen Tchetgen and Cohen, 2010). If the
adjusted analysis finds an effect on it, something other than the treatment is moving the result:
confounding, differential outcome capture or selection. Choose it from subject knowledge before
looking at results, state why no effect is expected, and write what a null and a non-null result
would mean.

## Negative control exposures

An exposure that cannot plausibly affect the real outcome but that is chosen by the same kinds of
people for the same kinds of reasons, for example a treatment for an unrelated condition given in the
same clinics. An association between it and the real outcome points to confounding that the design
shares.

## How to read them

- A null result on a negative control does not prove the real result is unbiased. It shows one
  pathway of bias is not large. Say so.
- A non-null result is a finding about the design. Do not adjust the real estimate by the negative
  control's estimate without a method that justifies it, and never report a result as corrected
  because a control looked clean after repeated tries.
- Fix the list of controls before the real outcome is analysed. Choosing them afterwards, or rerunning
  until a control passes, defeats the purpose.
- If no credible negative control exists, write that and the reason. A written reason is better than a
  weak control.

## Hand-off to quantitative bias analysis

When the design, the diagnostics and the controls are done, the question left is how far unmeasured
confounding, exposure misclassification, outcome misclassification or selection could move the
result. That belongs to `robustness-and-sensitivity-analysis`. Give it:

1. The estimand and the estimate with its interval, on the absolute and the relative scale.
2. The biases from the bias table that remain, ranked by this skill's judgement of strength.
3. What is known about each from the source: sensitivity and specificity of the code sets if any are
   documented, follow-up completeness by arm, and the covariates that were not measured.
4. The hypothetical strength of an unmeasured confounder that the person finds plausible, in their own
   subject terms, not a value picked to get a good result.

Quantities such as an E-value (VanderWeele and Ding, 2017) are computed there. Report them beside the
estimate, not instead of the diagnostics.

## Where causal language is decided

`causal-identification-gates` decides whether the design can bear causal wording. It calls this skill
for observational treatment comparisons, and this skill passes it the protocol table, the checklist
record and the list of caveats. Do not write "causes", "prevents" or "reduces" in the report until the
gate returns a pass or a caveated pass with the caveats stated beside the claim.

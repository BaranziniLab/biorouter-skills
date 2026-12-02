# Reasoning errors a red-team reviewer checks

Written for Biorouter in original wording. Each entry says what the error is, what it looks like in an analysis, and the question that exposes it. The five below are the ones that most often survive a statistically careful review. `preregistering-analysis/statistical-fallacies.md` covers the analysis-process errors (p-hacking, HARKing, optional stopping, leakage); this file covers errors of inference.

## Ecological fallacy

**The error.** Treating a pattern in group averages as a pattern in the individuals inside the groups.

**Looks like.** Counties with higher average income have lower average disease rates, so "richer people are healthier". The county data cannot say who in each county was sick.

**Ask.** Is the unit of the data the same as the unit of the claim? If the data are aggregates and the claim is about people, what individual-level data would settle it, and is there any?

## Berkson's paradox

**The error.** Two traits look negatively associated (or an association looks different) only because the sample was selected on one of them, or on something both cause.

**Looks like.** Among hospital inpatients, two diseases appear unrelated or inversely related, because either one alone was enough to be admitted. Among published studies, a method looks good or bad in ways the full population of studies would not show.

**Ask.** How did a unit get into the dataset? Would the association survive in people who were not selected? Is the selection variable a common effect of the two you are relating?

## Base-rate neglect

**The error.** Reading a test or a score as if the condition were common when it is rare, so most positives are false positives.

**Looks like.** A classifier with 95% sensitivity and 95% specificity is described as "95% accurate", then used where 1 in 1,000 is affected. About 50 of every 51 positives are false.

**Ask.** What is the prevalence in the population where this will be used, and what is the positive predictive value there? Was prevalence in the test set the prevalence in the target setting?

## Regression to the mean

**The error.** Seeing an extreme value followed by a less extreme one and crediting an intervention for the change.

**Looks like.** Patients enrolled because their measurement was highest improve at follow-up with no treatment effect. A "top decile" group is selected on one noisy measurement and shows a smaller value on the next.

**Ask.** Was the group chosen because its first measurement was extreme? Is there a comparison group chosen the same way but not treated?

## Reverse causality

**The error.** Assuming the arrow runs from the exposure to the outcome when the outcome, or its early stage, may produce the exposure.

**Looks like.** People with a poor appetite are found to eat less of a food and also to have a disease that is in its early stage. Low activity "causes" a condition that was already limiting activity.

**Ask.** Could the outcome, or something that precedes it, have changed the exposure? What does the time order in the data actually show, and was the exposure measured before the outcome could have affected it? For a causal claim, use `causal-identification-gates` when that skill is installed.

## How to use this list

Pick the entries the conclusion could plausibly fall into. Ask the question. Report an entry as an issue only when the question has no answer in the data or the plan, and name the evidence that would settle it.

# Estimation

Choose the estimator from the contrast, the outcome type, the exposure type and the follow-up
structure. Write the plan before outcomes are seen. Do not name a technical model the data cannot
support: a model that needs time-varying confounders is not available if the source records
confounders once.

## Confounders

List baseline confounders from subject knowledge and a written causal graph, not from whatever is in
the table. Every one is measured in the look-back window at or before time zero. Do not adjust for
variables that are caused by treatment (mediators, or consequences of it), and do not adjust for
colliders. Adjusting for everything available is not a strategy. See
`causal-identification-gates` for the graph rules and for when a design can bear causal wording.

Measure disease severity and the reason for treatment as well as the source allows. In routine data
these are weakly captured, which is why confounding by indication is the usual strongest bias.

## Propensity scores

Model the probability of starting each strategy given baseline confounders (Austin, 2011). The score
is a tool for balance, not a result. Report:

- **Overlap**: the distribution of the score in each arm. Where one arm has no counterpart, the
  effect is not identified for those people. Restrict or trim to the region of overlap and say the
  estimand now describes that population.
- **Balance**: standardised differences for every confounder before and after weighting or matching
  (Austin, 2009), and a table that shows them. Do not rely on a significance test of the difference.
- **Model sensitivity**: a flexible score model, or a second specification, and the same conclusion
  from both.

Do not interpret the score model's coefficients as effects of those covariates (the Table 2 fallacy,
Westreich and Greenland, 2013).

## Inverse probability weighting

Weight each person by the inverse of the probability of the strategy they received. Stabilise the
weights, check their distribution, and look at the largest ones: a handful of huge weights means the
estimate rests on a few people. Truncation trades variance for bias and must be reported with the
threshold chosen before looking at the outcome. Use robust or bootstrap standard errors that account
for the weighting.

For censoring in a cloned design, use inverse probability of censoring weights the same way (Cole
and Hernan, 2008).

## Marginal structural models

When confounders change over time and are affected by earlier treatment, ordinary regression
adjustment fails, and weighted marginal structural models with time-varying, stabilised weights are
a standard answer (Robins, Hernan and Brumback, 2000). They need treatment and confounder histories at
each interval and the assumption of no unmeasured time-varying confounding. Report weight diagnostics
at each interval.

## The parametric g-formula

An alternative for sustained strategies: model the outcome and each time-varying confounder over time,
then simulate what the outcome distribution would be under each strategy (Robins, 1986). It handles
treatment-confounder feedback and lets the strategies be compared directly, but it depends on
correctly specified models for every piece, so report the check that it reproduces the observed data
under the observed treatment.

## Doubly robust and targeted estimators

TMLE for a point exposure, and LTMLE for longitudinal strategies, combine outcome and treatment models
and are consistent if either is right, with flexible learners and valid inference (van der Laan and
Rose, 2011; Petersen and colleagues, 2014). They are a way to estimate, not a way around design: they
do not fix a wrong time zero, a bad comparator or unmeasured confounding. Their implementation and
choice of learners belong to the statistical team; this skill only points to them.

## Analysis families

| Outcome | Family |
|---|---|
| Time to event | Pooled logistic or Cox models that give a risk curve, with weights; report risks and risk differences, not only hazard ratios, because hazard ratios depend on who is still at risk |
| Binary at a fixed time | Weighted risk difference and risk ratio |
| Repeated or continuous measures | Weighted longitudinal models with attention to informative dropout |
| Counts or rates | Weighted Poisson or negative binomial models with an offset for time |

Report the absolute scale (risk, risk difference, number needed to treat only if clinicians want it
and with its limits stated), alongside the relative one.

## What is out of scope here

Estimators for a named econometric design (difference in differences, instruments, regression
discontinuity) go to `econometrics-toolkit`. Mendelian randomisation goes to `causal-genomics`.
Effect heterogeneity goes to `causal-heterogeneity-policy-learning`.

# Bias table

Each bias below is a design problem first. The right-hand column is the design fix, not a model
adjustment. Review all of them for any comparative study in routine-care data, and say in the
report which applies and what was done.

| Bias | What goes wrong | Design fix |
|---|---|---|
| Immortal time | A stretch of follow-up in one arm in which the outcome cannot occur by definition, because exposure is defined by something that happens later (a second prescription, a cumulative amount) | Align eligibility, assignment and follow-up at one time zero. Classify people by the strategy they follow from time zero, or clone, censor and weight. Never classify exposure by the future |
| Prevalent user (depletion of susceptibles) | People already on treatment are survivors of early adverse events and early failures, so the drug looks safer or better | New-user design with a washout before time zero. If impossible, state the limit and do not word the result as causal |
| Confounding by indication | The reason a person was treated also affects the outcome, and sicker or healthier people are channelled to one drug | Active comparator started for the same indication. Measure severity and indication as well as possible in the look-back. Negative controls to detect what remains. Quantitative bias analysis to bound it |
| Collider and index-event bias | Conditioning on a shared effect, such as restricting to people who have had a hospitalisation, or to a population defined by an event that both treatment and unmeasured causes affect, opens a spurious path | Define eligibility on information that precedes treatment and does not depend on it. Do not adjust for variables caused by both. Draw the graph and check what restricting does to it |
| Selection on post-treatment variables | Excluding or adjusting by something that happens after time zero, such as a good adherence record or a second visit, selects people by the effect of treatment | Fix eligibility at time zero from information known then. Move post-baseline variables to the time-varying part of the model only for the contrast that needs them |
| Informative censoring | Leaving the data source, stopping a drug or being lost is related to prognosis, so the people left differ from the people censored | Name each censoring event. Model censoring with time-varying predictors and use inverse probability of censoring weights. Check that follow-up completeness is similar in the arms |
| Exposure misclassification | Dispensed is not taken. Unseen cash purchases, samples and care outside the system hide exposure | Use dispensing with days supplied, a grace period for gaps, and a sensitivity analysis with a stricter definition. Check capture against the source's own validation, if any is documented |
| Outcome misclassification | Billing codes miss events or add false ones, and capture differs by arm | Prefer outcomes with a validated code set or a lab-based definition. Compare capture between arms, and add a quantitative bias analysis for misclassification |
| Healthy adherer and healthy user | People who stick to treatment also do other things that improve outcomes | Active comparator with similar adherence behaviour. A negative control outcome that adherence should not affect |
| Missing data | Missing labs or covariates are not at random, because tests are ordered when a clinician is worried | Treat the ordering as information, state the pattern, use a method that matches it, and show whether the result moves |
| Linkage and health-system capture | Care outside the system is invisible and differs by arm, and linked records may not match for some groups | Say what is linked and verified, restrict to people with enough observed history before time zero, and treat unstated linkage as unverified |

## What to say in the report

- The bias most likely to be the strongest in this study.
- The design element that rests most on untestable assumptions.
- The result that is easiest to over-interpret, and the wording that avoids it.

## Weights are not a cure

Propensity scores, weighting and machine-learning learners balance measured covariates. They do not
remove confounding by anything unmeasured. A claim that they do is a fail in review.

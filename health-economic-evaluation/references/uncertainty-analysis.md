# Uncertainty analysis and the way results are shown

An economic evaluation is a forecast made from imperfect inputs. The uncertainty analysis is part of
the result, not an appendix.

## Four kinds of uncertainty

- **Parameter uncertainty:** the inputs are estimates. Handled by deterministic and probabilistic
  sensitivity analysis.
- **Structural uncertainty:** the model could be built differently. Handled by scenarios.
- **Methodological uncertainty:** choices such as the discount rate or the perspective. Handled by
  scenarios on the reference case.
- **Heterogeneity:** real differences between groups of patients. Handled by separate analyses by
  subgroup, not by an average, and reported as such. It is not uncertainty and should not be put in
  the same distribution.

## Deterministic sensitivity analysis

- **One-way:** change one parameter at a time across a plausible range, record the net monetary
  benefit, and show the results as a tornado diagram sorted by the width of the swing. The ranges
  come from confidence intervals, the spread of the evidence or stated plausible values, and not
  from an arbitrary plus or minus percentage.
- **Multi-way:** change a few linked parameters together, for example the drug price and the
  treatment effect, and plot a threshold analysis showing where the decision flips.
- **Scenario:** change a structural or methodological choice (horizon, discount rate, survival
  curve, inclusion of a cost category, an alternative effect source) and rerun.
- **Threshold analysis:** find the value of one input at which the decision changes, such as the
  highest price at which the treatment stays under the threshold.

## Probabilistic sensitivity analysis (PSA)

1. Give each uncertain parameter a distribution (see `inputs.md`).
2. Draw all parameters together, run the model, and store cost and effect for every strategy. Repeat
   for thousands of draws. Draw correlated parameters jointly.
3. Check convergence: the running mean of the incremental net benefit, and the CEAC at the chosen
   threshold, should stop moving. Report the number of draws and the random seed.
4. Summarise with the plane, the CEAC and the net benefit, below.

A PSA propagates the uncertainty you specified. It cannot fix a missing structural uncertainty or a
distribution that was never justified. A model that is nonlinear gives a probabilistic mean that
differs from the deterministic result at the mean inputs. Report the probabilistic result as the
headline and the deterministic one as the base case, and explain any gap.

## The cost-effectiveness plane

- Plot each draw as a point: incremental effect on the horizontal axis and incremental cost on the
  vertical axis. The four quadrants are: more effective and costlier (the usual case, decided by
  the threshold), more effective and cheaper (dominant), less effective and costlier (dominated),
  and less effective and cheaper (the decision is about accepting a loss to save money).
- Draw the threshold line through the origin with slope lambda. Points below and to the right of it
  favour the new option.
- Report the share of draws in each quadrant. A cloud that crosses an axis means the sign of the
  incremental cost or effect is itself uncertain.
- An ICER computed from a ratio of means is acceptable. A mean of ratios across draws is not.

## The acceptability curve (CEAC)

- For each threshold lambda, the CEAC gives the probability that a strategy has the highest net
  benefit. It is the share of draws in which a strategy wins.
- With more than two strategies, plot one curve per strategy. At each lambda the curves of all the
  strategies add to one.
- The CEAC gives a probability of being cost-effective, not a probability that the option is
  better. It does not show the size of the loss when the decision is wrong, which is what value of
  information measures.
- A **cost-effectiveness acceptability frontier** shows the strategy with the highest expected net
  benefit at each lambda, which is not always the strategy with the highest probability.

## Net monetary benefit

- NMB of strategy j is lambda times its effect minus its cost. The best strategy at a given
  lambda has the highest expected NMB. The incremental NMB between two is lambda times the
  incremental effect minus the incremental cost, and it is positive when the new option is
  cost-effective at that lambda.
- Because NMB is linear in cost and effect, it can be regressed on covariates and averaged without
  the problems of ratios. It needs lambda stated in advance, which is why results across a range
  are shown.

## The efficient frontier with three or more strategies

1. Order the strategies by cost.
2. Remove any that are dominated: a strategy that costs more and gives less effect than another.
3. Calculate ICERs between neighbours. If a strategy's ICER is higher than the next strategy's,
   it is extendedly dominated and removed. Repeat until the ICERs rise.
4. Compare ICERs between neighbours on the frontier with the threshold.

## Reporting uncertainty

- Report the expected cost and effect for each strategy with an interval from the PSA, and the
  incremental values with their intervals.
- Give the CEAC across a range of thresholds and the probability at the threshold of interest.
- Show the tornado and the two or three scenarios that matter. Say which inputs drive the result.
- Do not call the result "cost-effective" without saying at what threshold and with what
  probability.

## Sources to cite

- Briggs AH, et al. Model parameter estimation and uncertainty analysis: ISPOR-SMDM Task Force-6.
  Value in Health 2012;15(6):835-842.
- Stinnett AA, Mullahy J. Net health benefits: a new framework for the analysis of uncertainty in
  cost-effectiveness analysis. Medical Decision Making 1998;18(2 Suppl):S68-S80.
- Fenwick E, Claxton K, Sculpher M. Representing uncertainty: the role of cost-effectiveness
  acceptability curves. Health Economics 2001;10(8):779-787.
- Briggs A, Claxton K, Sculpher M. Decision Modelling for Health Economic Evaluation. Oxford
  University Press; 2006.

# Verification and validation

A model that runs is not a model that is right. Check it in layers, and record what was done so
the report can say so.

## Verification: does the code do what was intended

Run these on every model, early and again after each change.

- **Rows sum to one.** Every row of every transition matrix, in every cycle, sums to 1 and has no
  negative entries.
- **Cohort is conserved.** The state occupancy in each cycle sums to the starting size.
- **Death is absorbing** and nobody leaves it.
- **Set the effect to null.** Give both strategies the same inputs. Costs and QALYs must be
  identical and the incremental values zero.
- **Set one thing to an extreme.** Zero costs gives zero cost. Zero discounting changes totals in
  the expected direction. A utility of 1 in every state gives life years. A very high death rate
  empties the cohort within a cycle or two.
- **Hand calculation.** Work one or two cycles on paper and match the trace.
- **A closed form where one exists.** With a constant death rate r and no discounting, expected
  life years over a very long horizon approach 1 / r. The script's selftest uses this.
- **Change the cycle length.** Results should change little. If they swing, the cycle is too long
  or probabilities were converted wrongly.
- **Compare with a second implementation** (see `tools.md`). Match to the printed precision.
- **Code review by a second person.** The TECH-VER checklist lists what to look for in a spreadsheet
  or code model.
- **Same seed, same result.** The probabilistic analysis must be reproducible.

## Validation: is the model a fair picture of reality

- **Face validity.** Clinicians and others who know the condition read the structure, the
  assumptions and the outputs and say whether they are credible.
- **Internal validity** is the verification above.
- **Cross-validity.** Compare with other models of the same problem. Differences in results should
  be explained by differences in structure or inputs.
- **External validity.** Compare model outputs with data not used to build it, such as observed
  survival, event rates or costs in a registry or later trial.
- **Predictive validity.** Compare a past forecast with what later happened. It is rare and
  valuable.

The AdViSHE tool (Vemer and colleagues, 2016) gives a structured record of validation steps and is
a good way to report them. Keep a log of what was tested, what failed and what was changed.

## Common errors found in review

- A probability divided by the number of cycles rather than converted through a rate.
- A hazard ratio applied to a probability.
- Utilities above the general-population level for the age, or discount applied to costs only.
- Costs counted twice (a state cost plus a transition cost for the same event).
- Relative effects applied for the whole horizon with no comment.
- Independent draws for correlated parameters in the PSA.
- A normal distribution for a cost or a ratio, producing impossible draws.
- A negative ICER reported as if it were a value.
- A comparator that was not a realistic alternative.
- No convergence check on the PSA, or a seed not recorded.

## Sources to cite

- Eddy DM, et al. Model transparency and validation: a report of the ISPOR-SMDM Modeling Good
  Research Practices Task Force-7. Value in Health 2012;15(6):843-850.
- Vemer P, et al. AdViSHE: a validation-assessment tool of health-economic models for
  decision makers and model users. PharmacoEconomics 2016;34(4):349-361.
- Buyukkaramikli NC, Rutten-van Molken MPMH, Severens JL, Al M. TECH-VER: a verification checklist
  to reduce errors in models and improve their credibility. PharmacoEconomics 2019;37(11):1391-1408.

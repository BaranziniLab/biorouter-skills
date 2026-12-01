# Inputs: probabilities, effects, costs and utilities

Every parameter needs a value, a distribution for the probabilistic analysis, a source and a note
on its quality. Keep these in one table that the model reads, so changing an input changes it in
one place and the table can go into the report.

| Parameter | Base value | Range for one-way | Distribution | Source and quality | Assumption? |
| --- | --- | --- | --- | --- | --- |

## From rates and probabilities to the model's cycle

- A **rate** is events per person-time and can be rescaled by simple multiplication. A
  **probability** is the chance of at least one event over a stated time and cannot.
- Convert a probability over time T to a rate with `r = -ln(1 - p) / T`, and a rate to a
  probability over a cycle of length t with `p = 1 - exp(-r * t)`. This assumes a constant rate over
  the interval, which should be stated.
- Never divide a yearly probability by twelve to get a monthly one. The script's selftest shows the
  gap.
- Reported cumulative incidence at several time points can be used to estimate whether the rate is
  constant. If it is not, use a time-varying rate, a fitted parametric curve or tunnel states.
- **Competing risks.** Convert each exit to a rate, add the rates to get the total exit rate, find
  the probability of leaving the state in the cycle from the total, then split it among the exits
  in proportion to their rates.
- **Treatment effects.** A hazard ratio multiplies a rate. Apply it to the rate, then convert to a
  probability. A relative risk or odds ratio from a trial is tied to its follow-up time and needs
  care before it is applied to a different cycle. Say which measure the source reported, which the
  model needs, and how the conversion was done.
- **Survival curves.** Fit candidate parametric families (exponential, Weibull, Gompertz,
  log-logistic, log-normal, gamma, generalised gamma and flexible spline models) and choose using
  fit to the data, visual match, the plausibility of the long-term tail and external evidence, not
  fit statistics alone. The NICE Decision Support Unit's technical support document 14 (Latimer,
  2011) is the standard reference. Published Kaplan-Meier curves can be digitised and turned back
  into approximate patient-level data using the method of Guyot and colleagues (2012). Say it was
  reconstructed.
- **Background mortality** comes from a life table for the country, sex and age, and should be
  combined with disease-specific mortality so that nobody in the model has a lower risk of death
  than the general population without a stated reason.

## Treatment effects from the literature

- Prefer a synthesis of all relevant evidence (a network meta-analysis for several comparators)
  over a single trial. Say how the effect was transported to the model's population.
- A treatment effect on an intermediate outcome needs a link to final outcomes, with its own
  evidence and its own uncertainty.
- Adherence and discontinuation in practice are usually worse than in a trial. Model them
  explicitly when they matter.

## Costs

- Report quantities of resource use and unit prices separately. It lets others rerun with their own
  prices and makes the source of a surprising total easy to find.
- Match the cost categories to the perspective chosen. Do not mix a payer's price list with a
  societal perspective without saying so.
- Use one price year. Inflate older sources with an appropriate index and convert currencies by a
  stated method (market rates or purchasing power parity).
- Costs are positive and skewed. Use a gamma or log-normal distribution in the probabilistic
  analysis, not a normal one that could produce negative costs.
- Include costs of adverse events, monitoring, administration and, where the perspective calls for
  it, downstream costs in added years of life.

## Utilities

- Use preference-based utilities from an instrument (for example EQ-5D, SF-6D, HUI) with a value
  set for the target country, and say which. Utilities mapped from a non-preference instrument
  need the mapping function and its error.
- Utilities cannot exceed the general-population value for the same age. Check that a condition
  utility does not push a person above it, and consider scaling by age-specific norms.
- Where several conditions occur together, say how utilities are combined (multiplicative,
  minimum or additive of decrements) and why.
- A utility is bounded by 1 (and in rare cases below 0). A beta distribution fits a utility
  between 0 and 1. A utility decrement is positive and can use a gamma.

## Distributions for the probabilistic analysis

| Parameter kind | Distribution | Note |
| --- | --- | --- |
| Probability, proportion, utility between 0 and 1 | Beta (from mean and standard error, or from counts) | Use counts as alpha and beta when the data are events out of total |
| Set of probabilities that sum to one | Dirichlet | Keeps the set summing to one. Fit it to the multinomial counts |
| Cost, resource use count, utility decrement | Gamma, or log-normal | Both keep values positive |
| Relative risk, hazard ratio, odds ratio | Log-normal | Estimate the mean and standard error on the log scale |
| Regression or survival coefficients | Multivariate normal with the full covariance matrix | Draw all coefficients together so their correlation is kept. Never draw correlated parameters independently |
| Fixed by policy (the discount rate, a price list) | Fixed | Vary it in the deterministic analysis instead |

When a standard error is not reported, derive it from a confidence interval or sample size where
that is sound, and otherwise label the distribution an assumption and test wider ranges.

## Sources to cite

- Briggs AH, et al. Model parameter estimation and uncertainty analysis: a report of the
  ISPOR-SMDM Modeling Good Research Practices Task Force-6. Value in Health 2012;15(6):835-842.
- Latimer N. NICE DSU Technical Support Document 14: Survival analysis for economic evaluations
  alongside clinical trials, extrapolation with patient-level data. 2011.
- Guyot P, Ades AE, Ouwens MJNM, Welton NJ. Enhanced secondary analysis of survival data:
  reconstructing the data from published Kaplan-Meier survival curves. BMC Medical Research
  Methodology 2012;12:9.
- Briggs A, Claxton K, Sculpher M. Decision Modelling for Health Economic Evaluation. Oxford
  University Press; 2006.

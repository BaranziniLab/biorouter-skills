# Value of information

A cost-effectiveness analysis tells you which option looks best on current evidence. Value of
information asks the next question: if the decision is uncertain, how much would it be worth to
learn more before deciding. It is the expected gain from removing uncertainty, in the same
monetary units as net benefit.

## The quantities

- **EVPI, expected value of perfect information.** Draw parameters in the PSA. In each draw, take
  the net benefit of the best strategy for that draw (the decision made with certainty). Average
  those. Subtract the highest average net benefit of any strategy, which is the best decision now.
  The difference is the EVPI per person. It is the most any research could be worth.
- **EVPPI, expected value of partial perfect information.** The same idea for a single parameter
  or a group of parameters: how much would learning only these remove the cost of the wrong decision.
  It shows which evidence is worth gathering.
- **EVSI, expected value of sample information.** The value of a specific study of a stated size.
  It needs a model of the data the study would produce, and is the quantity that lets a study be
  designed and costed. Methods are in the references below.

## From per person to population

EVPI per person is multiplied by the number of people affected over the time the decision will
stand (the effective lifetime of the technology), discounted. Compare the result with the cost of
research. If the population EVPI is below the cost of any plausible study, more research is not
worth it, whatever the CEAC says. If it is large, EVPPI points to what to study.

## Doing it

- EVPI follows from the stored PSA net benefits for every strategy (the script computes it).
- Do not nest a second PSA inside each draw to get EVPPI if you can avoid it. The nested Monte
  Carlo method is slow and biased when the inner sample is small. Regression methods that smooth the
  net benefit against the parameters of interest (Strong and colleagues, 2014, using generalised
  additive models) are fast and standard. Other estimators exist, and the R packages named in
  `tools.md` implement some.
- The script's binned EVPPI is a classroom device. It splits draws into groups on one parameter and
  takes the best group average. It is biased upward and unstable with few draws, and must not be
  quoted in a report.
- Use enough PSA draws that the EVPI itself has stabilised. EVPI is more demanding than a mean.
- Parameters that are correlated must be considered together.

## Reading the results

- EVPI is zero when one strategy wins in every draw. It is highest near the threshold at which the
  decision changes.
- A high EVPPI on a parameter says it matters to the decision, not that the parameter is poorly
  known in absolute terms.
- Present EVPI and EVPPI across a range of thresholds, and the population value with its
  assumptions about size, time and discounting.

## Sources to cite

- Strong M, Oakley JE, Brennan A. Estimating multiparameter partial expected value of perfect
  information from a probabilistic sensitivity analysis sample: a nonparametric regression
  approach. Medical Decision Making 2014;34(3):311-326.
- Claxton K. The irrelevance of inference: a decision-making approach to the stochastic evaluation
  of health care technologies. Journal of Health Economics 1999;18(3):341-364.
- Briggs A, Claxton K, Sculpher M. Decision Modelling for Health Economic Evaluation. Oxford
  University Press; 2006.

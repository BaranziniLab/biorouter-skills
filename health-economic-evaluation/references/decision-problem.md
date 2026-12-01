# The decision problem and the reference case

Start here. An evaluation answers one decision, for one decision maker, at one time. Write it down
in a short paragraph that a reader can check the model against.

## The paragraph to write first

- **Decision and decision maker.** What is being chosen (adopt, fund, switch, screen), and who
  chooses (a payer, a hospital, a national body, a clinician group).
- **Population.** Who is in the model: the starting age and sex mix, disease stage, and the
  subgroups that may differ. Say whether the model is of a typical person or a cohort with a known
  distribution.
- **Interventions and comparators.** Every realistic option, including current practice and doing
  nothing where that is an option. A comparator nobody uses makes any new option look good.
- **Outcome.** QALYs for a cost-utility analysis, the usual choice for reimbursement. Natural units
  (life years gained, events avoided) for a cost-effectiveness analysis when quality of life does
  not differ or a QALY is not credible.
- **Perspective.** Whose costs and outcomes count (below).
- **Time horizon.** Long enough that no difference in cost or outcome falls outside it (below).
- **Setting and location.** Where care is delivered, since prices, practice and thresholds depend on it.

## Perspective

- **Health system or payer.** Counts costs the payer bears and health outcomes. Often the base
  case for a reimbursement decision.
- **Societal.** Adds productivity, informal care, patient time and transport, and costs in other
  sectors. It answers a broader question and needs its own sources.
- The Second Panel on Cost-Effectiveness in Health and Medicine recommended reporting a health care
  sector reference case and a societal reference case side by side. Many national agencies name a
  single reference case, so check the guideline of the body the analysis is for.
- Apply the perspective to costs and outcomes consistently. Do not count a productivity gain under
  a payer perspective, and do not drop family caregiving costs under a societal one.

## Time horizon

- Use a horizon long enough that no difference between options lies beyond it. For a chronic
  disease or a treatment with lasting effects that usually means a lifetime.
- A short horizon is acceptable for an acute condition with no lasting consequence.
- Anything past the data (a trial that ran two years, a model that runs thirty) is extrapolation.
  Name the method (for example a parametric survival curve), test several, and show how the
  result changes. Do not carry a trial effect forward forever without saying so. Consider
  waning, a plateau or a stop at treatment end as scenarios.

## Discounting

- Discount costs and outcomes that occur in the future to present value, at the rate the guideline
  of the intended audience sets. Rates differ by jurisdiction and have changed over time, so read
  the current guideline rather than relying on a remembered number. A common reference value is
  3 percent a year for both, and some agencies use 3.5 percent.
- Show results at other rates, including no discounting, as a scenario. Discounting changes
  results most when benefits come late, as in prevention.
- Discount each cycle by its time at the start of the cycle (or at its midpoint, said clearly).

## Other reference-case choices to state

- **Currency, price year and conversion.** One currency, one price year, one method for converting
  and inflating. Mixing price years is a common error.
- **Threshold.** The willingness-to-pay per QALY the audience uses, or a range if none is official.
  Present the result across a range rather than at one value.
- **Equity and distribution.** Say whether the result differs across groups and whether any
  distributional weighting is used. CHEERS 2022 asks for it (items 18 and 19).
- **Who was consulted.** Patients and others affected may shape the question, the outcomes and the
  interpretation. Record any engagement (CHEERS items 21 and 25).

## What an evaluation is not

- A description of cost or burden of illness with no comparator is not an economic evaluation.
- Cost-minimisation is valid only when equal outcomes have been shown, not assumed. A trial that
  failed to find a difference has not shown equivalence.
- A budget-impact analysis answers affordability. It is not a cost-effectiveness analysis and
  should not be reported as one. See `other-designs.md`.

## Sources to cite

- Husereau D, et al. Consolidated Health Economic Evaluation Reporting Standards 2022 (CHEERS 2022)
  statement. Value in Health 2022;25(1):3-9.
- Sanders GD, et al. Recommendations for conduct, methodological practices, and reporting of
  cost-effectiveness analyses: Second Panel on Cost-Effectiveness in Health and Medicine. JAMA
  2016;316(10):1093-1103.
- Drummond MF, Sculpher MJ, Claxton K, Stoddart GL, Torrance GW. Methods for the Economic
  Evaluation of Health Care Programmes, 4th edition. Oxford University Press; 2015.
- Briggs A, Claxton K, Sculpher M. Decision Modelling for Health Economic Evaluation. Oxford
  University Press; 2006.

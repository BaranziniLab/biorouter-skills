# Model integrity checks

> **What this is.** Checks for a workbook that is a model, with identities that must hold, meant for the whole-workbook scope.
> **Status:** Current.
> **Audience:** whoever runs the spreadsheet-audit skill.

Adapted from the audit-xls skill of Anthropic's financial-services repository (Apache-2.0). Its finance model types are kept as one example family; the research workbooks this skill meets most are listed after it.

## Method

1. Name the kind of model first, and say so to the person.
2. Find the identities that must hold in every period or row. If one fails, quantify the gap per period and trace where it first breaks. Nothing downstream means anything until it is fixed.
3. Check how inputs are separated from calculations, whether the units are stated and constant, and whether the tabs flow in a sensible order.
4. Report the iteration setting and where a loop is. Do not flip the switch or recalculate to test it.
5. Suggest edge-case probes (zero, negative or missing inputs) for the person to run on a copy. Run one only when they agree and a trusted recalculation route exists.

## Identities by model kind

| Model | Must hold |
|---|---|
| Balance-sheet style | assets equal liabilities plus equity every period; a retained-earnings roll-forward closes; cash on the cash-flow statement equals cash on the balance sheet; the three cash-flow sections sum to the change in cash; depreciation and capital spending match their schedules |
| Income statement | revenue ties to its detail; tax equals the base times the rate, with a stated allowance for deferrals; the share count ties to its dilution schedule |
| Discounted cash flow | the discount is applied to the right period; terminal value is discounted; free cash flow excludes interest |
| Leveraged or merger model | debt paydown matches the sweep; payment-in-kind interest accrues to principal; share counts are pre- or post-deal on purpose; fees appear in sources and uses |
| Dose or exposure calculation | units agree end to end; a body-weight or surface-area scale is applied once; a loading dose is not repeated as a maintenance dose |
| Power or sample size | alpha, power and effect size are inputs, not typed into formulas; the allowance for dropout is applied once; one- and two-sided choices match the plan |
| Rates from counts | numerator and denominator come from the same population and period; person-time is not mixed with counts; the totals equal the sum of the strata |
| Participant flow | the row counts at each step add up to the step before; excluded plus kept equals the start |

## Reasonableness

Flag, do not decide: growth above a stated bound without explanation, a term that dominates the total (more than about three quarters of a valuation), a ramp that grows out of range in the late periods, and a result that breaks at zero or negative input. Bounds come from the person or from assumptions written in the workbook. Never look them up on the web with the workbook's content.

## When there is a macro project

Report that one exists, its size and its hash. Say that calculations it drives cannot be audited from formulas alone. Do not extract, read or run it.

## Related documentation

- `formula-checks.md`
- `report-and-independence.md`

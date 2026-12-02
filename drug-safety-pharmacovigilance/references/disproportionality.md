# Disproportionality screening

> **What this is.** How to build the 2x2 table from a spontaneous report database, what PRR, ROR, the information component and EBGM compute, and how little a result means.
> **Status:** Current.
> **Audience:** an agent using the drug-safety-pharmacovigilance skill.

A disproportionality statistic asks whether a reaction makes up a larger share of the reports that name a drug than of the reports that do not. It compares reporting, not people. It cannot say how many people take the drug, how often the reaction happens, or whether the drug caused it.

## The table

|  | reaction | other reactions |
|---|---|---|
| **the drug** | a | b |
| **all other drugs** | c | d |

With four counts a tool can return, on the same day and with the same filters:

- `a`: reports naming the drug and the reaction
- `X`: all reports naming the drug
- `Y`: all reports naming the reaction
- `N`: all reports in the database for the same window

then `b = X - a`, `c = Y - a` and `d = N - X - Y + a`. The script's `totals` command does this and refuses a negative `d`, which means the counts came from different dates or filters.

Rules for a table you can defend:

- **Declare the definitions before counting:** the drug (all names it appears under), the reaction (one preferred term, or a declared list), the date window, the filters (serious only, suspect role only) and the comparison group. The comparison group here is every other report; a named comparator drug or class is a different and often better question (see `faers-caveats-and-design.md`).
- **Apply the same filters to all four counts.** A table with `a` from serious reports and `N` from all reports is wrong.
- **Count reports, not reactions, in every cell.**
- If the tools cannot return one of the four counts, do not estimate it. Say which count is missing and stop.

## Measures

- **PRR** (proportional reporting ratio) `= [a / (a + b)] / [c / (c + d)]`. The script also gives an interval on the log scale and the Pearson chi-square, with and without Yates's correction; say which one a threshold was applied to.
- **ROR** (reporting odds ratio) `= (a d) / (b c)`, with `SE(ln ROR) = sqrt(1/a + 1/b + 1/c + 1/d)` and the interval `exp(ln ROR +/- z SE)`, z being 1.96 for 95%.
- **IC** (information component, from the Bayesian confidence propagation neural network) `= log2[(a + 0.5) / (E + 0.5)]` with `E = X Y / N`. The script's interval is the closed-form approximation in Noren and colleagues (2006), the IC minus (lower bound) or plus (upper bound) `3.3 (a + 0.5)^(-1/2) + 2 (a + 0.5)^(-3/2)`. It is an approximation to the full Bayesian posterior; say so.
- **EBGM** (empirical Bayes geometric mean, from the multi-item gamma Poisson shrinker) shrinks the ratio `a / E` toward 1 using a prior fitted to every drug and reaction pair in the database. With a two-component gamma prior `(alpha1, beta1, alpha2, beta2, P)`, the posterior is a mixture of two gamma distributions with weights from the two negative binomial likelihoods, `EBGM = exp(E[ln lambda])`, and EB05 and EB95 are the 5th and 95th percentiles of the mixture. The script computes this from a prior you supply. Fitting the prior needs the whole table of pairs, which the tools do not return, so report EBGM only when the five prior values come from a published or locally fitted prior for the same database and period. Otherwise say EBGM was not computed and why.

## Conventions, not proof

| Rule | Where it comes from | What it is |
|---|---|---|
| PRR at least 2, chi-square at least 4 and at least 3 reports | Evans, Waller and Davis (2001) | a screening rule for a signal to look at |
| Lower bound of the ROR interval above 1 (often with at least 3 reports) | van Puijenbroek and colleagues (2002) | a screening rule |
| Lower bound of the IC interval above 0 | Bate and colleagues (1998); Noren and colleagues (2006) | a screening rule |
| EB05 above 2 | Szarfman, Machado and O'Neill (2002), using DuMouchel's method (1999) | a screening rule |

Write them as conventions. They were chosen to balance missed signals against false alarms in particular databases, they are not tests with a known error rate on your question, and a table that meets one can still be pure artefact. Do not rank drugs by one statistic and do not present a rank as a risk ranking.

## Worked fixture

Invented counts: `a = 20, b = 80, c = 200, d = 9700` (database 10,000; drug 100; reaction 220).

| Quantity | By hand |
|---|---|
| PRR | `(20/100) / (200/9900) = 0.2 x 49.5 = 9.9` |
| ROR | `(20 x 9700) / (80 x 200) = 194000 / 16000 = 12.125` |
| SE of ln ROR | `sqrt(0.05 + 0.0125 + 0.005 + 0.000103) = 0.2600` |
| ROR 95% interval | `exp(2.4953 -/+ 1.96 x 0.2600) = 7.28 to 20.18` |
| Expected reports with the drug and the reaction if unrelated | `100 x 220 / 10000 = 2.2` |
| IC | `log2(20.5 / 2.7) = 2.925` |
| Pearson chi-square | `10000 x (194000 - 16000)^2 / (100 x 9900 x 220 x 9780) = 148.7` |

The script and `tests/test_disproportionality.py` reproduce these. The table is invented and means nothing about any drug.

## What a result is allowed to say

Reached rung and wording:

1. **A reporting signal for review.** "In reports submitted to FAERS between D1 and D2, the reaction was reported about N times as often (ROR, 95% interval) with this drug as with all other drugs, which meets the screening convention. This is a hypothesis for review."
2. **Comparator-qualified.** The same against a named comparator, declared before the result.
3. **Prioritised for follow-up.** A shortlist ranked by a rule written down in advance, with the reasons it is worth reading cases or checking another data source.

It never says: the drug causes the reaction, the reaction happens in N% of people, one drug is riskier than another, or a person should do anything.

## References

- Evans SJW, Waller PC, Davis S. Use of proportional reporting ratios (PRRs) for signal generation from spontaneous adverse drug reaction reports. Pharmacoepidemiology and Drug Safety 2001;10:483-486.
- van Puijenbroek EP, Bate A, Leufkens HGM, Lindquist M, Orre R, Egberts ACG. A comparison of measures of disproportionality for signal detection in spontaneous reporting systems for adverse drug reactions. Pharmacoepidemiology and Drug Safety 2002;11:3-10.
- Bate A, Lindquist M, Edwards IR, Olsson S, Orre R, Lansner A, De Freitas RM. A Bayesian neural network method for adverse drug reaction signal generation. European Journal of Clinical Pharmacology 1998;54:315-321.
- Noren GN, Bate A, Orre R, Edwards IR. Extending the methods used to screen the WHO drug safety database towards analysis of complex associations and improved accuracy for rare events. Statistics in Medicine 2006;25:3740-3757.
- DuMouchel W. Bayesian data mining in large frequency tables, with an application to the FDA spontaneous reporting system. The American Statistician 1999;53:177-190.
- Szarfman A, Machado SG, O'Neill RT. Use of screening algorithms and computer systems to efficiently signal higher-than-expected combinations of drugs and events in the US FDA's spontaneous reports database. Drug Safety 2002;25:381-392.

## Related documentation

- `faers-caveats-and-design.md`, `openfda-access.md`

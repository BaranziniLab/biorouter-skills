# Meta-research tests on a body of studies

> Original wording. The idea of reporting every analysis and its multiplicity comes from
> brycewang-stanford's p-hacking-skills (MIT; ideas only, credited in `LICENSE-UPSTREAM`). The
> methods named are published: Simonsohn, Nelson and Simmons on p-curve (2014); Gerber and
> Malhotra on the caliper test (2008); Egger and others on small-study effects (see
> `references/meta-analysis-r.md`).

These tests describe a literature. They do not accuse an author, and they never decide that one
paper is wrong.

## What they can say

- A surplus of p-values just under .05 compared with just over it, across many studies, suggests
  selective reporting or flexible analysis somewhere in that set.
- Among significant results, a p-curve with more p-values near .01 than near .05 is what real
  effects tend to produce; a curve piled up near .05 is what selective reporting tends to produce.
- A funnel plot and Egger's test point to small-study effects, one of whose causes is publication
  bias. Others are real heterogeneity and chance.

## What they cannot say

- Whether any single result is true or false.
- Whether a person did anything wrong.
- Anything useful from fewer than about 20 p-values (caliper and p-curve) or fewer than about ten
  studies (funnel).

## Procedure

1. Define the set of studies before you look, and say which results you took (one per study, by a
   rule fixed in advance, for example the primary outcome).
2. Take exact reported p-values. Do not use "p < .05". Recompute where a test statistic and its
   degrees of freedom are given.
3. Run `python3 scripts/meta_research_screen.py pvalues.csv`. Read both screens and the sample size.
4. Report all analyses you ran, including those that showed nothing.
5. Treat a flag as a reason to ask for the protocol, the registered outcomes and the full list of
   analyses. Compare reported with registered outcomes before concluding anything.
6. Report the limits: the screens assume independent p-values and a mix of true and null effects;
   neither is guaranteed in a real corpus.

## Multiplicity inside one study

When an analysis could have gone many ways, keep a ledger of every specification tried, not only
the best. Report how many were tried and the share that were significant. In your own work, fix
the specification in the protocol and record each departure.

## Corpus skew advisory

A review's results come from the studies that were published and found. Say what the corpus skews
toward: English language, positive results, large research groups, one country, one era. Name each
skew you can see and say which direction it pushes the pooled estimate. If you cannot say, say
that.

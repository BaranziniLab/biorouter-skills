# Design choices

Each choice below removes a known source of bias at the design stage. A design fix is cheaper and
more convincing than a model fix, and no estimator rescues a weak index date or an invalid comparator.

## New users and a washout

Start follow-up at the beginning of a treatment course, not in the middle of one (Ray, 2003). People
who have taken a drug for a long time are the ones who tolerated it and did not have an early event,
so a prevalent-user comparison mixes the drug's effect with who stays on it. Require a washout window
with no use of either strategy before time zero. The washout length is a design choice: write it,
and write what the source lets you see (care outside the system, cash-paid prescriptions and samples
are usually invisible).

If only prevalent users are available, say so, say which bias that invites, and word the result as
an association among people who stayed on treatment.

## An active comparator

Compare two treatments used for the same indication at the same point in care (Lund, Richardson and
Sturmer, 2015). An untreated comparator is usually a different kind of person: healthier, less
likely to have the indication, or not yet seen by a clinician. An active comparator brings the
comparison groups closer in indication and disease severity and gives both arms a natural start. When
no active comparator exists, argue the non-user comparator in writing and expect confounding by
indication and immortal time to need extra work.

## One time zero

Eligibility, treatment assignment and the start of follow-up fall at the same moment for each person.
Three errors follow when they do not:

- Follow-up starts at diagnosis but treatment starts months later: the time before treatment cannot
  contain the outcome in the treated arm, which is immortal time (Suissa, 2008).
- Eligibility is decided using information from after time zero, such as "had two refills": this
  selects on the future.
- Treated people are aligned at the treatment start but the comparison group is aligned at some other
  date, so the arms start follow-up at different points in the course of illness.

Covariates used for confounding control are measured in a look-back window at or before time zero,
never after.

## Grace periods

Real treatment is not started on the day of the decision. A grace period allows a stated number of
days between time zero and the start of a strategy and still counts the person as following it. Write
the number of days and why it was chosen. A grace period of zero means the strategy must start at time
zero. A long grace period lets people be classed by what they did later, which builds in immortal time
unless the design handles it. The standard handling is cloning, below.

## Clone, censor, weight

For strategies that unfold over time, or when a grace period would otherwise assign people to arms by
what they do after time zero, make a copy of each eligible person in every strategy at time zero, so
that each person is compatible with all strategies at the start. Censor a copy when the person's
observed care departs from that strategy, and use inverse probability of censoring weights, built
from baseline and time-varying covariates, to remove the selection that artificial censoring creates
(Hernan, 2018; Maringe and colleagues, 2020). Variances need a method that respects the copies, such
as a bootstrap over people. The cloned design needs time-varying data on treatment and covariates;
if the source lacks them, say that this design cannot be built.

## Intention-to-treat and per-protocol analogues

In a trial, the intention-to-treat effect is the effect of assignment. Observational data have no
assignment, so the closest analogue is the effect of starting a strategy, ignoring later changes. Call
it an observational analogue, not the trial's intention-to-treat effect, because it is still
confounded and the start itself is only approximately defined. The per-protocol analogue is the effect
of following the strategy throughout. It needs adjustment for the time-varying confounders that
predict who stops following it (Hernan and Robins, 2017), which is why it asks for more data and more
assumptions. State which contrast the study targets, and report the other when the data allow. Do not
call the per-protocol analogue a safer or truer estimate: it is a different question with heavier
assumptions.

## Follow-up end and competing events

State what ends follow-up for each person: the outcome, death, leaving the data source, the end of
the strategy window, or the administrative end of the data. Death and other events that prevent the
outcome are competing events: say whether the question is about the outcome with or without them, and
choose an analysis that matches (cause-specific hazards, or cumulative incidence that accounts for
the competing event). Loss of people to a source that no longer sees them is censoring that may be
informative: see `biases.md`.

## Outcome windows

Write the risk window and any induction or latency period. An event in the first days after
starting a drug may be the disease that led to the prescription, so a short lag before outcomes count
is often a design choice to defend, not an afterthought.

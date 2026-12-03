# The target trial protocol table

Write this table before any data are opened. It is the randomised trial you would run if you could,
and it is the standard the emulation is held to (Hernan and Robins, 2016). Writing it first also
prevents the self-inflicted errors that come from letting the data decide who is in the study and
when follow-up starts (Hernan, Sauer, Hernandez-Diaz, Platt and Shrier, 2016).

## The eight rows

| Row | Target trial specifies | Emulation asks |
|---|---|---|
| Eligibility | Who could be enrolled, using only information available at enrolment | Which codes, labs and look-back windows define the same people, and is every criterion known at time zero? |
| Treatment strategies | The strategies compared, with timing, dose rules and what counts as switching | How are starts, stops and switches read from orders, dispensing or claims? Is the strategy an initiation or a sustained one? |
| Treatment assignment | Randomisation at enrolment | Assignment is not random. Name the confounders that stand in for it and when they are measured |
| Time zero | The moment of enrolment, assignment and the start of follow-up, all together | One moment per person that the three share (see `design-choices.md`) |
| Follow-up | From time zero to the earliest of the outcome, death, loss, the end of the strategy window or the administrative end | Which data end the record, and which events are competing |
| Outcome | The event, how it is ascertained, and the window | Which code or lab defines it, how well the source captures it, and whether capture differs between arms |
| Causal contrast | Intention-to-treat effect, per-protocol effect, or both | The observational analogue of each (see `design-choices.md`) |
| Analysis plan | The analysis that matches the contrast, written before outcomes are seen | The estimator, the adjustment set and the diagnostics (see `estimation.md`) |

## Rating the fit of each row

For every row write how the data emulate it and rate it:

- **exact**: the data do what the target trial specifies.
- **approximate**: the data come close, and the difference is listed in plain words. Typical
  differences: a grace period instead of a single moment; treatment known only from dispensing, not
  from taking; outcome read from billing codes; severity measured by a proxy.
- **not emulable**: the data cannot do it. Examples: no recorded treatment start, no baseline
  window before time zero, an outcome the source does not capture, a strategy that depends on
  something never recorded. Stop, and change the question, the data or the contrast. Do not move on
  with a note.

Assignment is always approximate at best, because it is not randomised. Say so in the table and
name what replaces it.

## Fit of the whole design

Say one of three things, and give the reason:

- **Target trial emulation recommended**: the question is about treatment strategies and every row
  can be written and emulated at least approximately.
- **Partly approximable**: some rows cannot be emulated (for example no reliable time zero for one
  arm). Name them, and say what the study can still support, usually an association.
- **Not appropriate**: no treatment strategy to compare, a purely descriptive question, a
  diagnostic accuracy question, or a question that needs randomisation to be interpretable.

Not every observational question is a target trial. A study of how a disease progresses, how often a
drug is used or how well a test performs is not one, and forcing the frame onto it adds noise.

## Question type and estimand in plain words

Before the table, classify the question as descriptive, utilisation, prognostic, associational or
causal-leaning, and write the estimand in one sentence a clinician could read: who, which strategies,
over what follow-up, measured how. Separate the estimand the question wants from the one the
available data can support. If they differ, say so now.

# Stage 1: the gap

Before building a benchmark, show that the one you want does not already exist, and say what
the existing ones cannot see. A claim of "the first benchmark of X" is not allowed without the
search record below.

## The search record

Search at least three places and write down, for each: where, the exact query, the date, and how
many hits you read. A claim is only as wide as the record.

- Preprint servers and PubMed, with the task, the population and the word benchmark, evaluation
  or test set.
- Code and dataset hosts (a model hub's dataset pages, GitHub topics, Zenodo) with the same terms.
- Leaderboards and the reporting guidelines' own example lists, and the benchmark papers cited by
  the three closest hits (one step of citation chasing in both directions).

Put the result in a comparison table, one row per existing benchmark:

| Benchmark | Task and unit | Items and source | Labels (who, how many raters) | Scoring | Licence and access | Blind spot for your question |

Fill the last column from the paper or the data, never from the title. A benchmark you could not
open is a row marked "not read", not a row with guessed content.

## Blind spots that recur in biomedical evaluations

Look for these in each row; most are visible in the scoring column.

- **Abstention is ignored.** Multiple-choice or forced-answer scoring gives a model no way to say
  "the record does not say", so a guesser outscores a careful model. Look for a no-answer option
  and a scoring rule that rewards it when it is right.
- **One reference label where experts disagree.** A single gold label hides a disputed item. Look
  for the agreement statistic and what happened to disagreements.
- **Aggregate accuracy hides rare, high-harm failures.** A model can be right 95 percent of the
  time and wrong in the cases that hurt a patient. Look for a severity weighting or a per-harm
  breakdown.
- **Contamination.** Items written before a model's training cutoff, or published openly for years,
  may be in its training data. Look for items written after the cutoffs of the models tested, or a
  private held-out part.
- **Text only, in a tool-using world.** A question set cannot show whether an agent can run an
  analysis, use a database or refuse an unsafe step. Look for tool, environment and refusal cases.
- **Synthetic notes standing in for real ones.** Check whether the notes carry the abbreviations,
  copy-forward text and gaps of a real chart.
- **A judge that was never checked.** An automatic judge with no agreement figure against humans
  and no negative controls measures the judge.
- **Scope drift.** A benchmark named for a field that covers a sliver of it.

## What to conclude

State the gap as one sentence with its evidence: "none of the N benchmarks read scores abstention
or reports expert disagreement for X", followed by the table. If an existing benchmark covers most
of your need, say so and extend it rather than build a rival; if you build on one, record its
licence and whether you may redistribute it (see `construction.md`). A gap that rests on one
blind spot is a small paper; say that too.

Do not use a model under test to search for benchmarks or to write the table: the summary of what
exists shapes what you build, so a person reads the cells that matter.

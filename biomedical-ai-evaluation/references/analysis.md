# Stage 5: runs and analysis

## 5.1 Record everything that defines a run

For every run record, in the manifest and in the report:

- the **exact model snapshot id** the response says served the request (not an alias) and the date
  of the run, plus the provider and region or deployment name;
- the **full prompt** (system prompt, tool definitions, any retrieval settings) and its hash;
- **decoding settings:** temperature, top-p, maximum output tokens, reasoning effort or thinking
  budget, stop sequences, the seed if the provider honours one;
- the **harness version** (the hash of the runner and the adapter) and the case set hash;
- the **judge** models and prompts, with the same detail.

Assert on every call that the model that served the request is the one you asked for. A provider
fallback or capacity reroute produces scores for a different model, and nothing else will tell you.
`eval_runner.py` records the manifest and fails an attempt whose served model does not match.

## 5.2 Repeats

One run is a point estimate with no error bar. Run each case more than once (two to five times is
usual) at the decoding settings you will report, and keep the repeats separate in the data. Do not
average away the disagreement between repeats: report it. A case that passes once in three is not
the same as a case that always passes.

## 5.3 Intervals, with n in every cell

- For a pass rate use a Wilson or Clopper-Pearson interval (`eval_stats.py interval k n`). Clopper-Pearson is exact and wider; use it for small n or rates near 0 or 1.
- Print the n beside every rate, for every cell of every table. A rate with no n is not reported.
- Repeats of one case are not independent cases. Intervals should treat the case as the unit
  (cluster by case) or say that they do not.

## 5.4 Comparing two systems on the same items

- Use a paired test on the shared items: exact McNemar for pass or fail (`eval_stats.py mcnemar b c`,
  where b and c are the cases only A or only B passed), or a paired bootstrap on the difference of
  per-case means (`eval_stats.py paired a.json b.json`).
- Compare only items scored in both. Say how many were dropped from each side and why.
- Report the difference and its interval, not only a p value or a rank.
- Do not rank on tiny cells. A cell with fewer than about ten items supports a description, not a
  ranking; `eval_report.py` marks such cells.
- **Multiplicity.** If you compare many models, many subgroups or many metrics, decide the family
  in advance, and adjust (`eval_stats.py` has Holm's step-down) or say that the comparisons are
  exploratory. A subgroup that wins after fifty looks is a lead, not a result.
- Do not select the winner on the test part and report it on the same part.

## 5.5 Noise floor before you spend

Before the first full pass work out whether the evaluation can see the change you care about.

- Noise floor, single pass rate: the 95 percent half-width from case sampling is
  `1.96 * sqrt(p(1-p) / n)`, about `0.98 / sqrt(n)` at p = 0.5. It depends on the number of cases n.
  Repeats of the same case are not new cases, so they do not shrink it: 25 cases give about 20
  points however many repeats you run, and 100 give about 10 (`eval_stats.py floor n R`).
- Noise floor, difference between two systems on the same cases: `1.96 * sqrt(d / n)`, where d is
  the share of cases on which the two disagree (30 percent is a common planning figure, so 25
  cases give about 21 points and 100 give about 11). Take d from a pilot when you have one. This
  is the figure to compare with the improvement you hope to see.
- Repeats only average out within-case decoding noise (the same case passing on one run and
  failing on the next). They help when that noise is large, which a pilot shows, and not otherwise.
- Put the floor beside the headroom (the ceiling minus the baseline) and the smallest improvement
  anyone would act on. If it is larger than either, say so with the numbers and choose among: more
  cases (the only fix for the case-sampling part), a continuous or pairwise metric in place of a
  binary one, or a larger effect worth testing.
- A cut in training and test parts is drawn at random, stratified by the main tag, never by baseline
  score. Selecting the worst cases for development buys regression to the mean: they improve on a
  re-run by chance alone.

## 5.6 Infrastructure failures are not model failures

Timeouts, rate limits after retries, parse failures in the harness and wrong-model responses go to
the errors file with a class, never to the scores as zeros. A truncated answer is counted and shown
but not averaged in as wrong. No answer is not a negative answer: an empty output must not score as
"the model correctly found nothing". `eval_report.py` shows attempts run against rows scored so a
reader sees how much was lost.

## 5.7 Human baseline parity

If you say a model matches or beats people, give people the same inputs, the same time limit, the
same tools and the same scoring, and report how many people, their training and their agreement
with each other. A human number from a different task, a different sample or a hurried annotator is
not a baseline. Say so when you have none.

## 5.8 Choosing a model on cost (optional)

When the question is "which model, prompt or setting gives the quality I need at the lowest cost",
treat it as a search with a registered stopping rule, and apply the discipline above:

- fix the quality bar and the smallest acceptable loss before the first run, on a held-out part the
  search never sees;
- measure the noise floor first, and believe a gain only when it clears it;
- change one thing per round, and keep the baseline's outputs frozen if you compare pairwise;
- measure cost from the recorded token counts and the price of the model that actually served each
  call, including cached and uncached input; report dollars per scored case as an absolute number
  before any percentage;
- confirm the finalist on the full set once, and stop at the registered rule, not when the numbers
  look good;
- a cheaper setting that passes the average and fails a high-harm class is not cheaper.
Provider prices and model names change often; take them from the provider's current page at the
time and record the date.

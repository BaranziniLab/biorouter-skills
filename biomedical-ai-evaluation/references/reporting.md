# Stage 6: reporting and release

Report what was measured, how, and what it does not show. This page lists the reporting guidelines
that apply to biomedical studies of language models and agents, and the contents of the report.

## 6.1 Which guideline

Verify the current version of each before you cite it; reporting guidelines are revised.

- **TRIPOD-LLM** (Gallifant and colleagues, 2025): studies that develop, tune or evaluate large
  language models for health tasks. The default for a model evaluation.
- **TRIPOD+AI** (Collins and colleagues, 2024): prediction models, including clinical ones built
  with machine learning.
- **CONSORT-AI** and **SPIRIT-AI** (Liu et al. and Cruz Rivera et al., 2020): trials, and trial
  protocols, of an intervention that includes an AI system.
- **DECIDE-AI** (Vasey and colleagues, 2022): early live clinical evaluation of an AI decision
  support system.
- **CHART** (the Chatbot Assessment Reporting Tool statement, 2025): studies of chatbot health
  advice. Check the journal and the current version.
- **STARD** for diagnostic accuracy and **STROBE** for observational designs, where the study fits.

Complete the checklist items one by one with a page or section for each, and mark items that do not
apply with the reason.

## 6.2 Data card and metadata

Publish a data card with the benchmark: what the items are, who wrote and labelled them, the
guideline, the agreement statistics, the label provenance counts (gold, silver, derived), the
licence of every source, the date range of the items, the intended and the unsuitable uses, and the
known contamination risks. Add Croissant metadata (MLCommons) when a venue or a data host asks for
it. A datasheet-style card is enough otherwise.

## 6.3 What the report contains

1. The question and the decision it informs.
2. The gap, with the search record (`gap.md`).
3. The design: scope, dimensions, weights, contamination plan.
4. The data: sources, licences, labelling, agreement, label provenance.
5. The systems tested: exact snapshot ids, dates, prompts, decoding, tools, tier.
6. The graders: programmatic checks, judges, their calibration and negative controls, raw and
   adjudicated numbers.
7. The results: each dimension with n and intervals, per-class safety numbers, repeats, errors
   against rows scored, cost, paired comparisons, and the noise floor.
8. The claim ceiling (below).
9. Limitations.
10. What was released and under what terms.

## 6.4 Claim ceiling

State the strongest claim the evidence supports and no stronger. Rules of thumb:

- A benchmark score says how a model did on these items under these conditions. It does not say the
  model is safe, fit for clinical use or better than clinicians.
- "Better than" needs a paired comparison with an interval that excludes no difference, on a
  comparable footing.
- Performance on invented or de-identified text does not carry to live practice; say so.
- A pass on a known-answer trap shows the model avoided that trap, not every trap of its kind.
- Nothing here is a clinical validation, a regulatory submission or a safety certificate.

## 6.5 Limitations list

Write the limitations as a list the reader can check: the n of the smallest cell, the labels'
agreement, items from one site or one language, contamination you could not rule out, the models
you could not test, judges that were not calibrated for a subgroup, how long the result will stay
valid (model snapshots are retired), and what you did not measure (long-term outcomes, workflow
effects, equity across subgroups).

## 6.6 Release

- Release the items you may, the guideline, the scorer and the harness hash. Keep the private
  held-out part private and publish only a sealed hash.
- Release the results table and the raw per-case scores, not only the means.
- Fetch scripts for any dataset you may not redistribute, with its pinned version or hash.
- A note on what a reader may not do with the data.
- If the benchmark could help someone build or misuse a harmful capability, ask the biosecurity or
  safety lead before release (see `biosecurity-dual-use-screening`).

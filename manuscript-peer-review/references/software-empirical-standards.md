# Reporting checks for software and benchmark papers

Use this guide when the manuscript's main object is a piece of software, a method evaluated on a benchmark,
a tool, a pipeline or a study of how software is built and used. It sits beside `reporting_standards.md`,
which covers clinical, animal and other biomedical designs, and it follows the same rule: reporting
completeness is not merit. A missing item is a question for the authors and a place to look, never an
automatic score.

Made by the Baranzini Lab (Wanjun Gu, UCSF). The checks are written for Biorouter after reading the ACM
SIGSOFT Empirical Standards (Paul Ralph and colleagues, arXiv:2010.03525, https://github.com/acmsigsoft/EmpiricalStandards),
released under CC0-1.0 with no attribution required; the repository is credited here anyway. The wording
below is Biorouter's own. See PROVENANCE.md.

## How to use it

1. Name the design: an evaluation of a system against a benchmark, an experiment, a case study, a mining
   study of repositories, a survey of developers, a systematic review, a replication, or a tool or
   method paper. Many papers are two of these.
2. Run the general checks, then the checks for the design.
3. For a biomedical paper that also has software in it (a pipeline, a model, a classifier), run this
   guide for the software part and `reporting_standards.md` for the study design.
4. Record each gap with its location and one bounded request. Do not rank a paper by how many boxes are empty.

## General checks

- The paper states its purpose or question and why it matters.
- Its terms and abbreviations are defined where a non-specialist would meet them.
- The method is named and is appropriate for the question (appropriate, not necessarily optimal).
- Data collection is described well enough to repeat: what, where, when and how.
- The analysis is described, and the assumptions of any statistical test are listed and checked.
- Results answer the stated questions.
- The discussion states implications and discloses the main limitations.
- Conclusions link back to the question and rest on shown evidence or an explicit argument.
- Risks, harms and burdens of the work (to participants, maintainers, users, the public) are considered.
- Figures do not mislead.
- Wording does not mislead.

Desirable, not required: an epistemological stance, a fair placement of related work, a power or saturation
argument, an attempt to probe the limitations, a discussion of how realistic the setting is and how
sensitive the result is to it, usable recommendations, and a tidy presentation.

## Evaluation on a benchmark

- The benchmark is a public or standard one with a stated reason it fits the question, or the paper defines
  a new one: the quality measured (speed, accuracy, robustness, security), the metric, how the metric is
  measured, and the workload or task sample the system faces. A new benchmark also needs a design
  rationale and a note on what it reuses from existing ones.
- The experimental setup is described in enough detail for an independent group to rerun it, or points to
  supplementary material that does.
- Compared systems get a fair chance: comparable tuning effort, no limits that favour one side, the same
  data splits and the same time or compute budget, or a stated reason for any difference.
- Stability is examined: enough repetitions, enough duration, variance reported, and seeds or run order
  stated.
- Construct validity is discussed: does the benchmark measure what the paper says it measures, and could
  training data overlap with test data?
- Desirable: code, data and scripts supplied in usable form, an independent replication of the numbers,
  open benchmarks, and an honest account of runs that failed.

## Other designs, in brief

- **Experiment with people.** Recruitment and allocation, blinding where possible, a pre-specified
  analysis, effect sizes with uncertainty, and a plain account of dropouts.
- **Repository mining.** Why these repositories, how bots and forks were handled, how identity and time
  were resolved, and what the sample can and cannot stand for.
- **Survey or questionnaire.** Sampling frame, response rate, instrument validity, handling of
  non-response, and care that stated opinions are not reported as observed behaviour.
- **Case study.** Why this case, how evidence was triangulated, how the authors' position was handled.
- **Systematic review.** Use `systematic-review-prisma` for the full set of checks.
- **Replication.** What was held fixed, what changed, and whether the comparison with the original is
  stated before the results.

## Related files

- `reporting_standards.md`: biomedical reporting guidelines
- `statistical_reproducibility.md`: statistics and reproducibility checks

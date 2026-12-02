<!-- Adapted for Biorouter from phdemotions/research-methods (data-validate, commit 08aa5c418f3e), MIT, Copyright (c) 2026 Josh Gonzales / Opus Vita, and K-Dense-AI/k-dense-byok (server/src/agent/subagents.ts, data-validator, commit 6a55f5ce6f4b), MIT, Copyright (c) 2026 K-Dense. Changes: rewritten for biomedical study data; survey checks kept short; key, referential-integrity and attrition checks added; checks tied to the bundled scripts. See LICENSE-UPSTREAM. -->

# Validation checks

Read this before you validate a table, and when you write a rules file. Validation describes; it does not
decide. "47 participants (9.0%) failed the attention check" is validation. "Remove them" is a cleaning
decision for the person.

Report at the variable level: "3.2% of values are missing" tells the person nothing; "`crp` is missing in
47% of rows and every other lab column in under 5%" does.

## 1. Structure

- The file reads without error and in the expected encoding; delimiters are consistent.
- Header: no duplicate names, no blank names, no unnamed trailing columns. Every row has the header's
  number of fields (`table_profile.py` counts ragged rows).
- Dimensions match what the person expected. If they gave N, compare it (`expected_rows` in the rules).
- Types: numbers stored as numbers, dates parsed, identifiers kept as text.

## 2. Grain and keys

Decide the **grain** (one row per participant, per visit, per specimen, per measurement) before profiling
anything else; every count means something different at a different grain.

- The key columns are never missing and are unique at that grain (`key` in the rules).
- Exact duplicate rows are counted separately from repeated keys. The same key with different values is a
  conflict between two records: surface both, never pick one.
- Related files are checked for **referential integrity**: every value in a foreign key column has a
  partner in the table it points to (`references` in the rules).

## 3. Completeness

- Overall and per-variable missingness. Flag above 5% (note), 20% (warning) and 50% (critical).
- Per-row missingness: rows that are nearly empty are often incomplete submissions or failed assays.
- Missingness patterns: variables that are always missing together point to a skip pattern or an assay
  that did not run for a site or a batch.
- Missing-value codes are consistent. Anything non-standard goes in the sentinel map for the cleaning step.

## 4. Validity

- Ranges for every numeric column (ages, percentages 0 to 100, counts not negative, laboratory values within
  physiologic limits for the unit). A range check needs the unit; ask for it.
- Distribution: mean, SD, median, min, max, skewness. Skewness beyond 2 may need a transformation later;
  note it, do not transform here.
- Categorical columns: allowed values only, no case or whitespace variants of one level.
- Impossible combinations: a collection date after the result date, a result before the sample existed, a
  discharge before admission, an age that does not match the birth and visit dates.
- Dates: ordering rules declared as `date_order` pairs.

## 5. Cohort flow and attrition

When rows were already removed upstream, find out how many and why before treating the table as the
population. Compare the count with the source's count; a table that shrank between two stages needs an
explained step in the exclusion flow. Survivorship matters: ask who is not in this table.

## 6. Survey and instrument checks (when the data come from a questionnaire)

- Attention and manipulation checks: report failure counts and rates by condition; do not exclude here.
- Straight-lining: zero variance across a matrix of items.
- Completion time: report the distribution and flag implausibly fast or slow completions.
- Duplicates: repeated respondent identifiers or identical response vectors.

## 7. Provenance

Where the data came from, when, by which system, and under which data use agreement. If the raw format
was converted, the original is kept. Record this in the codebook's source column.

## Distinguish exhaustive from sampled

Say which checks ran over every row and which ran over a prefix or a sample. A bounded read of the first
N rows is not a validation of the file; `table_profile.py` marks a prefix read as incomplete.

## Writing a rules file

`scripts/validate_table.py --rules rules.json` takes `key`, `columns` (type, min, max, allowed, required,
missing_codes, width, digits), `date_order`, `references` and `expected_rows`. Write the rules from the
protocol and the instrument, not from the data you are about to check; rules fitted to the data pass by
construction.

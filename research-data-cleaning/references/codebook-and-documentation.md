<!-- Adapted for Biorouter from phdemotions/research-methods (data-validate codebook step, commit 08aa5c418f3e), MIT, Copyright (c) 2026 Josh Gonzales / Opus Vita, and zirui-song/claude-skills (data-doc.md, commit 63c5e72c81a2), MIT, Copyright (c) 2026 Zirui Song. Changes: rewritten for biomedical study data; codebook columns fixed by scripts/make_codebook.py; merge-key and sample-filter tables kept in shortened form. See LICENSE-UPSTREAM. -->

# Codebook and dataset documentation

Read this when you hand a cleaned dataset to another person, build a replication package, or write the data
section of a methods text.

A validation report says what is wrong. A codebook says what the data are. Both are needed: a dataset
without a codebook is usable by its author for a short time.

## Generate it from the cleaned data

`scripts/make_codebook.py cleaned.csv --variables variables.json --out-prefix codebook` writes a CSV and a
Markdown codebook. Types, observed ranges and missing counts are **measured** from the cleaned file. Labels,
units, allowed values, missing codes and provenance come from the variables file and are **checked** against
the data. The command lists, and exits non-zero on, any of: a variable in the data with no entry; an entry
with no variable; a declared type the data do not read as; a value outside its declared range or allowed
set; a declared missing code still present in the cleaned file; an identifier with leading zeros that is not
declared as text.

| Column | What it holds |
|---|---|
| variable | The column name in the cleaned file |
| label | A human description ("Age at enrolment") |
| type | Declared, else inferred: integer, float, text, date |
| units | One unit per variable |
| allowed_or_range | Declared allowed values or range, from the protocol or instrument |
| observed | Observed range for numbers and dates (categories are not copied from the data) |
| n_rows, n_missing, pct_missing | Measured |
| missing_codes_recorded | The sentinel codes this variable used before cleaning |
| source_or_derivation | The form item, instrument field or system, or the formula for a derived variable |
| notes | Reverse coding, transformations, known quirks |

Use construct names, not item numbers: `brand_authenticity` rather than `Q14_1`. Embedded metadata in SPSS
`.sav` and Stata `.dta` files (variable labels, value labels, missing-value codes) is a good first draft of
the variables file; read it, keep it, and do not lose it when converting to CSV.

## Dataset overview

Alongside the codebook, record: dataset name and path; the script that creates it; date created; the unit
of observation and the grain; N rows; time coverage; and the raw file hashes it was built from.

## Sources

| Source | Access | Raw file | Notes |
|---|---|---|---|
| EHR extract | Approved request, de-identified copy | `raw/ehr_2026-11-02.csv` | Collection time, not result time |
| LIMS export | Lab account | `raw/lims_assays.tsv` | Assay version in the `version` column |

## Sample filters

The exclusion flow from `cleaning_log.py flow` is the sample-filter table. Put it in the dataset overview
and in the methods text.

## Merge keys

| Table A | Table B | Key | Expected cardinality | Match rate | Notes |
|---|---|---|---|---|---|
| visits | participants | participant_id | many-to-one | 100% of visits | `join_check.py` result stored with the log |
| assays | specimens | specimen_id | many-to-one | 97% | 3% fall in a date-window gap |

## Variable construction

For a derived variable: the definition, the steps in order, the script and its lines, and the source
variables. A reader should be able to reconstruct it without asking.

## Before finalising

- Every source file is listed with how to access it.
- Variable definitions are unambiguous and carry units.
- Sample filters carry observation counts and a decision-log reference.
- Merge match rates and the join's cardinality are reported.
- Winsorising, trimming and missing-value treatment are documented.
- The creating script and the date are recorded, and the derived file's hash.
- A statement of what is still uncertain (an unresolved orphan class, an unverified clock alignment).

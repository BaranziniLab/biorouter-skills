---
name: expression-matrix-characteristics-to-covariates
description: Turns the free-text sample characteristics of a public expression series (GEO series-matrix files) into a clean covariate table with a trait, age and sex, without guessing. Covers surveying every characteristics row and its unique values, choosing the row that really holds each variable, writing the conversion as declarative rules (value map or number pattern) instead of code, treating unknown and unmatched values as missing and counting them, catching rows that mix two fields, constant variables that cannot be used, and keeping inferred values separate from stated ones. Ships a standard-library Python script that surveys a file and applies a rules file, writing only a new CSV. Use when a GEO or similar series must be joined to expression data and its phenotype fields are messy, before any differential expression, regression or meta-analysis.
license: Apache-2.0 AND MIT
tool_type: python
primary_tool: characteristics_to_covariates.py
user-invocable: false
metadata:
  version: "1.3.0"
  origin: "adapted"
  credit: "Adapted from GenoMAS by Haoyang Liu, Yijiang Li, Haohan Wang (MIT)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Characteristics to Covariates

**"Get me the trait, age and sex of each sample in this GEO series"** -> Survey the characteristics rows, choose one row per variable, write the conversion as rules, run it, and read the report of what could not be converted before anything is joined to expression data.

This component handles the phenotype side of a public series. The expression side is handled by probe-collapse, and the decision to use the series at all by feasibility-gates. Sample alignment with a count matrix you generated yourself is the metadata-joins component.

The step structure (load the file, look at every row and its values, decide per variable, convert, save) follows the preprocessing method published with GenoMAS (Liu, Li and Wang, arXiv 2507.21035); the wording, rules format and script here are written for Biorouter.

## Steps

1. **Survey.** Read the `!Sample_geo_accession` line and every `!Sample_characteristics_ch1` line. For each row list the key prefix (the text before the colon) and the unique values, capped so the output stays readable. Also read the series title, summary and overall design: a value like "responder" or "stage 3" often means something only the design text explains.
2. **Decide per variable.** For trait, age and sex pick the one row that holds it, or decide it is not available. A variable is not available when no row holds it, when every sample has the same value, or when the design text says everyone shares it. A variable that must be inferred from other fields is allowed only when the inference is a stated rule (for example "tissue: tumor" means tumour). Write the rule down; do not leave it to memory.
3. **Convert by rules, not code.** Binary variables take a value map (female 0, male 1 is the usual coding; say it in the output name or the report). Continuous variables take a number pattern. Strip the key prefix first. Anything the rules do not match becomes missing.
4. **Count what was left over.** Report per variable how many samples converted, how many are missing, and which distinct values were unmapped. A long list of unmapped values means the rules are incomplete, not that the data are bad.
5. **Write a new file** with one row per sample and the columns `sample`, `trait`, `age`, `sex`. Never overwrite an earlier covariate file.

## Traps

- **One row, two fields.** Some series put age in one sample's row and sex in another's, so a row has two key prefixes. The survey warns about this. Convert such a row only after splitting it by key, or treat the variable as not available.
- **Blank and placeholder cells.** Empty cells, `n/a`, `NA`, `unknown`, `not reported` and `--` all mean missing. They are not zero and they are not a category.
- **Inferred is weaker than stated.** An age decade, a stage-based guess or a tissue-based label is an inference. Keep a column or a note saying which variables were inferred, so a later reader can drop them in a sensitivity analysis.
- **Age units.** Check whether age is years, months or days, and whether a range like `60-69` is allowed. Convert a range to its midpoint only if you say so; otherwise leave it missing. The example script already leaves a range (`60-69`), a bound (`>89`) and a non-year unit (`6 months`) missing and lists them in its report; read that list before trusting the age column.
- **Binary coding hides a third group.** "adjacent normal" or "metastasis" mapped into 0 or 1 without a decision changes the question. Map only the groups the question names, and leave the rest missing so they drop out visibly.
- **Constant after conversion.** A covariate with a single value is useless in a model and breaks some designs. Drop it and say so.
- **Imputation is a separate, later decision.** Filling a missing age with the mean is a modelling choice with a cost. Do it only after the feasibility-gates component has said how much is missing, and record the fraction imputed.

## Running the script

```bash
python3 -I examples/characteristics_to_covariates.py survey series_matrix.txt
python3 -I examples/characteristics_to_covariates.py convert series_matrix.txt rules.json covariates.csv
python3 -I examples/characteristics_to_covariates.py --demo
```

It uses only the standard library, reads the series-matrix file as plain text, never runs anything it reads, and refuses to write over an existing file. `--demo` builds an invented series in a temporary folder and checks that unmapped and placeholder values stay missing.

## Related components

- probe-collapse turns the probe-level matrix of the same series into gene-level values.
- feasibility-gates decides whether the linked trait, covariates and expression are enough to analyze.
- metadata-joins aligns metadata with count matrices you quantified yourself and checks sample swaps.
- processed-matrix-limma and expression-meta-analysis (differential-expression) take the covariate table on to a test.

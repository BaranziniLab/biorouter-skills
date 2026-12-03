# Characteristics to Covariates: usage guide

## When to use

A public series (GEO and similar) is to be tested, and its phenotype is only free text in the series-matrix file. You need a trait, and ideally age and sex, per sample before a model can run.

## Example prompts

- "Pull out disease status, age and sex from this GEO series matrix and tell me what could not be converted."
- "Which characteristics row holds the treatment arm? List the unique values of each row."
- "Write the conversion rules for tumour versus normal and check for samples that match neither."

## What you need

- The series-matrix file (`GSEnnnn_series_matrix.txt`), already downloaded. This component never fetches anything.
- Python 3.9 or later. No packages.

## Typical session

1. Run `survey` and read the rows with the series design text beside them.
2. Write a small `rules.json` naming a row per variable and a value map or number pattern.
3. Run `convert`, read the report, extend the map if a named group was missed, and run again to a new output file.
4. Hand `covariates.csv` to feasibility-gates, then to a test.

## Rules file

```json
{
  "trait": {"row": 2, "type": "binary", "map": {"tumor": 1, "normal": 0}},
  "age":   {"row": 0, "type": "continuous"},
  "sex":   {"row": 1, "type": "binary", "map": {"female": 0, "male": 1}}
}
```

`row` is 0-based among the characteristics lines in file order. Values are lowercased and the key prefix is removed before the map or pattern applies. Omit `age` or `sex` when the series has none.

## Limits

The script reads one series matrix. It does not read the SOFT file, supplementary tables, or multi-channel series. Cells that pack several fields in one string (`"age: 61; sex: F"`) are not split; use a number pattern for the field you want, or treat the variable as unavailable.

# Input validation and stage contracts

Part of `research-code-hardening`. Code that is correct on the data it was written for can still produce a wrong table on the next file. Validation is the test that runs every time, on the data you actually have. This guide covers checks at the boundary of a program, and a written contract for what each stage of a pipeline hands to the next.

## Validate at the boundary, once, loudly

Every place where data enters (a file, a database query, a command-line argument, a configuration file) gets one validation step that either passes or stops the run with a message naming the column, the rule and the first few offending rows. After that step the rest of the code may assume the shape.

| Check | What it catches |
|---|---|
| Required columns present, no unexpected extras | a renamed or dropped column |
| Types and units | a count read as text, a fraction stored as a percentage |
| Ranges | probabilities outside [0, 1], negative counts, ages over 120 |
| Allowed values | a sex or tissue label spelled three ways |
| Uniqueness | duplicate sample or patient identifiers |
| Missingness | a column that is half empty, a key with missing values |
| Row count | an empty file, or one with a tenth of the expected rows |
| Cross-column rules | end before start, a total smaller than a part |
| Cross-file rules | every sample in the matrix is in the sample sheet, and the reverse |

Report all failures in one pass, not the first one only. A person fixing a file wants the whole list.

## Libraries

- **Python tables.** `pandera` declares a `DataFrameSchema` of columns, dtypes and checks; `schema.validate(df, lazy=True)` collects every failure before raising.
- **Python records and configuration.** `pydantic` models with `Field(ge=0, le=1)` style constraints, for a configuration file, a parameter set or a row-by-row API.
- **R tables.** `pointblank` builds an agent (`create_agent`, then steps such as `col_vals_between` and `col_vals_not_null`, then `interrogate`) and reports pass and fail counts per step; the `validate` package states rules in a `validator` and applies them with `confront`.
- **No library.** `scripts/contract_check.py` in this skill checks a CSV or TSV against a small JSON contract, using only the Python standard library. Use it for a quick gate, or as a model for a check in a language without a validation library.

A validation library is a convenience. The rules are the work: write them from the data dictionary and the protocol, not from the file you happen to have.

## A contract for each stage of a pipeline

A pipeline is a chain of stages (ingest, clean, model, summarise, report). Each stage writes files the next one reads. Most wrong results that reach a paper were produced by a stage that ran to the end and wrote something plausible. A contract turns "it ran" into "it produced what the next stage needs".

For each stage, write down and test:

1. **Outputs exist.** Every file the contract names is present, is not empty, and was written by this run (compare its modification time with the run's start, or write to a fresh directory).
2. **Shape.** Columns, their order if it matters, their types, and the row count or its allowed range.
3. **Keys.** The identifier column is unique, and the set of identifiers is the set the previous stage was given, less the rows it reported dropping.
4. **Names the next stage will look up.** For a results table, the row or column labels that a downstream step selects by name.
5. **Ranges and invariants** from `biomedical-invariants.md` that apply to these outputs.
6. **A ledger.** The stage reports how many rows came in, how many were dropped and why, and how many went out. The three numbers add up. A stage that cannot say how many rows it dropped has not been instrumented, so add the counts before trusting its output.

Write the contract as a test that runs after the stage and before the next one starts, and make a violation stop the run. The error names the stage, the rule and the file. A contract that only logs a warning is not a contract.

Two kinds of contract test earn their keep:

- **A format check against the real consumer.** If the output goes to a challenge platform, a database load, a journal portal or a downstream tool, run that consumer's own validator on it, or the closest thing it publishes, and treat its message as the verdict.
- **A name check.** If a later step selects a column or a row by name, assert the name exists and is unique, because a missing name in many languages becomes a missing value, not an error.

## Test the contract on bad inputs

A contract that has only ever seen good data has never been seen to fail. Feed each stage a file with one defect at a time (a dropped column, a duplicated identifier, a probability of 1.2, an empty file, a file in the wrong order) and confirm the contract stops the run with the right message. These are the same seen-to-fail runs the workflow in `SKILL.md` asks for, applied to the data.

## What to report

The rules written, where they live, the stages that now have a contract, the bad inputs each one was seen to reject, and any rule you could not write because the data dictionary does not say what the column should contain.

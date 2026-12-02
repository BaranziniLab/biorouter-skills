# Parquet and Excel profiles

Read this when the file to clean is Parquet or an Excel workbook. `scripts/profile_binary_table.py` gives a
bounded, read-only, aggregate profile of both under the same safe-input contract that
`exploratory-data-analysis` uses for CSV: this skill adds these two formats beside its own cleaning steps,
and `exploratory-data-analysis` remains the first look at CSV, TSV and JSON files.

## The contract

- A regular file inside `--root`; no URLs, `~`, `..`, symbolic links or extra hard links.
- A size cap (64 MiB by default, 512 MiB ceiling) and a row cap (500,000 by default, 5,000,000 ceiling).
  A prefix read is reported as incomplete; every figure is then a prefix figure.
- Aggregate output only: counts, types, numeric extremes. No cell values, no sheet content, no paths.
- Read-only and offline. Nothing is installed (the script says which package is missing), nothing is
  evaluated, no macro runs, no network call is made.
- The same tier check and de-identification rule as everything else: run it on a de-identified copy of any
  clinical table.

## Parquet

Needs `pyarrow`. The script reads the schema and row-group metadata, then profiles the first `--max-rows`
rows with the same per-column profile as the CSV tool. Nested, list, struct and binary columns are named by
type and not read. Parquet carries real types, so a numeric column that arrives as text, or an identifier
stored as an integer, is itself a finding.

## Excel

Needs `openpyxl`. Only `.xlsx` is read. Macro formats (`.xlsm`, `.xlsb`) and legacy `.xls` are refused,
and so is any `.xlsx` archive that holds a macro project, is encrypted, has more than 5,000 members, expands
past 256 MiB, or has a member that expands more than 200 times. Ask for a macro-free copy.

What the profile adds for workbooks:

- Every sheet, with its state. A hidden or very hidden sheet is reported: it is part of the file, and
  someone decides whether it belongs in the analysis.
- Formula cells are counted and never evaluated. Cached values are read, which is what the workbook last
  showed; a workbook saved by a script rather than by Excel may have none.
- Error cells (`#N/A`, `#DIV/0!`, `#REF!`, `#VALUE!` and the like) are counted per column and treated as
  missing in the profile, with a high-severity finding.
- A column that mixes dates with text, or numbers with text, is reported as mixed. Gene symbols that a
  spreadsheet turned into dates show up this way.
- The first non-empty row of a sheet is taken as the header. Merged cells, title rows above the header and
  several tables on one sheet are not understood; name the sheet and range, or export the table.
- Sentinels for a workbook are written `Sheet.column=code|code`.

## When to convert

A workbook is a poor system of record. After the profile, export each analysis table to CSV (UTF-8, one table
per file, identifiers as text) as a derived copy and clean that, keeping the workbook as the raw original.
Never save the derived data back into the workbook.

## Commands

```
python3 scripts/profile_binary_table.py data.parquet --root /approved/project
python3 scripts/profile_binary_table.py workbook.xlsx --root /approved/project --sentinels 'Labs.crp=-1|999'
```

For large Parquet files that need more than a bounded profile, see `scientific-data-engineering` for Polars,
Arrow and Dask.

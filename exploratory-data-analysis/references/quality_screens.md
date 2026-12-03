# Quality screens, control chart, base rates and file pointer

These tools add a second look to the profile: not what the columns hold, but whether the data look fit to analyse. Each prints counts, shares and bands. None prints a value read from the file. Counts of 1 to 10 are hidden, and one more cell beside each hidden one, so a hidden count cannot be worked out from a total.

Made by the Baranzini Lab (Wanjun Gu, UCSF). The list of screens follows the data-quality framework of the explore-data skill in anthropics/knowledge-work-plugins (Apache-2.0); the code is new. Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

## Which tool

| Question | Tool |
|---|---|
| Is this file too large or too untrusted to open? What does it look like? | `file_pointer.py` |
| Are the columns complete, consistent and plausible? | `quality_screens.py` |
| Does a measured column drift, jump or stay pinned in collection order? | `control_chart.py` |
| What does a positive result mean at the prevalence that applies? | `base_rate_check.py` |
| The data sit in a read-only clinical database | `references/database_route.md` |

## `file_pointer.py`: reference a file, do not load it

A pointer holds the file size, the registered format and a description taken from the first 256 KiB of a text file or from the metadata of a binary one. It has no input size cap, because it never reads more than that; every other rule of the local I/O contract holds. The row count of a large table is an estimate from the mean row length of the head, and the pointer says so.

```bash
python scripts/file_pointer.py big.csv --root /approved/project
```

HDF5 family files (`.h5`, `.hdf5`, `.h5ad`, `.loom`) pass the shared guard `scripts/check_hdf5_input.py` first. It is the same file the single-cell skill carries. A file that reads other files, through an external link, external storage or a virtual dataset, is refused and nothing else is read from it. Never open a received `.h5ad` with anndata, scanpy or Seurat before the guard says it is ok, and never load a model from a file you received.

After the pointer, work on a derived, smaller copy inside the root, or read named slices with the file's own library. Report which columns and ranges you read.

## `quality_screens.py`

```bash
python scripts/quality_screens.py data.csv --root /approved/project \
  --order-pair start_col:end_col --upper-limit age_col:120 \
  --key-column record_key \
  --reference-file parents.csv --link-column parent_key --reference-key key
```

What it screens, per column:

- **Role.** From the column name, the inferred type and the share of distinct cells, never from a sample value. A column no rule places is `unclear`, and an unclear column is treated as sensitive: only counts are given for it, and no code or value is named.
- **Completeness.** A band (complete above 99 percent, mostly complete 95 to 99, incomplete 80 to 95, sparse below 80) and the share missing.
- **Placeholder codes.** Cells equal to a fixed list of codes (-1, 99, 999, N/A, unknown, 1900-01-01 and the like). The list is in `_screens.py`; the report gives counts by kind of code, never which cells.
- **Format shapes.** For text columns, counts of shapes (9 digit, A upper case, a lower case), such as nine digits in 98 percent. Never for free text, which gets a length mean only.
- **Mixed types, padding, case.** Cells that are numbers in a text column, leading or trailing whitespace, and values spelled in more than one case.
- **Terminal digits.** A chi-square statistic against uniform last digits and the share ending in 0 or 5. A preference points to rounded or estimated entries. No per-digit count is printed.
- **Flatlines, instrument limits, smoothness.** The longest run of one repeated value, the share of cells at the lowest and highest observed value (the value is not printed), and the ratio of step spread to overall spread. A pile-up at an end can be an instrument limit; an implausibly smooth series can be interpolated or generated.
- **Dates.** Coverage by year with small years hidden, years with no rows, and future dates against `--as-of-year`. A birth or death date column gets no year range.
- **Rules you set.** `--order-pair` counts rows where the second column is before the first; `--upper-limit` counts rows above a limit you chose; `--key-column` counts keys that repeat; `--reference-file` counts rows whose link has no parent. All are counts, and a key value is never printed.

A flag is a prompt to look, not a defect, and never a reason to delete or change a value.

## `control_chart.py`

An individuals and moving-range chart of one numeric column in collection order: the centre is the baseline mean, the spread is the mean moving range over 1.128, and the limits are three spreads out. It counts four signals: a point beyond a limit, eight in a row on one side, six in a row rising or falling, and two of three beyond two spreads. The first signal is placed in a tenth of the rows, not a row number.

```bash
python scripts/control_chart.py runs.csv --root /approved/project \
  --column assay_value --order-column run_date --baseline-points 60 \
  --confirm-measurement
```

Pick a baseline of rows you believe were in control; a baseline that already drifts widens the limits. The centre and limits print only when the column passes the profile's floor for means and its name does not place it as an identifier, quasi-identifier such as age or sex, date or free text. A column no rule places is treated as sensitive too; pass `--confirm-measurement` to say it is an instrument or assay reading and print its limits. Printed values are rounded to three significant figures and the baseline is rounded down to a multiple of ten rows, so two runs cannot be subtracted to recover one row. The report gives the lag-one autocorrelation of the baseline and warns when it is above 0.3, because limits from the moving range are then too narrow. With four rules read together and many points, some false signals are expected.

## `base_rate_check.py`

`predictive` turns sensitivity, specificity and a prevalence you state into the positive and negative predictive values, and shows them at five other prevalences. `observed` gives the prevalence of a labelled column with a Wilson interval, overall and by one grouping column; groups under 11 rows are hidden with one more beside them, and the overall figures are withheld while any group has a hidden count or share. When every group clears, each group's share of the positives is shown beside its share of all rows, with an interval corrected over the number of groups; a group outside it is labelled exploratory, because the groups were not fixed before looking at the data.

```bash
python scripts/base_rate_check.py predictive --sensitivity 0.95 --specificity 0.95 --prevalence 0.01
python scripts/base_rate_check.py observed labels.csv --root /approved/project \
  --label-column status --positive-value case --group-column site
```

State the prevalence of the population a result will be used in and where the sensitivity and specificity were measured. A test that looks accurate in a balanced validation set can mislead where the condition is rare.

## Ideas taken, and where they come from

The signal-count idea for flat and over-smooth columns comes from reading `src/sciagent/guardrails/validator.py` in smestern/sciagent (no licence file, so ideas only, written fresh). The pointer idea comes from the large-file skill of ai4s-research/open-science (MIT), rewritten under this skill's contract. Both are credited in `PROVENANCE.md`.

## Related documentation

- `references/database_route.md`
- `references/general_scientific_formats.md`

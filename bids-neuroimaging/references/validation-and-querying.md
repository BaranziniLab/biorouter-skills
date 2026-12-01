# Validating and querying a BIDS dataset

> Rewritten in Biorouter's words from the K-Dense `bids` skill (Yaroslav Halchenko, CC BY 4.0, https://creativecommons.org/licenses/by/4.0/); see `LICENSE-UPSTREAM` and `PROVENANCE.md` for the statement of changes. The validator and PyBIDS were not run in the Biorouter build of this page.

## The validator

Use the current BIDS validator, version 2.x. It is a Deno-based program, installable from its Python wrapper on PyPI or run through Deno directly; the older Node validator is legacy. Always record two numbers with the result: the validator version and the BIDS schema version it checked against.

- Run it on the dataset root and read its JSON output for issue codes, not only the text summary.
- **Errors** block a valid dataset; **warnings** do not, but each deserves a decision. Common ones: inconsistent subjects (not every subject has the same files), missing optional metadata, and files the validator does not recognise.
- Put intentional extra files or folders in a `.bidsignore` file at the root (gitignore-style patterns) and say why in the README or `CHANGES`. Do not use it to hide errors.
- The current validator has no switch for the legacy "ignore subject consistency" behaviour; review the issue code and document missing data in `participants.tsv` or `scans.tsv`.
- Do not rely on the raw-BIDS validation of `sourcedata/` or `derivatives/` to describe their content; derivatives are validated as their own datasets.

An offline pre-pass is `python3 -I scripts/bids_lint.py DATASET`. It reads names and small text files, flags the common structural faults (missing description or README, participants mismatches, file names that do not match their folder, bad TSV hygiene, a bold run with no repetition time or task name through inheritance, DICOM in the raw tree) and states what it does not check. It does not replace the validator.

### Frequent causes, with the fix

| Symptom | Cause | Fix |
|---|---|---|
| "Not a BIDS dataset" | no `dataset_description.json` at the root | add one with at least Name and BIDSVersion |
| Derivatives not recognised | derivative folder lacks its own `dataset_description.json` with `DatasetType` set to `derivative` | add it, with `GeneratedBy` |
| TSV rejected | spaces instead of tabs, a byte order mark, Windows line endings, empty cells, `NA` or `NaN` for missing | tab separated, UTF-8 without BOM, Unix newlines, write missing values as `n/a` |
| Event timing off | onsets measured from the trigger or the wrong start | onsets are seconds from the first stored data point of the recording; if volumes were dropped before storage, reset time zero; negative onsets are allowed |
| Missing SliceTiming | converter could not read it | see `references/conversion.md`; do not invent it |
| Wrong phase-encoding sign | axis labels confused with anatomy | use image axes and confirm from the header |

## Querying with PyBIDS

PyBIDS indexes a dataset and answers questions about it:

```python
from bids import BIDSLayout

layout = BIDSLayout("/data/dataset", database_path="/cache/pybids-index")  # cache outside the dataset
layout.get_subjects(); layout.get_tasks()
files = layout.get(subject="01", task="rest", suffix="bold", extension=".nii.gz")
meta = layout.get_metadata(files[0].path)       # sidecar metadata after inheritance
```

- Indexing a large dataset is slow; give `database_path` a folder outside the dataset, and rebuild with `reset_database=True` after the dataset changes.
- To include derivatives, pass `derivatives=True` or the derivative paths; each needs its own `dataset_description.json`.
- Entity filters match exactly; check spelling and the leading `.` on extensions.
- Retrieved metadata is the **merge** of sidecars from the root down, with the most specific winning. Print it for a few files from different subjects before trusting a pipeline's inputs.
- `layout.get_metadata` is not a compliance check; indexing success means the names were readable, not that the dataset is valid.

## Reading counts

After indexing, build a table of subject by session by task by run with the number of files per cell, and compare it with the study's recruitment and acquisition logs. Missing cells need an explanation recorded in the dataset (a `scans.tsv` quality column, a note in the README), not a silent gap.

## Do not trust a conversion that was never validated

Run the validator after every conversion and every metadata edit while the dataset is small. Faults found at 5 subjects cost minutes; at 500, days.

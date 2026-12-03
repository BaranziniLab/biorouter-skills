# Results record and data contract

Use this when the numbers of a run will go into a report, a table or a figure. It gives every number one provenance label and ties the numbers to the data that produced them, so a reader can tell a measurement from a placeholder. Read it from Step 1 of `reporting-and-archiving-findings` and from the claim check in `verifying-results-before-claiming`.

## The three provenance labels

There are exactly three. A number carries one of them, and no other word stands in for it.

| Label | Means | Allowed where |
|---|---|---|
| `measured` | Real code ran on real, named data in this project, and the output was read back | Anything, with the data named in the caption or the methods |
| `simulated` | The number came from a simulator, a toy model or generated data | Only when the report says so in the text and the caption |
| `illustrative` | Someone wrote it by hand to show a shape | Avoid. If used, the caption says "illustrative, not a measurement" |

Rules:

- A label belongs to each table cell, each plotted point and each number quoted in prose, not to the document as a whole.
- If you cannot tell which label a number has, treat it as `simulated` and say so. Never upgrade a label to make a result read better.
- A caption never claims more than its label. No "three-seed mean" without three real seeds. No bold best-in-row on a comparison whose other rows were not measured.
- A label that was `simulated` stays visible on the figure itself, not only in the surrounding text.

## When a run may be called `measured`

All four hold:

1. The code ran on data that is not simulated.
2. The data contract below names the source, the version and the split.
3. The results file points back to this run: its command, time and environment.
4. A reader can trace every reported number to a key in that file.

`measured` says the numbers came from real execution on bound data. It does not say the design was good; the red-team and verification steps judge that.

## The data contract

Write `data_contract.md` beside the results file before the run is reported. One short section each:

- **Task binding.** The research question, the task type and the target variable.
- **Dataset route.** One mode: `user-supplied`, `found-by-the-agent`, `reused-public`, `controlled-access` or `synthetic`. Then the source, a stable identifier (DOI, accession or repository record, in that order of preference), the version or snapshot date, and the licence or access condition. A search that picked a dataset is a valid route; record that it was a search and what else was passed over.
- **Files used.** Each file or subset and its role: train, validation, test, labels or metadata.
- **Split protocol.** Where the split came from, the rule, and the leakage risks you checked.
- **Pre-processing.** Raw to model input, normalisation and filtering, and every exclusion with its count.
- **Reuse notes.** Whether the run may be called `measured`, what source-data or sharing follow-up is owed, and the risks still open.

Red flags: the code reads local files the contract never names; the source is only "public data"; no split rule is written; controlled data are described as openly shareable; the report says `measured` while the results file still points at a simulator.

If the data are controlled or restricted, record the route of access and do not imply that anyone can rerun it.

## The results record

Keep one machine-readable results file per run, for example `results.json`, with at least:

- `task`: one line.
- `dataset`: one line, plus the path of the data contract.
- `metrics`: the names of the metrics.
- `seeds`: the seeds actually run.
- `provenance`: an object with `mode` (one of the three labels above), `source` (the command or script that wrote it), `dataset_contract` (its path), `timestamp`, `hardware` and the wall-clock time.
- `summary`: per method and metric, the mean, the spread and the number of seeds, so `n_seeds` can be checked against `seeds`.

Check the file before you report:

- `provenance.mode` is one of the three labels, spelled exactly.
- If it says `measured`, `dataset_contract` points to a file that exists and passes the four conditions above.
- `n_seeds` equals the length of `seeds` for every row.
- Every number in the report is a key in this file, or is labelled otherwise.

Archive the results file and the data contract with the code, the lockfile and the frozen registration.

# Working through an audit without losing it

An audit has many small judgement calls: each table, each panel, each reported number. Trying to do it in one pass gives a shallow list. Work in small batches and keep every result on disk, so a stopped session can be picked up.

## Three rules

1. **The folder is the record.** Write each finding to its own file the moment you have it. The report is assembled from those files, never from memory.
2. **Progress shows on disk.** Count files, not impressions. A track with nothing in it is not finished: it holds a finding, a `_clean.md` or an `_inapplicable.md`.
3. **A batch is small enough to finish and to repeat.** One table, one figure, or four to eight panels per step.

## Run folder

```
input_manifest.md          what was examined, what was blocked, tools and settings
reported_values.csv        the numbers track input (transcribed by you, location for every row)
results/                   script output (JSON, TSV)
materials/                 the person's files and any downloads
panels/                    panel crops
findings/numbers/<id>.md   one file per finding (numbers and source data)
findings/images/<id>.md    one file per finding (images)
dispositions.md            append-only list of what was decided about each finding
audit_report.md            assembled last
```

Finding ids read `<where>-<what>`, for example `table2-grim` or `fig3b-fig5c-overlap`, so the report can cite a file by its path.

## Batches

| Step | Size | Leaves behind |
|---|---|---|
| Gather | the manifest and the extraction | `input_manifest.md`, `materials/` |
| Numbers | one table or one results paragraph | rows in `reported_values.csv`, script output, a finding per mismatch |
| Source data | one workbook | script output, a finding per flag you could not explain |
| Images | four to eight panels | a finding per pair worth a person's look |
| Grade and assemble | one section at a time | `audit_report.md` |

## Resuming

Look at the folder, not at your memory: is the manifest written, how many rows are in `reported_values.csv`, which results files exist, how many findings per track, is a report started. Continue the step that is incomplete. Do not redo work that is already on disk.

## Before you deliver

Run `scripts/check_audit.py RUN_DIR`. A failing gate goes back to the step that owns it. See `quality-gate.md`.

## Dispositions

When the person decides something about a finding (asked the authors, set it aside, found the explanation), add one line to `dispositions.md`: `DATE | finding id | what was decided | who decided`. The list only grows. `check_audit.py` keeps a hash chain next to it and fails if an earlier line is edited or removed. The agent records decisions the person made; it does not make them.

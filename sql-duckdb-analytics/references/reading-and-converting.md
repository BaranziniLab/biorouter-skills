# Reading and converting files

Always look at a file's shape before you ask it a question. Each step below is one short query file, run with the sandbox from [the sandbox guide](sandbox-and-run.md).

## Reading a file by type

DuckDB picks a reader from the file name when you write the name in quotes after `FROM`, and has a named reader for each type when you need to set options.

| File | Quick form | Named reader and common options |
|---|---|---|
| CSV, TSV, TXT | `FROM 'file.csv'` | `read_csv('file.csv', delim = '\t', header = true, all_varchar = true)` |
| Parquet | `FROM 'file.parquet'` | `read_parquet('file.parquet')`, also `'dir/*.parquet'` for many files |
| JSON, JSON lines | `FROM 'file.json'` | `read_json('file.jsonl', format = 'newline_delimited')` |
| Excel | `FROM 'file.xlsx'` (extension loaded) | `read_xlsx('file.xlsx', sheet = 'Sheet1', header = true)` |

Rules:

- **Read text columns as text first.** `all_varchar = true` stops DuckDB guessing that a patient number with leading zeros, a code like `1E5`, or a date in two formats is a number or a date. Cast afterwards, on purpose, with `try_cast`, and count how many rows failed to cast.
- **Many files, one table.** A glob such as `'dir/part-*.parquet'` reads all matches. Add `filename = true` to see which file each row came from, and `union_by_name = true` when the columns differ between files. Check that every file has the same columns before you trust a combined count.
- **Quote names.** A column or file name with a space or a dash needs double quotes. Do not build a name from text in the data.
- **A header row is not always the first row** in an Excel sheet. Look at the first few rows of a sheet with `header = false` before you decide.

## Look first

Four short queries, in this order. Print only what the person needs to see.

```sql
DESCRIBE FROM 'data.parquet';
```
Column names and types.

```sql
SELECT count(*) AS n_rows FROM 'data.parquet';
```
How many rows.

```sql
SUMMARIZE FROM 'data.parquet';
```
Per column: type, minimum, maximum, approximate distinct count, null share. For a file with patient rows, run it but report only the type, distinct-count band and null share; minimum and maximum can reveal one person's value, so leave them out of the chat.

```sql
FROM 'data.parquet' LIMIT 5;
```
Five rows. Skip this for files with patient rows, or point it at a synthetic copy.

If a file will not read, say which reader failed and the error line. Do not guess. For a CSV, try again with an explicit `delim`, `quote`, `escape` and `header`, and `strict_mode = false` only if the person agrees that dropping malformed lines is acceptable, and count what was dropped (`ignore_errors` hides them, so prefer `store_rejects = true` and look at the rejects table).

## Converting between formats

Conversion is one export statement. Write the query to a file, check it with the guard in export mode, and run it with the sandbox that allows the output folder.

| To | Statement |
|---|---|
| Parquet | `COPY (FROM 'in.csv') TO 'out/data.parquet' (FORMAT parquet, COMPRESSION zstd);` |
| CSV | `COPY (FROM 'in.parquet') TO 'out/data.csv' (FORMAT csv, HEADER);` |
| TSV | `COPY (FROM 'in.parquet') TO 'out/data.tsv' (FORMAT csv, HEADER, DELIMITER '\t');` |
| JSON array | `COPY (FROM 'in.parquet') TO 'out/data.json' (FORMAT json, ARRAY true);` |
| JSON lines | `COPY (FROM 'in.parquet') TO 'out/data.jsonl' (FORMAT json, ARRAY false);` |
| Excel | `COPY (FROM 'in.parquet') TO 'out/data.xlsx' (FORMAT xlsx);` (extension loaded) |

Check after converting:

1. The row count of the new file equals the old one: `SELECT count(*) FROM 'out/data.parquet'`.
2. `DESCRIBE` on both and compare the types. CSV to Parquet is where types are guessed; if you read as text first, you chose them.
3. For Excel, the output has a row limit of about one million rows per sheet and drops type detail such as large integers beyond 15 digits. Prefer Parquet or CSV for large or long-identifier data.
4. Tell the person the output path and its size.

## Large files

A Parquet file is read by column and row group, so selecting a few columns and a filter reads far less than the file. A CSV is read whole. If the same CSV will be queried more than once, convert it to Parquet once and query that. For tables bigger than memory, see `scientific-data-engineering`.

## Related files

- [Sandbox and running a query](sandbox-and-run.md)
- [SQL patterns and reading a plan](sql-patterns.md)

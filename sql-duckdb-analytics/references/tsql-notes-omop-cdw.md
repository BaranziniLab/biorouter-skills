# T-SQL notes for OMOP and CDW exports

Many UCSF analysts learned SQL on SQL Server. Their queries, and the queries in OMOP documentation, are often T-SQL. This page lists what changes when the same question is asked of exported files in DuckDB, and what to check in OMOP-shaped and warehouse-shaped tables. It is original to this skill and covers query syntax and data handling only, not clinical meaning.

## What this page is for

The person has exported tables (Parquet, CSV or Excel) from the OMOP de-identified database or the Clinical Data Warehouse, or has files shaped like them, and wants to ask questions of the files. It is not a way to reach those databases: the read-only OMOP and CDW extensions do that, under their own access rules.

Exports from these sources can hold protected information even when the source is called de-identified. Start with the warning in SKILL.md. Never run a query that prints a person-level row to the chat.

## T-SQL to DuckDB

| T-SQL | DuckDB |
|---|---|
| `SELECT TOP 10 ...` | `SELECT ... LIMIT 10` |
| `[Column Name]` | `"Column Name"` |
| `a + b` joining text | `a \|\| b` or `concat(a, b)` (`+` on text is an error) |
| `ISNULL(x, 0)` | `coalesce(x, 0)` |
| `IIF(c, a, b)` | `CASE WHEN c THEN a ELSE b END` or `if(c, a, b)` |
| `GETDATE()`, `SYSDATETIME()` | `now()`, `current_date` |
| `DATEDIFF(day, a, b)` | `date_diff('day', a, b)` (same order: start, then end) |
| `DATEADD(day, 30, d)` | `d + INTERVAL 30 DAY` |
| `YEAR(d)`, `MONTH(d)` | `year(d)`, `month(d)` or `extract(year FROM d)` |
| `CONVERT(date, x)`, `CAST(x AS date)` | `CAST(x AS DATE)` or `try_cast(x AS DATE)` |
| `LEN(s)` | `length(s)` (T-SQL ignores trailing spaces; DuckDB counts them) |
| `CHARINDEX(sub, s)` | `strpos(s, sub)` (arguments reversed) |
| `SUBSTRING(s, start, len)` | `substring(s, start, len)` (start is 1-based in both) |
| `STRING_AGG(x, ',')` | `string_agg(x, ',')` |
| `a / b` on two integers | `a // b` for whole division; `a / b` gives a decimal in DuckDB |
| `SELECT ... INTO #t FROM ...` | a CTE (the guard refuses `CREATE`, so there is no temporary table) |
| `WITH (NOLOCK)` | remove it |
| `dbo.person` | `person` (a file name or a view over it) |
| `CROSS APPLY` | `CROSS JOIN LATERAL` or a join |
| `OFFSET n ROWS FETCH NEXT m ROWS ONLY` | `LIMIT m OFFSET n` |
| `NEWID()` | `uuid()` (random, differs on every run) |

Three differences that change answers without an error:

1. **Integer division.** `3 / 2` is 1 in T-SQL and 1.5 in DuckDB.
2. **Text comparison.** SQL Server collations are often case-blind; DuckDB's default is case-sensitive. Use `lower(a) = lower(b)` or `ILIKE`, and say so.
3. **Trailing spaces and empty strings.** T-SQL pads in comparisons and treats `''` and `NULL` as different, which carries over, but exports often turn empty cells into `NULL` or the other way. Count both.

Temporary tables, procedures, variables with `@` and `GO` batch separators do not carry over. Rewrite them as CTEs and separate query files.

## OMOP-shaped files

The OMOP common data model keeps one table per kind of fact (`person`, `visit_occurrence`, `condition_occurrence`, `drug_exposure`, `measurement`, `observation`, `procedure_occurrence`, `death`) and joins them on `person_id`, with the meaning of a code in the vocabulary tables (`concept`, `concept_relationship`, `concept_ancestor`).

- **A concept id is not a code.** Every `*_concept_id` points to the `concept` table. Look the name up in the person's own `concept` file, never from memory, and print the name next to the id in the result. If the file has no `concept` table, say that the ids cannot be named and stop.
- **Standard and source ids.** `condition_concept_id` is the standard concept; `condition_source_concept_id` and `condition_source_value` hold what the source system wrote. Check which one the person means, and state which you used.
- **Descendants.** A group such as "all kinds of type 2 diabetes" needs `concept_ancestor` and the person's own concept set. Do not assemble a list of ids yourself.
- **Zero means no mapping.** A `*_concept_id` of 0 is "no matching concept", not a category. Count the zeros and report them.
- **Dates.** `*_date` and `*_datetime` columns can both be present and can disagree on the day. Pick one and say which. Windows around an index date (for example 365 days before) use `date_diff` or `+ INTERVAL`, and inclusive or exclusive ends must be stated.
- **Observation periods.** A person only counts as observed between `observation_period_start_date` and `observation_period_end_date`. Join to it before you count an absence of a record.
- **De-identified exports shift dates.** In a date-shifted export each person's dates move by one amount, so intervals within a person hold and calendar dates across people do not. Do not report a calendar trend from shifted dates.

```sql
-- people with at least one visit, and how many visits each had (invented table names)
WITH v AS (
    SELECT person_id, count(*) AS n
    FROM '/data/in/visit_occurrence.parquet'
    GROUP BY person_id
)
SELECT
    CASE WHEN n >= 10 THEN '10 or more' ELSE n::VARCHAR END AS visits,
    count(*) AS n_people
FROM v
GROUP BY ALL
HAVING count(*) > 10   -- do not show a group of 10 people or fewer
ORDER BY ALL;
```

The `HAVING` line hides small groups. If one group is hidden, a visible total can reveal it by subtraction; report "fewer than 11" for the hidden ones and do not print a total that includes them next to the groups.

## Warehouse-shaped exports (CDW)

Clinical warehouse extracts are usually wide, one row per encounter or per result, and keyed by internal numbers that are not OMOP's.

- **Read everything as text first** (`all_varchar = true`). Medical record numbers, encounter numbers and order ids lose leading zeros or turn into floating point when guessed as numbers, and the join then silently drops rows.
- **Result values are messy.** A lab value column can hold numbers, `<5`, `>100`, `neg` and `see note` together. Parse with `try_cast`, count what failed, and keep the original text beside the number. A comparison operator in the text is information; do not strip it without saying.
- **Units differ.** The same test appears in more than one unit. Group by test and unit before you average anything.
- **Free text** (notes, comments) is the highest-risk column. Leave it out of every output (`SELECT * EXCLUDE (note_text)`), and do not search it for names or dates.
- **One row per encounter versus one per patient.** Count both. A person with many encounters is counted many times if you count rows.
- **Warehouse extracts are snapshots.** State the extract date. A query over a file says nothing about records added later.

## Check against the source

Before a number goes into a paper or a decision, the person (or a person who knows the source) should reproduce one count in the source system with the original T-SQL. A match on one count with the same filters is a better check than a long review of the query.

## Related files

- [SQL patterns and reading a plan](sql-patterns.md)
- [Reading and converting files](reading-and-converting.md)
- [Sandbox and running a query](sandbox-and-run.md)

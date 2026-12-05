# SQL patterns and reading a plan

Portable patterns first, then the DuckDB shortcuts that make queries shorter, then how to read a plan. Every table name below is invented.

## Portable patterns

These work in DuckDB, PostgreSQL, SQL Server (with the changes in the T-SQL notes) and most other engines.

**One CTE per step.** Name each step for what it holds.

```sql
WITH adults AS (
    SELECT person_id, birth_year
    FROM person
    WHERE birth_year <= 2006
),
visit_counts AS (
    SELECT person_id, count(*) AS n_visits
    FROM visit
    GROUP BY person_id
)
SELECT a.person_id, coalesce(v.n_visits, 0) AS n_visits
FROM adults AS a
LEFT JOIN visit_counts AS v ON v.person_id = a.person_id;
```

**Check a join key before you join.** A key with repeats multiplies rows.

```sql
SELECT count(*) AS n_rows, count(DISTINCT person_id) AS n_keys FROM person;
```

If `n_rows` is larger than `n_keys`, the key is not unique and a join on it is many-to-one or many-to-many.

**Conditional counts.**

```sql
SELECT site,
       count(*) AS n,
       count(*) FILTER (WHERE outcome = 'yes') AS n_yes
FROM cohort
GROUP BY site;
```

The portable spelling is `sum(CASE WHEN outcome = 'yes' THEN 1 ELSE 0 END)`.

**Averages, spread and rounding.**

```sql
SELECT site,
       count(age) AS n,
       min(age) AS youngest_age,
       max(age) AS oldest_age,
       round(avg(age), 1) AS mean_age,
       median(age) AS median_age,
       quantile_cont(age, 0.9) AS p90_age,
       round(stddev_samp(age), 1) AS sd_age
FROM cohort
GROUP BY site;
```

Give the count beside every average, and count the nulls the average skipped. `median` and `quantile_cont` are DuckDB's own; `quantile_cont` interpolates between rows.

**Rank, first row per group, running total.**

```sql
SELECT *
FROM (
    SELECT person_id, visit_date,
           row_number() OVER (PARTITION BY person_id ORDER BY visit_date) AS rn
    FROM visit
) AS t
WHERE rn = 1;

SELECT visit_date,
       sum(n) OVER (ORDER BY visit_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_n
FROM daily_counts;
```

`row_number` breaks ties arbitrarily; add a second sort column when ties are possible, or use `rank()` and say so.

**Previous and next row.** The first row of each group has no previous row, so the result is null. Keep it null unless you have a reason to treat it as zero.

```sql
SELECT id, date, value,
       lag(value) OVER (PARTITION BY id ORDER BY date) AS previous_value,
       lead(value) OVER (PARTITION BY id ORDER BY date) AS next_value,
       rank() OVER (PARTITION BY id ORDER BY value DESC) AS value_rank
FROM measurements;
```

**Anti-join.** Rows in A with no match in B: `WHERE NOT EXISTS (SELECT 1 FROM b WHERE b.id = a.id)`. Prefer it to `NOT IN`, which returns nothing when B holds a null.

**Percent of total.** Write `100.0` for engines that truncate integer division. `NULLIF` returns null when the total is zero.

```sql
SELECT site, 100.0 * n / nullif(sum(n) OVER (), 0) AS percent_of_total
FROM site_counts;
```

**Nulls.** `count(col)` skips nulls and `count(*)` does not. `col = NULL` is never true; write `col IS NULL`. `NULLIF(a, 0)` avoids a division by zero.

## DuckDB shortcuts

These are DuckDB's own and shorten a query. They do not carry to other engines, so say so when a query will be copied elsewhere.

| Want | Write |
|---|---|
| Read a file as a table | `FROM '/data/in/data.parquet'` |
| Select everything, query starts with FROM | `FROM t WHERE x > 10` |
| Group by every column you did not aggregate | `GROUP BY ALL` |
| Sort by every column, for a repeatable order | `ORDER BY ALL` |
| All columns except some | `SELECT * EXCLUDE (note, free_text)` |
| Change one column and keep the rest | `SELECT * REPLACE (upper(site) AS site)` |
| Same function over many columns | `SELECT min(COLUMNS('^lab_')) FROM t` |
| Stack tables with different column order | `UNION ALL BY NAME` |
| Percentage sample | `LIMIT 10%` or `USING SAMPLE 1000 ROWS` |
| Count rows | `count()` |
| Largest three values per group | `max(value, 3)` or `arg_max(id, value, 3)` |
| Wide to long and back | `FROM t UNPIVOT (value FOR name IN (a, b))` and `FROM t PIVOT (sum(value) FOR name IN ('a', 'b'))` |
| Distinct on a key, keep the first row | `SELECT DISTINCT ON (person_id) * FROM t ORDER BY person_id, visit_date` |
| Reuse an alias in the same query | `SELECT price * qty AS total, total * 0.2 AS tax` |
| Integer division | `a // b` (a plain `/` gives a decimal) |
| Safe cast | `try_cast(x AS INTEGER)` |
| Text pattern | `ILIKE '%term%'` (case-blind) or `regexp_matches(x, 'pattern')` |
| Nested data | `unnest(list_col)`, `list_col[1]`, `struct_col.field` |
| Nearest earlier timestamp | `ASOF JOIN ... ON a.id = b.id AND a.t >= b.t` |

Do not use `SELECT *` on a wide table to look around; name the columns, or use `EXCLUDE`.

## Working with values

These examples find the IDs with the three highest values per site, summarize matching columns, and turn a list of tags into rows.

```sql
SELECT site, arg_max(id, value, 3) AS highest_value_ids FROM measurements GROUP BY site;
SELECT min(COLUMNS('^lab_')) FROM measurements;
SELECT id, unnest(tags) AS tag FROM measurements;
```

Cast a known type with `CAST`. Use `TRY_CAST` when an unparseable value should become null, and count those rows before using the result.

```sql
SELECT cast(recorded_at AS DATE) AS recorded_on,
       try_cast(text_col AS INTEGER) AS parsed_value,
       if(text_col IS NULL, 'missing', 'present') AS input_status
FROM measurements;
```

Choose text operations based on what you need to compare, extract or summarize.

```sql
SELECT concat(upper(site), ' / ', lower(department)) AS label,
       length(code) AS code_length, strpos(code, '-') AS dash_position,
       substring(code, 1, 3) AS code_prefix
FROM measurements;
SELECT count(*) FROM measurements WHERE regexp_matches(code, '^[A-Z]');
SELECT string_agg(DISTINCT site, ', ' ORDER BY site) AS sites FROM measurements;
```

## Dates and times

Say which type a column is: `DATE`, `TIMESTAMP` or `TIMESTAMPTZ` behave differently. Common forms:

```sql
date_trunc('month', visit_date)
date_diff('day', start_date, end_date)         -- whole days between
visit_date + INTERVAL 30 DAY
extract(year FROM birth_date)
year(visit_date)
month(visit_date)
strptime(text_col, '%m/%d/%Y')                  -- text to timestamp
strftime(visit_date, '%Y-%m')                    -- date to text
```

A date stored as text in two formats (`03/04/2021` and `2021-03-04`) needs both parsed and a count of the rows each handled. Never decide that `03/04` is March or April without asking.

Generate a run ID and timestamp when you need to record a query run. Each run gets a new ID.

```sql
SELECT uuid() AS run_id, now() AS recorded_at;
```

## Reading a plan

`EXPLAIN SELECT ...` prints the plan without running the query. `EXPLAIN ANALYZE SELECT ...` runs it and prints time and row counts per step. Read it from the bottom up: scans first, then filters, joins, aggregates.

Look for:

- **A scan that reads every column.** Name only the columns you need. A Parquet scan shows the columns it projects.
- **A filter above a join.** A filter on one side's column should run before the join where it can. Rewrite with a CTE that filters first, then join.
- **A join whose output row count dwarfs both inputs.** The key has repeats on both sides. Aggregate one side to one row per key first.
- **A sort of a huge table to take a few rows.** Add `LIMIT` with the `ORDER BY`, or use `max(value, n)`.
- **A text comparison on a column that could be a number or date.** Cast once in a CTE.
- **Spilling to disk.** The query needs more memory than the limit. Reduce columns and rows, or raise the limit.

Change one thing at a time and run `EXPLAIN ANALYZE` again. Keep the first result and check that the faster query returns the same row count and the same totals.

## Before you hand over a query

- It runs from a clean start with the prelude and nothing else.
- It names its input files and has no hidden dependence on the working folder.
- Row counts before and after each join were checked and are stated.
- Any filter, cast failure or dropped row is reported.
- It prints a bounded result; large results were written to the output folder.

## Related files

- [Reading and converting files](reading-and-converting.md)
- [T-SQL notes for OMOP and CDW exports](tsql-notes-omop-cdw.md)
- [Sandbox and running a query](sandbox-and-run.md)

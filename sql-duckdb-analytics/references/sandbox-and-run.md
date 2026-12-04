# Sandbox and running a query

This page says how to run one query so it can read the named files, write one output folder and do nothing else. The settings are DuckDB's own security settings; the helper scripts only write them down correctly.

## Why a sandbox

A SQL engine can read any file the account can read, write files, list folders, load extensions and read environment variables. A query written from a request, or copied from a message, should not get all of that. DuckDB can be told once, at the start, which folders and files it may touch, and then be told to refuse any later change to its settings.

## The prelude

`scripts/make_prelude.py` prints a short SQL file. Typical use:

```
python3 scripts/make_prelude.py --read /path/to/input_dir --write-dir /path/to/output_dir > prelude.sql
```

Options: `--read` (a folder or one file, repeat it), `--write-dir` (one folder for results), `--memory-limit` (default `4GB`), `--threads` (default 4), `--temp-dir` (a folder DuckDB may use to spill large sorts and joins) and `--load excel` (see below). Paths must be absolute, free of wildcards and control characters, and not the filesystem root, the home folder itself or a credential folder such as `.ssh`, `.aws` or `.gnupg`. The script refuses an output folder that sits inside an input folder, or the reverse, so an export cannot overwrite an input.

What it writes, in this order, and why the order matters:

1. `LOAD excel;` only when asked. An extension has to be loaded before external access is switched off, and it has to be installed already (see below).
2. `SET memory_limit`, `SET threads`, and `SET temp_directory` when asked.
3. `SET allow_persistent_secrets = false;` so nothing is saved for later runs.
4. `SET autoinstall_known_extensions = false;` and `SET autoload_known_extensions = false;` so a query cannot pull in code.
5. `SET allowed_directories = [...]` for folders and `SET allowed_paths = [...]` for single files. These must come before the next line.
6. `SET enable_external_access = false;` which, with the two lists above, limits reads and writes to those places and blocks everything else outside the process.
7. `SET lock_configuration = true;` which refuses any later `SET`. Nothing after this line can undo lines 2 to 6.

Read the prelude before you run it. Check that the folders are the ones the person named.

## The run command

```
duckdb :memory: -init prelude.sql -csv -f query.sql > /path/to/output_dir/result.csv
```

- `:memory:` means no database file is opened or created.
- `-init prelude.sql` runs your prelude at start. Naming a file here also stops the command-line tool from reading a startup file in the home folder.
- `-f query.sql` runs the query file and exits. Do not use `-c` with SQL typed into the command, and do not pipe SQL in through a shell string.
- `-csv` (or `-json`) sets the output format; the shell redirect writes the file. A plain read-only query therefore needs no `COPY` at all.

Flag names have changed between DuckDB releases. Run `duckdb -help` once in the installed version and `duckdb -version`, and adjust to what it lists. The settings, this command and `sql_guard.py` were written from DuckDB's published documentation, grammar and lexer, and none of them was run against a DuckDB build when this skill was written, so run the self-test below before you rely on them. If the installed version has a safe mode flag for the command-line tool, add it as well, since it switches off the tool's own dot commands.

To write Parquet, Excel or a partitioned folder, use the export form of the guard (one `COPY (SELECT ...) TO 'file' (FORMAT ...)`), and check it with `--mode export --out-dir OUTPUT_DIR`:

```
python3 scripts/sql_guard.py export.sql --mode export --allow-dir INPUT_DIR --out-dir OUTPUT_DIR
```

Name a new file. If the target exists, ask the person before replacing it.

If you use the Python `duckdb` package instead of the command-line tool, open `duckdb.connect(':memory:')`, run each statement of the prelude with `execute`, then the query, and fetch only a bounded number of rows. The same settings apply; the same lock applies.

## Check the sandbox once

```
python3 scripts/sandbox_selftest.py [--duckdb /path/to/duckdb]
```

It makes a temporary input folder, output folder and outside folder with invented values, builds the prelude, runs the exact command above and prints one line per guarantee: a read inside the input folder works, a read outside is refused, a later `SET enable_external_access = true` does not widen access, an export into the output folder lands there, and an export outside is refused. It exits 1 if any line fails. Run it once per DuckDB version. If a line fails, do not use the sandbox for real files; tell the person which line failed and check the flags against `duckdb -help`.

DuckDB's allowed folders are readable and writable alike, so the sandbox does not by itself keep a query from writing into the input folder. That rule is the export check in `sql_guard.py` (`--mode export` refuses a destination inside an input folder), so run exports through the guard.

## What the guard can and cannot see

`sql_guard.py` is a static check. It reads the text of the query and runs nothing. It was written from DuckDB's documented grammar and lexer (the keyword lists and the tokenizer of DuckDB 1.5 and 2.0) and was not run against a DuckDB build in the campaign that wrote this skill. The primary barrier is the set of DuckDB sandbox settings the prelude applies (allowed folders, external access off, extensions not loaded, configuration locked), and the self-test above is what shows those settings hold on the installed version. Treat the guard as a first filter in front of them.

What it checks:

- **One read-only statement.** It must start with `SELECT`, `WITH`, `FROM`, `VALUES`, `DESCRIBE`, `SUMMARIZE`, `SHOW` or `EXPLAIN`. Words that change state, load code or run other SQL (`COPY` outside export mode, `ATTACH`, `INSTALL`, `LOAD`, `SET`, `PRAGMA`, `CALL`, `CREATE`, `INSERT`, `query`, `query_table`, `json_execute_serialized_sql`, `getenv` and the like) are refused anywhere in the text.
- **Every function call is on a short allowed list.** The list is `FUNCTIONS_ALLOWED` in `sql_guard.py`: the four file readers (`read_csv`, `read_parquet`, `read_json`, `read_xlsx`), the aggregates, window functions and scalar functions the examples in this skill use, and `unnest` and `columns`. A test in `test_sql_guard.py` lists it and checks that every entry is called in an example in `SKILL.md` or `references/`. Any other name followed by `(` is refused, with the name in the reason, wherever it sits: a select list, a WHERE clause, after `FROM`, `JOIN`, a comma or `LATERAL`. The name is judged however it is written: in any case, in double quotes, with a `--` comment, a line break or spaces before the `(`. A call with a schema, catalog or value in front of it (`main.count(*)`, `x.upper()`) is refused. A `(` counts as syntax, not a call, only after one of the keywords in `GRAMMAR_BEFORE_PAREN` in `sql_guard.py` (such as `AS`, `IN`, `EXISTS`, `FROM` or `VALUES`; each is listed as a reserved or column-name keyword in DuckDB's keyword files for 1.5.6 and 2.0.1, which were read as text and not checked against a DuckDB build), after a name that follows `AS` (`FROM t AS u(x)`, `CAST(x AS DECIMAL(10, 2))`), after `OVER` or `FILTER` that follow a call, after `GROUP BY`, `ORDER BY` or `PARTITION BY`, or after `EXCLUDE` and `REPLACE` that follow `SELECT *`.
- **Catalog, settings, secret and extension names are refused wherever they appear**, called or not, alone or as part of a qualified name, and however they are written: as a plain word, in double quotes, or as text in single quotes or dollar quotes, because DuckDB reads a text in a FROM, JOIN or DESCRIBE position as a table name (`FROM 'duckdb_secrets'`, `DESCRIBE 'information_schema.tables'`). A quoted name or text is judged part by part between dots, in any case and with spaces trimmed. A double-quoted name that holds a character outside ASCII is refused unless it reads as a file path, because names are matched after upper-casing and how DuckDB folds such a character (a Kelvin sign for `k`, for example) was not checked; a quoted path with such a character keeps the path rules below. For the same reason, a text in single or dollar quotes that holds a character outside ASCII and does not read as a file path is refused where DuckDB could read it as a table name: right after `FROM`, `JOIN`, `LATERAL`, `ONLY`, `TABLE`, `DESCRIBE`, `DESC`, `SUMMARIZE`, `SHOW`, `PIVOT` or `UNPIVOT`, also through opening parentheses (`FROM ('x')`); next to a dot; and anywhere in a FROM list except right after an operator (`=`, `<`, `||` and the like), a `[` or `{`, or one of `AND`, `OR`, `NOT`, `IN`, `IS`, `LIKE`, `ILIKE`, `BETWEEN`, `WHEN`, `THEN`, `ELSE` and `AS`. A FROM list runs from `FROM` to the next `SELECT`, `WHERE`, `GROUP`, `HAVING`, `QUALIFY`, `WINDOW`, `ORDER`, `LIMIT`, `OFFSET`, `UNION`, `EXCEPT` or `INTERSECT` at the same bracket level (each a reserved keyword in DuckDB's keyword files for 1.5.6 and 2.0.1, so none can be a table alias); the `FROM` of `IS DISTINCT FROM` is a comparison and starts none. Such a text stays data everywhere else (`WHERE city = 'Zürich'`, `ON t.city = 'Zürich'`, a select list, a function's arguments). The names are any name starting `duckdb_`, `pragma_`, `pg_` or `sqlite_`, and `information_schema`, `current_setting`, `load_extension`, `getvariable` and `which_secret`. This includes a column or table whose own name starts with one of those prefixes (read it with `SELECT *` instead, or ask the person to rename it), a text value such as `'pg_x'` in a WHERE clause, and a file in the working folder named like one of them (`'duckdb_export.csv'`; write it with its folder, `'./duckdb_export.csv'`). A refused text is not repeated in the reason.
- **The text is read the way DuckDB's lexer reads it.** A `--` comment ends at a line feed or a carriage return. Block comments are refused: a `/*` anywhere outside a string or a quoted name, even inside a `--` comment, stops the query, because where a block comment ends depends on whether the parser counts nested `/* */` pairs, which the guard cannot confirm. Write `--` comments instead. Two strings in a row are refused, because DuckDB joins them into one. A backtick outside a string, a Unicode escape name (`U&"..."`), an escape string (`E'...'`, `U&'...'`) and a number glued to a letter or a dot (`1abc`, `1.upper()`) are refused. Control characters are refused anywhere, even inside a string. Parentheses must balance.
- **Paths.** Every quoted text that looks like a path, in single or double quotes, must resolve inside an input folder. URLs, a `name:` prefix in a path (`file:`, `a:/x`, `C:\x`), `~` paths and `..` in any path (also as `%2e%2e`, or padded with spaces or tabs) are refused. A file reader's first argument must be exactly one quoted path or one bracketed list of quoted paths (`['a.csv', 'b.csv']`) with nothing joined, sliced or cast onto it, and every later argument must be a named option (`header = true` or `header := true`). A list followed by anything else (`['a.csv'] || [...]`, `['a.csv'][1:]`, `['a.csv']::VARCHAR[]`), any other first argument and a second positional argument are refused, because DuckDB would build those paths while the query runs and the guard refuses such a path rather than judging it. A wildcard path is walked: at each wildcard the folder it searches, and every entry it lists, must resolve inside an input folder with symlinks followed as DuckDB follows them, so a link inside an input folder cannot lead a later wildcard out. A wildcard that climbs with `..`, a bracket class holding `.` and a recursive `**` are refused. A `name:` prefix is judged as a path only in a FROM or JOIN position, or when what follows it looks like a path (a slash or a data file extension), so a code such as `ICD10CM:E11.9` in a WHERE clause is accepted.
- **Exports** (`--mode export`) must be exactly one `COPY (read statement) TO 'file'` with a short list of format options, and the file must sit in the output folder, outside every input folder.

What it refuses that DuckDB would run, because the text alone cannot tell it from a call, a path built while the query runs or a catalog name, or cannot tell for certain how DuckDB reads it:

- A block comment: write `-- note`, not `/* note */`.
- A double-quoted name with a character outside ASCII that is not a file path (`"café"`): read the column with `SELECT *`, or ask the person to rename it.
- A text with a character outside ASCII in a table-name position (`FROM a, 'café'`, `EXTRACT(year FROM 'é')`, or a value in a FROM list after a word not listed above, such as `ON t.city SIMILAR TO 'Zür%'`): name a file with its folder or extension (`'./café.csv'`), and move such a comparison into WHERE.
- A table alias that names columns without `AS`: write `FROM t AS u(x)`, not `FROM t u(x)`.
- A column list on a CTE name: write `WITH t AS (SELECT 1 AS a)`, not `WITH t(a) AS (SELECT 1)`.
- `JOIN (subquery)`: put the subquery in a CTE and join the CTE by name.
- A type with arguments after `::`: write `CAST(x AS DECIMAL(10, 2))`, not `x::DECIMAL(10, 2)`.
- `range`, `generate_series` and every other function no example here uses.
- A reader whose list of paths is joined, sliced or cast (`read_csv(['a.csv'] || ['b.csv'])`): write one list, `read_csv(['a.csv', 'b.csv'])`.
- A text value that starts like a catalog name (`WHERE kind = 'pg_x'`): filter on another column or ask the person.

What it cannot see: anything decided while the query runs. A `name:` text with no slash or file extension listed after a comma in a FROM list (`FROM a, 'abc:def'`) is not judged as a path; the sandbox is the lock for that. The table-name positions for a text with a character outside ASCII were read from DuckDB's grammar files for 1.5 and 2.0 as text; a position they do not show, or a later release, could still read such a text as a table name, and whether DuckDB folds that character to an ASCII letter was not checked, so the sandbox is the lock for that too. It does not know which files exist beyond the wildcard walk, what a table holds, or what an installed extension adds. It is written against DuckDB 1.5 and 2.0; a later release may add syntax it reads differently, which is one more reason the sandbox settings, not the guard, are the lock.

## Excel files

Reading `.xlsx` needs DuckDB's `excel` extension (DuckDB 1.2 or later has `read_xlsx`). It is a signed core extension. Installing it needs the network, once, so it is the person's step, outside the sandbox:

```
duckdb -c "INSTALL excel;"
```

After that, add `--load excel` to the prelude command. If it is not installed or the version is older, ask the person to export the sheet to CSV from Excel, or use a spreadsheet skill to do it. Old `.xls` files are not covered by `read_xlsx`; convert them first.

## When something fails

- **`Permission Error` or "access denied" on a path.** The file is outside the allowed folders. Check the path before widening anything, and ask the person before adding a folder.
- **"Cannot change configuration option while the configuration is locked."** The lock works. Put the setting in the prelude, not the query, and tell the person if you needed a wider setting.
- **Out of memory.** Lower the work, not the lock: select fewer columns, filter earlier, aggregate before joining, or raise `--memory-limit` if the machine has room. Add `--temp-dir` so DuckDB can spill to disk.
- **A function is unknown or an extension is missing.** Do not load it from the query. Tell the person what it is and let them decide.
- **The guard says a reader takes only named options after its path, or must be given one quoted path.** Write every file as its own quoted path inside one bracketed list (`read_csv(['a.csv', 'b.csv'], header = true)`) or use one wildcard path, and pass every other setting by name.
- **The guard refuses a block comment or a quoted name or text with a character outside ASCII.** Rewrite each `/* ... */` as a `--` comment. For a column whose name holds such a character, read it with `SELECT *` or ask the person to rename it. For a text in a table-name position, write a file with its folder (`'./café.csv'`), or compare the text in a WHERE clause instead of a FROM list.
- **The guard says a function is not on the allowed list.** Rewrite the step with a function the skill already uses, or ask the person before adding a function to `FUNCTIONS_ALLOWED`; adding one means checking that it reads no file, runs no SQL held in text and reads no setting, and adding an example that uses it. If the name is not a function at all (`JOIN`, a table alias, a CTE name, a type after `::`), see the forms above that the guard accepts instead.
- **The guard refuses the query.** Read the reason. Do not rewrite the query to dodge a rule you do not understand; ask. A text literal that looks like a path (it starts with `/` or `~`, holds `..`, or ends in a data file extension) is checked as a path, so a separator written as `'/'` is refused; put a space on each side (`' / '`) or use another character. A `name:` text such as `ICD10CM:E11` is refused only in a FROM or JOIN position or when it has a slash or a data file extension after the colon.

## Related files

- [Reading and converting files](reading-and-converting.md)
- [SQL patterns and reading a plan](sql-patterns.md)

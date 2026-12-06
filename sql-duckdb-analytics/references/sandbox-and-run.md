# Sandbox and running a query

This page says how to run one query so it can read the named files, write the one output folder and nothing else, and do nothing outside the process. Three layers do that, and each one is named below with exactly what it holds: DuckDB's own security settings (the prelude), an operating-system write lock (`run_locked.py`) and a static check of the query text (`sql_guard.py`). The helper scripts only write the settings down correctly and start the lock.

## Why a sandbox

A SQL engine can read any file the account can read, write files, list folders, load extensions and read environment variables. A query written from a request, or copied from a message, should not get all of that. DuckDB can be told once, at the start, which folders and files it may touch, and then be told to refuse any later change to its settings. DuckDB does not separate reading from writing, though: a folder it may read, it may also write. That is why the input folders need the second layer.

## What enforces what

| Protection | Enforced by |
|---|---|
| Reads only inside the input folders (and the output folder in an export) | DuckDB: `allowed_directories`, `allowed_paths` and `enable_external_access = false` in the prelude |
| No file created, changed, replaced or deleted in an input folder | `run_locked.py` (the operating system refuses the write) and `sql_guard.py` (refuses the query). Not DuckDB: its allowed folders are writable |
| Writes only into the output folder, and none at all for a read-only query | `run_locked.py`, and DuckDB for every folder outside the allowed ones |
| No spill folder next to where DuckDB runs | the prelude's `SET temp_directory`: left alone, DuckDB would allow a `.tmp` folder in the folder it runs from |
| No later `SET` | `lock_configuration`; DuckDB also refuses, lock or not, to turn external access back on or to change the allowed folders once it is off |
| No `getenv`, no `ATTACH` or `read_text` outside the folders | DuckDB, with external access off |
| No extension loaded or installed by a query | `autoinstall_known_extensions` and `autoload_known_extensions` off, then locked |
| No `.shell`, `.output`, `.read` or other dot commands of the command-line tool | the prelude's last line, `.safe_mode` |

The rows for DuckDB, the lock and `.safe_mode` are what `sandbox_selftest.py` checks on the installed version (see below). In the skills repository, the `duckdb-sandbox` workflow runs that self-test on GitHub's runners, then removes each protection in turn and checks that the cases it guards then fail. All nine jobs passed on the merged code at 9cae5b5e (2026-12-04 UTC). The matrix tested DuckDB 1.5.6 and 2.0.1 on `ubuntu-latest`, with Landlock as the write lock, and on `macos-latest`, with `sandbox-exec`, through both the command-line tool and the Python package. Every command-line job held 15 of 15 cases. Every Python job held 13 of 15, and the other 2 do not apply there (`getenv` and the dot commands exist only in the command-line tool). Every removal of a protection made each of its cases fail. [DuckDB sandbox run 47252870557](https://github.com/BaranziniLab/biorouter-skills/actions/runs/47252870557)

What that run exercised of `sql_guard.py`: its refusals in the self-test's `input-write-guard` case (a `COPY` into the input folder, refused in read and in export mode) ran on the same runners as each DuckDB, and removing the guard made that case fail. With the write lock removed instead, the real DuckDB carried out that kind of `COPY` and replaced a file in the input folder, so the refusal stands in front of something DuckDB does. The guard's grammar coverage comes from DuckDB's documentation and keyword files. The unit tests use reserved and column-name keyword sets copied by hand from DuckDB 2.0.1 (8d78114e90a5). The syntax words were also reviewed against the 1.5.6 keyword file as text. The tests compare against the hand copies and do not query the DuckDB parser.

## The prelude

`scripts/make_prelude.py` prints a short SQL file. A read-only query names only its inputs; an export also names the output folder:

```
python3 scripts/make_prelude.py --read /data/in > prelude.sql
python3 scripts/make_prelude.py --read /data/in --write-dir /data/out > prelude-export.sql
```

Options: `--read` (a folder or one file, repeat it), `--write-dir` (one folder for results; leave it out for a read-only query), `--memory-limit` (default `4GB`), `--threads` (default 4), `--temp-dir` (a folder DuckDB may use to spill large sorts and joins), `--load excel` (see below) and `--client python` (for the Python package; the default is the command-line tool). Paths must be absolute, free of wildcards and control characters, and not the filesystem root, the home folder itself or a credential folder such as `.ssh`, `.aws` or `.gnupg`. The script refuses an output folder or a spill folder that sits inside an input folder, holds one, or is the folder of a single input file, and a spill folder that overlaps the output folder. A folder below a single input file's folder (`/data/in/results` with `--read /data/in/a.csv`) is accepted: the file sits beside that folder, not in it, so neither DuckDB's allowed folders nor the write lock let a query write the file.

What it writes, in this order, and why the order matters:

1. `LOAD excel;` only when asked. An extension has to be loaded before external access is switched off, and it has to be installed already (see below).
2. `SET memory_limit`, `SET threads` and `SET temp_directory`. Without `--temp-dir` the spill folder is `''`, which switches spilling off: an in-memory database would otherwise spill to `.tmp` in the folder DuckDB runs from, and switching external access off allows that folder. With `--temp-dir` DuckDB may read and write that folder, which is why it may not overlap an input or the output folder.
3. `SET allow_persistent_secrets = false;` so nothing is saved for later runs.
4. `SET autoinstall_known_extensions = false;` and `SET autoload_known_extensions = false;` so a query cannot pull in code.
5. `SET allowed_directories = [...]` for folders and `SET allowed_paths = [...]` for single files. These must come before the next line, because DuckDB refuses to change them once external access is off. Both are readable and writable to DuckDB. Measured on 1.5.6 and 2.0.1: with one file in `allowed_paths`, a query could not create a file next to it, read another file in its folder or read it through a wildcard, but `COPY ... TO` that same file with `(USE_TMP_FILE false)` replaced it in place. The write lock and the guard are what stop that.
6. `SET enable_external_access = false;` which, with the two lists above, limits reads and writes to those places and blocks everything else outside the process.
7. `SET lock_configuration = true;` which refuses any later `SET` of another setting. Nothing after this line can undo lines 2 to 6.
8. `.safe_mode`, for the command-line tool only. It switches off the tool's dot commands. It also tries to set lines 6 and 7 again, which the lock refuses, so every run prints, after a `-- Loading resources from` line naming the prelude, two `Failed to execute query "SET ..."` lines that say the configuration has been locked. They are expected: the run goes on and exits 0 (measured on 1.5.6 and 2.0.1).

Read the prelude before you run it. Check that the folders are the ones the person named.

## The run command

A read-only query, with the result written by the shell into the output folder:

```
python3 scripts/run_locked.py -- duckdb :memory: -init prelude.sql -csv -f query.sql > /data/out/result.csv
```

An export (one `COPY ... TO` into the output folder):

```
python3 scripts/run_locked.py --write-dir /data/out -- duckdb :memory: -init prelude-export.sql -csv -f export.sql
```

- `run_locked.py` starts the command under a write lock from the operating system: it may create, change, rename or delete files only inside `--write-dir` (and `--temp-dir`, if the prelude names one). With neither, nothing is writable. On Linux the lock is Landlock (Linux 5.13 or later, when the kernel has it switched on); on macOS it is the system's `sandbox-exec`. Windows is not supported (see below). It does not limit reads; the prelude does. Below Landlock ABI 3 (Linux before 6.2) the lock does not cover cutting a file short by name (`truncate`); DuckDB does that only through a file it has opened for writing, which the lock refuses, so a query cannot reach that gap. The shell opens `> /data/out/result.csv` before the lock starts, so the redirect still works. `python3 scripts/run_locked.py --check` says which lock this computer offers.
- `:memory:` means no database file is opened or created.
- `-init prelude.sql` runs your prelude at start. Naming a file here also stops the command-line tool from reading a startup file in the home folder. A failing line in the prelude stops the run before the query.
- `-f query.sql` runs the query file and exits. Do not use `-c` with SQL typed into the command, and do not pipe SQL in through a shell string.
- `-csv` (or `-json`) sets the output format; the shell redirect writes the file. A plain read-only query therefore needs no `COPY` at all.
- Do not rely on `-readonly` (or `read_only=True` in Python). It cannot open `:memory:` at all, and on a database file it still let `COPY ... TO` write a new file into an allowed input folder (measured on 1.5.6 and 2.0.1). A read-only connection keeps the database file unchanged, nothing more.
- Do not add `-safe`. It switches external access off and locks the configuration as soon as the database opens, before the prelude runs, so every `SET` in the prelude is refused and the run stops. The prelude's own `.safe_mode` line does the same job after the settings are in place.

Flag names have changed between DuckDB releases. Run `duckdb -help` once in the installed version and `duckdb -version`, then run the self-test below before you rely on the command.

Check an export with the guard in export mode first (one `COPY (SELECT ...) TO 'file' (FORMAT ...)`):

```
python3 scripts/sql_guard.py export.sql --mode export --allow-dir /data/in --out-dir /data/out
```

Name a new file. If the target exists, ask the person before replacing it.

If you use the Python `duckdb` package instead of the command-line tool, build the prelude with `--client python`, open `duckdb.connect(':memory:')`, run each statement of the prelude with `execute`, stop at the first error, then run the query and fetch only a bounded number of rows. Start that script under the lock, for example `python3 scripts/run_locked.py -- python3 my_query.py`. The same settings and the same lock apply; the Python package has no dot commands and no `getenv`.

**Windows is not supported.** `sql_guard.py` reads only a path that starts with `/` as absolute and refuses a drive path such as `C:\data` as a `name:` prefix, so on Windows it would refuse every query; it says so and stops. `run_locked.py` and `sandbox_selftest.py` refuse to start there, with or without `--without-os-lock`. This holds until the guard accepts drive paths. Use Linux or macOS.

**A Linux kernel without Landlock** (older than 5.13, or with Landlock switched off): `run_locked.py` refuses to run, and `python3 scripts/run_locked.py --check` says no lock is available. Only there, `--without-os-lock` runs the command anyway; on any other system, or on a kernel that has Landlock, the option is refused. With it, nothing at run time keeps a query out of an input folder, because DuckDB may write every folder it may read. What protects the input files then is `sql_guard.py` refusing such a query before it runs, and only for a query file you checked with it. DuckDB's own settings still keep every read and write inside the folders the prelude names. Tell the person before you go on that way.

## Check the sandbox once

```
python3 scripts/sandbox_selftest.py [--duckdb /path/to/duckdb]
python3 scripts/sandbox_selftest.py --python
```

It makes a temporary input folder, output folder and outside folders with invented values, builds the preludes, runs the commands above through `run_locked.py` and prints one line per protection, with the layer that holds it: a read inside the input folder works (the control), a read outside is refused, a folder that only shares the input folder's name prefix (`in_evil` beside `in`) is refused, a link that points outside is refused, `read_text` outside is refused, the default `.tmp` spill folder is neither readable nor writable, `ATTACH` outside is refused, `getenv` is refused, a later `SET` of another setting is refused, a later `SET` of the access settings cannot reach the outside folder, a query cannot create or replace a file in the input folder, the guard refuses a `COPY` into the input folder in both modes, `.shell` and `.output` are refused, an export into the output folder lands there and an export outside is refused. It exits 1 if a line fails, and 2 if DuckDB could not be run, the control read failed, or it does not run on this system (Windows, or `--without-os-lock` where that option does not apply). Run it once per DuckDB version. If a line fails, do not use the sandbox for real files; tell the person which line failed and check the flags against `duckdb -help`. On a Linux kernel without Landlock, `--without-os-lock` runs the self-test with no write lock, and the input-folder line then reports what DuckDB alone did instead of failing; everywhere else the self-test refuses that option.

## What the guard can and cannot see

`sql_guard.py` is a static check. It reads the text of the query and runs nothing. It was written from DuckDB's documented grammar and lexer (the keyword lists and the tokenizer of DuckDB 1.5 and 2.0), and that coverage was not compared token by token with DuckDB's own parser. What a real DuckDB run has shown of it is the self-test's `input-write-guard` case (see [What enforces what](#what-enforces-what)). The barriers are the DuckDB settings the prelude applies (allowed folders, external access off, extensions not loaded, configuration locked) and the write lock, and the self-test above is what shows they hold on the installed version. Treat the guard as a first filter in front of them, and as the only layer that keeps a query out of an input folder on a Linux kernel without Landlock.

Its options: `--allow-dir` names an existing input folder (repeat it), `--out-dir` the existing output folder for `--mode export`. Both must be absolute folders. There is no option for a single input file: a file given to `--allow-dir` is refused, so the guard fails closed. Put such a file in a folder of its own and name that folder, here and in the prelude.

What it checks:

- **One read-only statement.** It must start with `SELECT`, `WITH`, `FROM`, `VALUES`, `DESCRIBE` (or `DESC`), `SUMMARIZE`, `SHOW` or `EXPLAIN`. Words that change state, load code or run other SQL (`INTO`, `COPY` outside export mode, `ATTACH`, `INSTALL`, `LOAD`, `SET`, `PRAGMA`, `CALL`, `CREATE`, `INSERT`, `query`, `query_table`, `json_execute_serialized_sql`, `getenv` and the like) are refused anywhere in the text. `SELECT INTO` can create a table in SQL dialects that support it. `EXPLAIN ANALYZE` executes the query for timing and row counts, and the same read checks apply to the whole statement. The guard refuses `WITH RECURSIVE` because it cannot verify termination from the query text.
- **Inspection targets.** `DESCRIBE` (or `DESC`), `SUMMARIZE` and `SHOW` accept a quoted absolute path inside an input folder, a call to one of the four allowed file readers, or a checked query that starts with `SELECT`, `FROM`, `WITH` or `VALUES`. The query may be parenthesized. The same rules apply after `EXPLAIN` or `EXPLAIN ANALYZE` and within a subquery. Catalog listings, setting names and table names are refused, including quoted table names. The refusal omits the target.
- **Every function call is on a short allowed list.** The list is `FUNCTIONS_ALLOWED` in `sql_guard.py`: the four file readers (`read_csv`, `read_parquet`, `read_json`, `read_xlsx`), the aggregates, window functions and scalar functions the examples in this skill use, and `unnest` and `columns`. A test in `test_sql_guard.py` lists it and checks that every entry is called in a fenced SQL example in `SKILL.md` or `references/`. Any other name followed by `(` is refused, with the name in the reason, wherever it sits: a select list, a WHERE clause, after `FROM`, `JOIN`, a comma or `LATERAL`. The name is judged however it is written: in any case, in double quotes, with a `--` comment, a line break or spaces before the `(`. A call with a schema, catalog or value in front of it (`main.count(*)`, `x.upper()`) is refused. A `(` counts as syntax, not a call, only after one of the keywords in `GRAMMAR_BEFORE_PAREN` in `sql_guard.py` (such as `AS`, `IN`, `EXISTS`, `FROM` or `VALUES`; each is listed as a reserved or column-name keyword in DuckDB's keyword files for 1.5.6 and 2.0.1, which were read as text and not compared with DuckDB's own parser), after a name that follows `AS` (`FROM t AS u(x)`, `CAST(x AS DECIMAL(10, 2))`), after `OVER` or `FILTER` that follow a call, after `GROUP BY`, `ORDER BY` or `PARTITION BY`, or after `EXCLUDE` and `REPLACE` that follow `SELECT *`.
- **Catalog, settings, secret and extension names are refused wherever they appear**, called or not, alone or as part of a qualified name, and however they are written: as a plain word, in double quotes, or as text in single quotes or dollar quotes, because DuckDB reads a text in a FROM, JOIN or DESCRIBE position as a table name (`FROM 'duckdb_secrets'`, `DESCRIBE 'information_schema.tables'`). A quoted name or text is judged part by part between dots, in any case and with spaces trimmed. A double-quoted name that holds a character outside ASCII is refused unless it reads as a file path, because names are matched after upper-casing and how DuckDB folds such a character (a Kelvin sign for `k`, for example) was not checked; a quoted path with such a character keeps the path rules below. For the same reason, a text in single or dollar quotes that holds a character outside ASCII and does not read as a file path is refused where DuckDB could read it as a table name: right after `FROM`, `JOIN`, `LATERAL`, `ONLY`, `TABLE`, `DESCRIBE`, `DESC`, `SUMMARIZE`, `SHOW`, `PIVOT` or `UNPIVOT`, also through opening parentheses (`FROM ('x')`); next to a dot; and anywhere in a FROM list except right after an operator (`=`, `<`, `||` and the like), a `[` or `{`, or one of `AND`, `OR`, `NOT`, `IN`, `IS`, `LIKE`, `ILIKE`, `BETWEEN`, `WHEN`, `THEN`, `ELSE` and `AS`. A FROM list runs from `FROM` to the next `SELECT`, `WHERE`, `GROUP`, `HAVING`, `QUALIFY`, `WINDOW`, `ORDER`, `LIMIT`, `OFFSET`, `UNION`, `EXCEPT` or `INTERSECT` at the same bracket level (each a reserved keyword in DuckDB's keyword files for 1.5.6 and 2.0.1, so none can be a table alias); the `FROM` of `IS DISTINCT FROM` is a comparison and starts none. Such a text stays data everywhere else (`WHERE city = 'Zürich'`, `ON t.city = 'Zürich'`, a select list, a function's arguments). The names are any name starting `duckdb_`, `pragma_`, `pg_` or `sqlite_`, and `information_schema`, `current_setting`, `load_extension`, `getvariable` and `which_secret`. This includes a column or table whose own name starts with one of those prefixes (read it with `SELECT *` instead, or ask the person to rename it), a text value such as `'pg_x'` in a WHERE clause, and a file named like one of them when it is written alone (`'duckdb_export.csv'`; write it with its absolute path, `'/data/in/duckdb_export.csv'`). A refused text is not repeated in the reason.
- **The text is read the way DuckDB's lexer reads it.** A `--` comment ends at a line feed or a carriage return. Block comments are refused: a `/*` anywhere outside a string or a quoted name, even inside a `--` comment, stops the query, because where a block comment ends depends on whether the parser counts nested `/* */` pairs, which the guard cannot confirm. Write `--` comments instead. Two strings in a row are refused, because DuckDB joins them into one. A backtick outside a string, a Unicode escape name (`U&"..."`), an escape string (`E'...'`, `U&'...'`) and a number glued to a letter or a dot (`1abc`, `1.upper()`) are refused. Control characters are refused anywhere, even inside a string. Parentheses must balance.
- **Paths.** Every quoted text that looks like a path, in single or double quotes, must be absolute and resolve inside an input folder. A text looks like a path when it starts with `/`, `~`, `./` or `../`, holds `..`, ends in a data file extension, or holds a wildcard together with a `/` or a `.`. A relative one is refused wherever it sits, in a reader, after `FROM`, in a FROM list or in a select list, because DuckDB reads it against the folder DuckDB runs from, which the guard cannot see. URLs, a `name:` prefix in a path (`file:`, `a:/x`, `C:\x`), `~` paths and `..` in any path (also as `%2e%2e`, or padded with spaces or tabs) are refused. A file reader's first argument must be exactly one quoted path or one bracketed list of quoted paths (`['/data/in/a.csv', '/data/in/b.csv']`) with nothing joined, sliced or cast onto it, and every later argument must be a named option (`header = true` or `header := true`). A list followed by anything else (`['/data/in/a.csv'] || [...]`, `['/data/in/a.csv'][1:]`, `['/data/in/a.csv']::VARCHAR[]`), any other first argument and a second positional argument are refused, because DuckDB would build those paths while the query runs and the guard refuses such a path rather than judging it. A wildcard path is walked: at each wildcard the folder it searches, and every entry it lists, must resolve inside an input folder with symlinks followed as DuckDB follows them, so a link inside an input folder cannot lead a later wildcard out. A wildcard that climbs with `..`, a bracket class holding `.` and a recursive `**` are refused. A `name:` prefix is judged as a path only in a FROM or JOIN position, or when what follows it looks like a path (a slash or a data file extension), so a code such as `ICD10CM:E11.9` in a WHERE clause is accepted.
- **Exports** (`--mode export`) must be exactly one `COPY (read statement) TO 'file'` with a short list of format options, and the file must be written as an absolute path in the output folder, outside every input folder.

What it refuses that DuckDB would run, because the text alone cannot tell it from a call, a path built while the query runs or a catalog name, or cannot tell for certain how DuckDB reads it:

- A block comment: write `-- note`, not `/* note */`.
- A double-quoted name with a character outside ASCII that is not a file path (`"café"`): read the column with `SELECT *`, or ask the person to rename it.
- A text with a character outside ASCII in a table-name position (`FROM a, 'café'`, `EXTRACT(year FROM 'é')`, or a value in a FROM list after a word not listed above, such as `ON t.city SIMILAR TO 'Zür%'`): name a file with its absolute path (`'/data/in/café.csv'`), and move such a comparison into WHERE.
- A table alias that names columns without `AS`: write `FROM t AS u(x)`, not `FROM t u(x)`.
- Inspection by table or setting name, such as `DESCRIBE t` or `SHOW threads`, and catalog listings such as `SHOW TABLES` or `DESCRIBE ALL`. For input columns, write `DESCRIBE SELECT * FROM '/data/in/file.csv'`.
- The `INTO NAME ... VALUE ...` clause of DuckDB's `UNPIVOT` shortcut. Write `FROM t UNPIVOT (value FOR name IN (a, b))`.
- A column list on a CTE name, such as `WITH t(a) AS (SELECT 1)`. Name the columns inside the CTE with `WITH t AS (SELECT 1 AS a)`.
- `JOIN (subquery)`: put the subquery in a CTE and join the CTE by name.
- A type with arguments after `::`: write `CAST(x AS DECIMAL(10, 2))`, not `x::DECIMAL(10, 2)`.
- `range`, `generate_series` and every other function no example here uses.
- A reader whose list of paths is joined, sliced or cast (`read_csv(['/data/in/a.csv'] || ['/data/in/b.csv'])`): write one list, `read_csv(['/data/in/a.csv', '/data/in/b.csv'])`.
- A relative path (`'visits.csv'`, `'./visits.csv'`, `'*.csv'`): write the absolute path. This also applies to a text that only looks like a path, such as `'a /* b */ c'` or `'notes.csv'` in a select list.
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
- **"Operation not permitted" or "Permission denied" on a write.** The write lock refused it: the query tried to write outside the output folder, or a read-only query tried to write at all. Do not drop the lock; write the export into the output folder named with `--write-dir`.
- **The guard says a relative path is not allowed.** Write the absolute path. `--allow-dir` and `--out-dir` must be absolute existing folders too.
- **`run_locked.py` says no write lock is available.** See "Where no lock is available" above, and ask the person before running without it.
- **"Cannot change configuration option ... the configuration has been locked."** The lock works. Put the setting in the prelude, not the query, and tell the person if you needed a wider setting. Two such lines on stderr at the start of every command-line run come from the prelude's `.safe_mode` and are expected.
- **Out of memory.** Lower the work, not the lock: select fewer columns, filter earlier, aggregate before joining, or raise `--memory-limit` if the machine has room. Spilling to disk is off unless you name a spill folder: add `--temp-dir` to the prelude and the same `--temp-dir` to `run_locked.py`, a folder apart from the inputs and the output folder.
- **A function is unknown or an extension is missing.** Do not load it from the query. Tell the person what it is and let them decide.
- **The guard says a reader takes only named options after its path, or must be given one quoted path.** Write every file as its own quoted absolute path inside one bracketed list (`read_csv(['/data/in/a.csv', '/data/in/b.csv'], header = true)`) or use one wildcard path, and pass every other setting by name.
- **The guard refuses a block comment or a quoted name or text with a character outside ASCII.** Rewrite each `/* ... */` as a `--` comment. For a column whose name holds such a character, read it with `SELECT *` or ask the person to rename it. For a text in a table-name position, write a file with its absolute path (`'/data/in/café.csv'`), or compare the text in a WHERE clause instead of a FROM list.
- **The guard says a function is not on the allowed list.** Rewrite the step with a function the skill already uses, or ask the person before adding a function to `FUNCTIONS_ALLOWED`; adding one means checking that it reads no file, runs no SQL held in text and reads no setting, and adding an example that uses it. If the name is not a function at all (`JOIN`, a table alias, a CTE name, a type after `::`), see the forms above that the guard accepts instead.
- **The guard refuses the query.** Read the reason. Do not rewrite the query to dodge a rule you do not understand; ask. A text literal that looks like a path (see Paths above) is checked as a path, so a separator written as `'/'` is refused and a relative one is refused as relative; put a space on each side (`' / '`) or use another character. A `name:` text such as `ICD10CM:E11` is refused only in a FROM or JOIN position or when it has a slash or a data file extension after the colon.

## Related files

- [Reading and converting files](reading-and-converting.md)
- [SQL patterns and reading a plan](sql-patterns.md)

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

Flag names have changed between DuckDB releases. Run `duckdb -help` once in the installed version and `duckdb -version`, and adjust to what it lists. The settings and this command were written from DuckDB's published security settings and were not run against a live DuckDB when this skill was written, so run the self-test below before you rely on them. If the installed version has a safe mode flag for the command-line tool, add it as well, since it switches off the tool's own dot commands.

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

`sql_guard.py` reads the text of the query. It checks every quoted path (single or double quotes), refuses URLs and any `name:` prefix in a path (`file:`, `a:/x`, `C:\x`), `~` paths, escape strings (`E'...'`, `U&'...'`) and any file-reading function (`read_csv`, `read_parquet`, `glob` and the like) whose path is not a plain quoted string. A path that the query would build while it runs is therefore refused rather than judged. It refuses `..` in any path, including spelled as `%2e%2e` or padded with spaces or tabs, wildcard paths that climb with `..` or a bracket class holding `.`, and a recursive `**`. It refuses control characters anywhere (even inside a string), database-connection functions such as `postgres_query`, functions that run SQL held in a string (`query`, `query_table`, `json_execute_serialized_sql`, `json_deserialize_sql`), and the catalog and settings functions whose names start `duckdb_` or `pragma_`. A table function called after `FROM`, `JOIN` or a comma in a FROM list must be a file reader or one of `range`, `generate_series` or `unnest`; any other is refused, because a denylist cannot name every table function a DuckDB version ships. It checks the path given to a file reader even when it has no file extension. A wildcard path is walked: at each wildcard the folder it searches must resolve inside an input folder, and so must every entry it lists, with symlinks followed as DuckDB follows them, so a link inside an input folder cannot lead a later wildcard out. This is a fail-closed check: it lists every entry of a folder, not only the names the pattern matches, so a link to a folder outside can refuse a pattern that would not have reached it. A `name:` prefix is judged as a path only in a FROM or JOIN position, or when what follows it looks like a path (a slash or a data file extension), so a code such as `ICD10CM:E11.9` in a WHERE clause is accepted. A query that lists `FROM` tables after a comma, with a `name:` text and no slash or extension, is not judged; the sandbox is the lock for that. A bare table name after a comma is not a path and is not judged; a function after a comma is judged by the table-function allowlist. Treat the guard as a first filter; the sandbox settings are what stop a read outside the folders.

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
- **The guard refuses the query.** Read the reason. Do not rewrite the query to dodge a rule you do not understand; ask. A text literal that looks like a path (it starts with `/` or `~`, holds `..`, or ends in a data file extension) is checked as a path, so a separator written as `'/'` is refused; write it as `chr(47)`. A `name:` text such as `ICD10CM:E11` is refused only in a FROM or JOIN position or when it has a slash or a data file extension after the colon.

## Related files

- [Reading and converting files](reading-and-converting.md)
- [SQL patterns and reading a plan](sql-patterns.md)

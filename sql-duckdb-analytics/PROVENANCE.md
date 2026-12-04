# Provenance and credits: SQL and DuckDB Analytics

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from duckdb-skills (read-file, query, convert-file) by Stichting DuckDB Foundation (MIT) and 1 more.

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [duckdb-skills (read-file, query, convert-file)](https://github.com/duckdb/duckdb-skills): `duckdb/duckdb-skills`, `skills/read-file, skills/query, skills/convert-file` | commit `7feda8e01e22`, taken 2026-12-02 | MIT; Copyright 2018-2025 Stichting DuckDB Foundation | Stichting DuckDB Foundation; people: Carlo Piovesan, guillesd | text: skills/read-file, skills/query and skills/convert-file at 7feda8e: the read-the-shape-first routine, the size check before printing, the Friendly SQL shortcut list, the allowed-folder and locked-configuration settings and the format conversion table, rewritten in new wording for local files only as this item's SKILL.md and references, with no upstream SKILL.md copied | `SKILL.md`, `references/reading-and-converting.md`, `references/sandbox-and-run.md`, `references/sql-patterns.md` |  |
| [sql-queries and write-query](https://github.com/anthropics/knowledge-work-plugins): `anthropics/knowledge-work-plugins`, `data/skills/sql-queries, data/skills/write-query` | commit `5e504ae11498`, taken 2026-12-02 | Apache-2.0; no copyright line: the licence file (data/LICENSE) keeps the unfilled Apache template line and names no copyright holder, so no copyright line exists to carry; the plugin names Anthropic as its author and credit goes to Anthropic PBC; Matt Piccolella wrote the commits that added both skill files, as the history publishes the name | Anthropic PBC; people: Matt Piccolella | text: data/skills/sql-queries and data/skills/write-query at 5e504ae: the request breakdown, one CTE per step, filter early, the window-function and conditional-count patterns and the dialect difference list, rewritten in new wording for DuckDB over local files and for T-SQL users as references/sql-patterns.md and references/tsql-notes-omop-cdw.md | `SKILL.md`, `references/sql-patterns.md`, `references/tsql-notes-omop-cdw.md` |  |

Changes for Biorouter: The upstream DuckDB and SQL-writing skills rewritten in new wording for local files only: remote files, cloud secrets, extension installs at run time, the saved state file, the file-type macro, shell-string SQL and the plugin's own commands were not taken, and no upstream SKILL.md is copied. Added: SQL passed by file and never by command line, a sandbox prelude writer that allows named folders, switches spilling off unless a separate spill folder is named, turns external access off, locks the configuration and switches off the command-line tool's dot commands (scripts/make_prelude.py), an operating-system write lock that keeps every folder except the output folder read-only (scripts/run_locked.py, Landlock on Linux and sandbox-exec on macOS), a self-test that checks each protection on the installed DuckDB (scripts/sandbox_selftest.py), a read-only statement guard that refuses relative paths and has an export mode limited to one output folder (scripts/sql_guard.py), a results rule for files with patient rows, and original T-SQL notes for OMOP and CDW exports. Made by the Baranzini Lab (Wanjun Gu, UCSF): the four scripts and references/tsql-notes-omop-cdw.md.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

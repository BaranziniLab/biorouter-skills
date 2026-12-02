#!/usr/bin/env python3
"""Aggregate-only SQL for profiling one table through a read-only database extension.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF). The list of
profiling checks follows the explore-data skill of anthropics/knowledge-work-plugins
(Apache-2.0); the code is new.

Two commands.

  plan    Reads a schema listing you exported (a CSV with columns schema, table,
          column and data_type, from information_schema or the extension's schema
          tool) and writes the SQL for a count-only profile of one table. Every
          table and column name is looked up in the listing and used only if it is
          there; names are quoted in the dialect's own way; no value from the
          data is ever put into a statement. The statements return counts only:
          no value, no group label, no extremum.
  check   Reads one SQL statement from a file and refuses it unless it is a single
          SELECT or WITH statement with none of the words that write, run code or
          reach outside the database. It is a second lock beside the read-only
          database role, never a replacement for it.

This tool never connects to a database and never runs SQL. The statements are for
the read-only extension you were given (ucsfomopagent or cdwagent, or an
application's DataSQL once the application holds the data grant).
"""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path
from typing import Any

from _common import (
    CliError,
    bounded_integer,
    checked_input_file,
    emit_json,
    run_cli,
)
from _screens import MIN_CELL, column_role, is_sensitive_role

MAX_LISTING_ROWS = 200_000
MAX_NAME_CHARS = 128
DEFAULT_ROW_LIMIT = 100_000
MAX_ROW_LIMIT = 10_000_000
MAX_COLUMNS_PER_PLAN = 60
NUMERIC_TYPES = frozenset(
    "int integer bigint smallint tinyint decimal numeric float real money smallmoney number double".split()
)
DATE_TYPES = frozenset("date datetime datetime2 smalldatetime timestamp timestamptz".split())
SENTINEL_LIST = "-9999, -999, -99, -9, -1, 99, 999, 9999, 99999, 999999"
BIRTH_OR_DEATH = ("birth", "dob", "death", "deceased")

FORBIDDEN_WORDS = frozenset(
    """INTO EXEC EXECUTE OPENROWSET OPENQUERY OPENDATASOURCE OPENXML INSERT UPDATE DELETE MERGE DROP CREATE
    ALTER TRUNCATE GRANT REVOKE DENY BACKUP RESTORE SHUTDOWN KILL DBCC BULK WAITFOR USE DECLARE SET GO PRINT
    RAISERROR THROW COPY CALL DO LOAD INSTALL ATTACH DETACH PRAGMA VACUUM ANALYZE REINDEX LOCK COMMIT
    ROLLBACK BEGIN TRANSACTION IMPORT EXPORT READFILE WRITEFILE SQL_LOGINS SYSLOGINS SYSXLOGINS""".split()
)
FORBIDDEN_PREFIXES = ("XP_", "SP_", "FN_", "READ_", "PG_READ", "LO_", "DBLINK", "COPY_")
ESCAPE_STRING = re.compile(r"(?<![A-Za-z0-9_$])[EeUu]&?'")
DOLLAR_QUOTE = re.compile(r"\$[A-Za-z_0-9]*\$")
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")


def quote(name: str, dialect: str) -> str:
    if dialect == "sqlserver":
        return "[" + name.replace("]", "]]") + "]"
    return '"' + name.replace('"', '""') + '"'


def literal(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def tokenize(sql: str) -> tuple[str, list[str]]:
    """Return the statement with quoted parts replaced, and the problems met on the way."""

    problems: list[str] = []
    out: list[str] = []
    i, n = 0, len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'" or ch == '"' or ch == "[":
            close = {"'": "'", '"': '"', "[": "]"}[ch]
            j = i + 1
            while True:
                if j >= n:
                    problems.append("an unterminated quoted text or name")
                    return "".join(out), problems
                if sql[j] == close:
                    if j + 1 < n and sql[j + 1] == close:
                        j += 2
                        continue
                    break
                j += 1
            out.append("'S'" if ch == "'" else "ID")
            i = j + 1
            continue
        if sql.startswith("--", i) or sql.startswith("/*", i):
            problems.append("comments are not accepted")
            return "".join(out), problems
        out.append(ch)
        i += 1
    return "".join(out), problems


def check_sql(sql: str, *, allow_parameters: bool = False) -> list[str]:
    """Problems that make a statement unfit for the read-only route; an empty list means none found."""

    if not sql.strip():
        return ["the statement is empty"]
    if "\x00" in sql:
        return ["the statement holds a NUL byte"]
    # Fail closed on quoting forms this tokenizer does not model. A backslash can
    # end a string early in some dialects (Postgres E'...', MySQL) and dollar
    # quotes hide text entirely, so either could hide a second statement.
    if "\\" in sql:
        return ["backslashes are not accepted (escape strings are not modelled)"]
    if ESCAPE_STRING.search(sql):
        return ["escape strings (E'...') are not accepted"]
    if DOLLAR_QUOTE.search(sql):
        return ["dollar-quoted text is not accepted"]
    code, problems = tokenize(sql)
    if problems:
        return problems
    body = code.strip()
    if body.endswith(";"):
        body = body[:-1].rstrip()
    if ";" in body:
        problems.append("more than one statement")
    if "#" in body:
        problems.append("temporary tables are not accepted")
    if "@" in body and not allow_parameters:
        problems.append("variables are not accepted")
    if "@@" in body:
        problems.append("system variables are not accepted")
    if ".." in body.replace("...", ""):
        problems.append("an empty name part (a default-schema shortcut) is not accepted")
    if re.search(r"(?:\bID|\b[A-Za-z_][A-Za-z0-9_$]*)(?:\s*\.\s*(?:ID|[A-Za-z_][A-Za-z0-9_$]*)){3,}", body):
        problems.append("a name of four or more parts (a linked server) is not accepted")
    words = WORD.findall(body)
    if not words or words[0].upper() not in {"SELECT", "WITH"}:
        problems.append("the statement must start with SELECT or WITH")
    for word in words:
        upper = word.upper()
        if upper in FORBIDDEN_WORDS:
            problems.append(f"the word {upper} is not accepted")
        elif upper.startswith(FORBIDDEN_PREFIXES):
            problems.append(f"names starting with {upper.split('_')[0]}_ are not accepted")
    return sorted(set(problems))


def read_listing(path: Path) -> dict[tuple[str, str], dict[str, str]]:
    tables: dict[tuple[str, str], dict[str, str]] = {}
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle, strict=True)
            fields = {name.strip().casefold(): name for name in reader.fieldnames or []}
            aliases = {
                "schema": ("schema", "table_schema"),
                "table": ("table", "table_name"),
                "column": ("column", "column_name"),
                "data_type": ("data_type", "type"),
            }
            picked = {}
            for want, options in aliases.items():
                found = [fields[o] for o in options if o in fields]
                if not found:
                    raise CliError(f"the listing has no {want} column")
                picked[want] = found[0]
            for count, row in enumerate(reader):
                if count >= MAX_LISTING_ROWS:
                    raise CliError("the listing has more rows than this tool reads")
                values = {k: (row.get(v) or "") for k, v in picked.items()}
                for key in ("schema", "table", "column"):
                    name = values[key]
                    if not name or len(name) > MAX_NAME_CHARS or not name.isprintable():
                        raise CliError("a listing name is empty, too long or has an unprintable character")
                tables.setdefault((values["schema"], values["table"]), {})[values["column"]] = values["data_type"].strip().casefold()
    except (OSError, UnicodeError, csv.Error) as exc:
        raise CliError("the listing could not be read as UTF-8 CSV") from exc
    return tables


def build_plan(
    listing: dict[tuple[str, str], dict[str, str]],
    *,
    schema: str,
    table: str,
    columns: list[str],
    dates: list[str],
    dialect: str,
    row_limit: int,
) -> dict[str, Any]:
    if (schema, table) not in listing:
        raise CliError("the schema and table are not in the listing; nothing is guessed or fuzzily matched")
    known = listing[(schema, table)]
    wanted = list(dict.fromkeys(columns + dates))
    if not wanted:
        raise CliError("name at least one --column")
    if len(wanted) > MAX_COLUMNS_PER_PLAN:
        raise CliError(f"at most {MAX_COLUMNS_PER_PLAN} columns per plan; profile the rest in a second plan")
    for name in wanted:
        if name not in known:
            raise CliError("a named column is not in the listing for that table")
    for name in dates:
        base_type = known[name].split("(")[0].strip()
        if base_type not in DATE_TYPES:
            raise CliError("a --date-column is not a date or time type in the listing")
        if any(word in name.casefold() for word in BIRTH_OR_DEATH):
            raise CliError("a birth or death date column gets no year range from this route")
    qt = f"{quote(schema, dialect)}.{quote(table, dialect)}"
    cols = [quote(name, dialect) for name in wanted]
    if dialect == "sqlserver":
        sample = f"(SELECT TOP ({row_limit}) {', '.join(cols)} FROM {qt}) AS sample_rows"
        meta = (
            "SELECT SUM(ps.row_count) AS approximate_rows FROM sys.dm_db_partition_stats AS ps "
            f"WHERE ps.object_id = OBJECT_ID(N{literal(qt)}) AND ps.index_id IN (0, 1)"
        )
    else:
        sample = f"(SELECT {', '.join(cols)} FROM {qt} LIMIT {row_limit}) AS sample_rows"
        meta = (
            "SELECT c.reltuples::bigint AS approximate_rows FROM pg_class AS c "
            "JOIN pg_namespace AS n ON n.oid = c.relnamespace "
            f"WHERE n.nspname = {literal(schema)} AND c.relname = {literal(table)}"
        )
    statements: list[dict[str, str]] = [
        {"id": "approximate_row_count", "purpose": "row count from the database's own statistics; no table scan", "sql": meta}
    ]
    aliases: dict[str, str] = {}
    parts = ["COUNT(*) AS rows_in_scope"]
    for index, name in enumerate(wanted, start=1):
        alias = f"c{index}"
        aliases[alias] = name
        parts.append(f"COUNT({quote(name, dialect)}) AS {alias}_non_null")
        parts.append(f"COUNT(DISTINCT {quote(name, dialect)}) AS {alias}_distinct")
        base_type = known[name].split("(")[0].strip()
        if base_type in NUMERIC_TYPES:
            parts.append(f"SUM(CASE WHEN {quote(name, dialect)} < 0 THEN 1 ELSE 0 END) AS {alias}_negative")
            parts.append(
                f"SUM(CASE WHEN {quote(name, dialect)} IN ({SENTINEL_LIST}) THEN 1 ELSE 0 END) AS {alias}_placeholder_codes"
            )
    statements.append(
        {
            "id": "completeness_and_cardinality",
            "purpose": "non-null and distinct counts per column, and negative and placeholder-code counts for numeric columns",
            "sql": f"SELECT {', '.join(parts)} FROM {sample}",
        }
    )
    for name in dates:
        q = quote(name, dialect)
        year = f"YEAR({q})" if dialect == "sqlserver" else f"EXTRACT(YEAR FROM {q})"
        statements.append(
            {
                "id": f"year_coverage_of_{next(a for a, v in aliases.items() if v == name)}",
                "purpose": "first and last year and how many years hold a row; no per-year counts",
                "sql": (
                    f"SELECT MIN({year}) AS first_year, MAX({year}) AS last_year, COUNT(DISTINCT {year}) AS years_present "
                    f"FROM {sample} WHERE {q} IS NOT NULL"
                ),
            }
        )
    for statement in statements:
        found = check_sql(statement["sql"])
        if found:
            raise CliError("an internally built statement failed its own check: " + "; ".join(found))
        statement["checked_read_only"] = "yes"
    notes = [
        f"Every statement reads at most {row_limit} rows. A row limit with no ordering takes an arbitrary prefix, not a random sample.",
        "SQL Server TABLESAMPLE samples pages and is biased on clustered data; this plan does not use it.",
        "Counts of 1 to 10 are hidden when you report them, and one more cell beside them.",
        "Ask the person before running a statement against a table that is large, and before starting a durable query job.",
        "No value, group label, extremum, most common value or example is requested by any statement.",
    ]
    roles = {}
    for alias, name in aliases.items():
        role = column_role(name, inferred_kind="text", distinct_ratio=None)
        roles[alias] = "sensitive" if is_sensitive_role(role) else role
    return {
        "dialect": dialect,
        "table_in_listing": True,
        "row_limit": row_limit,
        "columns": aliases,
        "roles_from_name_only": roles,
        "statements": statements,
        "cell_floor": MIN_CELL,
        "notes": notes,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Aggregate-only SQL planning and a read-only SQL check. Connects to nothing.")
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan", help="write count-only profiling SQL for one listed table")
    plan.add_argument("listing", help="CSV listing with schema, table, column and data_type, inside --root")
    plan.add_argument("--root", default=".")
    plan.add_argument("--schema", required=True)
    plan.add_argument("--table", required=True)
    plan.add_argument("--column", action="append", default=[], help="a column to profile; repeat")
    plan.add_argument("--date-column", action="append", default=[], help="a date column to give a year range; repeat")
    plan.add_argument("--dialect", choices=("sqlserver", "postgres"), default="sqlserver", help="postgres also fits DuckDB")
    plan.add_argument("--row-limit", type=int, default=DEFAULT_ROW_LIMIT)
    plan.add_argument("--output")
    plan.add_argument("--force", action="store_true")
    check = sub.add_parser("check", help="refuse a statement that is not a single read-only SELECT or WITH")
    check.add_argument("statement_file", help="file holding one statement, inside --root")
    check.add_argument("--root", default=".")
    check.add_argument("--allow-parameters", action="store_true", help="accept @name placeholders bound by the tool")
    check.add_argument("--output")
    check.add_argument("--force", action="store_true")
    return parser


def _main() -> None:
    args = build_parser().parse_args()
    if args.command == "plan":
        path = checked_input_file(args.listing, root=args.root, suffixes={".csv"}, max_bytes=64 * 1024 * 1024)
        limit = bounded_integer(args.row_limit, name="row limit", minimum=1, maximum=MAX_ROW_LIMIT)
        plan = build_plan(
            read_listing(path),
            schema=args.schema,
            table=args.table,
            columns=args.column,
            dates=args.date_column,
            dialect=args.dialect,
            row_limit=limit,
        )
        emit_json({"schema_version": "1.1", "plan": plan}, output=args.output, root=args.root, force=args.force)
        return
    path = checked_input_file(args.statement_file, root=args.root, suffixes={".sql", ".txt"}, max_bytes=1024 * 1024)
    try:
        sql = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise CliError("the statement could not be read as UTF-8") from exc
    problems = check_sql(sql, allow_parameters=args.allow_parameters)
    emit_json(
        {"schema_version": "1.1", "check": {"accepted": not problems, "problems": problems, "second_lock_only": True}},
        output=args.output,
        root=args.root,
        force=args.force,
    )
    if problems:
        raise CliError("the statement was refused: " + "; ".join(problems))


def main() -> int:
    return run_cli(_main)


if __name__ == "__main__":
    raise SystemExit(main())

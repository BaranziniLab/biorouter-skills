#!/usr/bin/env python3
"""Check that one SQL file holds a single read-only DuckDB statement.

This is a quick tripwire that runs before DuckDB does. It is NOT the lock: the
lock is the sandbox prelude (allowed folders, external access off, locked
configuration) and the write lock (run_locked.py). The guard is a static check
of the query text, written from DuckDB's published grammar and lexer; that
grammar coverage was not compared token by token with DuckDB's own parser.
sandbox_selftest.py checks one of its refusals, a COPY into an input folder,
on the same machine as the DuckDB it tests. It fails closed: anything it cannot
read with certainty is refused, and every function call, wherever it sits, must
name a function on FUNCTIONS_ALLOWED. It cannot see a path that SQL builds
while it runs, so it refuses a file-reading function whose first argument is
anything but one quoted path or one bracketed list of quoted paths, or that has
any later argument other than a named option. Every path must be absolute: a
relative path is refused, because the guard and DuckDB could run from different
folders and read it as different files. It opens only the SQL file you name and
runs no SQL.

Modes:
  read    one SELECT, nonrecursive WITH, FROM-first, VALUES, EXPLAIN, or
          DESCRIBE, DESC, SUMMARIZE or SHOW of a checked query, quoted
          absolute input path or allowed file reader.
  export  exactly one COPY (<read statement>) TO '<file in --out-dir>' with a
          short list of format options.

Usage:
  sql_guard.py QUERY.sql [--mode read|export] [--allow-dir DIR ...]
                         [--out-dir DIR]

--allow-dir and --out-dir must name existing folders. There is no option for a
single file: a file given to --allow-dir is refused, so put such a file in a
folder of its own and name that folder.

Windows is not supported: only a path that starts with / counts as absolute,
and a drive letter (C:\\data) reads as a name: prefix, so every Windows path
would be refused. On Windows the guard refuses at once and says so.

Exit status: 0 accepted, 3 refused, 2 usage error. A JSON line is printed.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

MAX_BYTES = 256 * 1024
MAX_GLOB_ENTRIES = 5000
EXIT_REFUSED = 3

QUERY_FIRST = frozenset({"SELECT", "WITH", "FROM", "VALUES"})
INSPECTION_FIRST = frozenset({"DESCRIBE", "DESC", "SUMMARIZE", "SHOW"})
READ_FIRST = QUERY_FIRST | INSPECTION_FIRST | {"EXPLAIN"}
FILE_READERS = frozenset({"READ_CSV", "READ_PARQUET", "READ_JSON", "READ_XLSX"})

# Words that change state, load code, run other statements or reach outside.
# QUERY and QUERY_TABLE run a string as SQL, which would hide a statement
# from this check. JSON_EXECUTE_SERIALIZED_SQL and JSON_DESERIALIZE_SQL do the
# same with serialized SQL, so a reader inside that text would never be seen.
BANNED = {
    "ATTACH", "DETACH", "COPY", "EXPORT", "IMPORT", "INSTALL", "LOAD", "FORCE",
    "SET", "RESET", "PRAGMA", "CALL", "CREATE", "DROP", "ALTER", "INSERT", "INTO",
    "UPDATE", "DELETE", "MERGE", "TRUNCATE", "USE", "VACUUM", "CHECKPOINT",
    "EXECUTE", "PREPARE", "DEALLOCATE", "BEGIN", "COMMIT", "ROLLBACK", "ABORT",
    "GRANT", "REVOKE", "COMMENT", "UPSERT", "REPLACE_INTO", "QUERY",
    "QUERY_TABLE", "JSON_EXECUTE_SERIALIZED_SQL", "JSON_DESERIALIZE_SQL",
    "GETENV", "SYSTEM", "SHELL", "HTTPFS",
}

# Catalog, settings, secret and extension names. The catalog functions and views
# (duckdb_secrets(), duckdb_settings(), pragma_database_list, pg_catalog.pg_settings,
# sqlite_master, information_schema) expose secrets, settings and metadata that a read
# has no reason to name. These are refused wherever they appear, as a word, a
# double-quoted name or a single- or dollar-quoted text (DuckDB reads a text in a FROM,
# JOIN or DESCRIBE position as a table name), as a call, a table or a qualifier, in any
# case.
REFUSED_NAME_PREFIXES = ("DUCKDB_", "PRAGMA_", "PG_", "SQLITE_")
REFUSED_NAMES = {"CURRENT_SETTING", "LOAD_EXTENSION", "GETVARIABLE", "WHICH_SECRET", "INFORMATION_SCHEMA"}

# The only functions a query may call: the ones the skill's documented examples use
# (SKILL.md and references/; test_sql_guard.py checks each one is called there). None
# runs SQL held in a string, names another function by its text, or reads a setting.
# The four readers are also judged by check_readers: one quoted path, inside an input
# folder. Any other call is refused, so a DuckDB function this list has not vetted can
# never run, whatever position it is called from. Fail closed.
FUNCTIONS_ALLOWED = FILE_READERS | frozenset({
    # aggregates
    "COUNT", "SUM", "MIN", "MAX", "ARG_MAX", "AVG", "MEDIAN", "QUANTILE_CONT", "STDDEV_SAMP",
    "STRING_AGG",
    # window functions
    "ROW_NUMBER", "RANK", "LAG", "LEAD",
    # scalar functions and casts
    "COALESCE", "NULLIF", "IF", "CAST", "TRY_CAST", "EXTRACT", "ROUND", "UPPER", "LOWER",
    "LENGTH", "STRPOS", "SUBSTRING", "CONCAT", "REGEXP_MATCHES", "DATE_TRUNC", "DATE_DIFF",
    "YEAR", "MONTH", "STRPTIME", "STRFTIME", "NOW", "UUID",
    # list and column expressions
    "UNNEST", "COLUMNS",
})

# Words after which "(" is syntax, not a call: a subquery, a list, a CTE body, a
# condition. Each is listed as a reserved or column-name keyword in DuckDB's keyword files
# for v1.5.6 and v2.0.1 (read as text; not compared with DuckDB's parser). A quoted name
# is never syntax. check_calls also treats "(" as syntax after a name that follows AS
# (FROM t AS u(x), CAST(x AS DECIMAL(10, 2))).
GRAMMAR_BEFORE_PAREN = frozenset({
    "AS", "SELECT", "FROM", "WHERE", "HAVING", "QUALIFY", "ON", "USING", "LATERAL",
    "AND", "OR", "NOT", "IN", "ANY", "SOME", "ALL", "EXISTS", "BETWEEN",
    "CASE", "WHEN", "THEN", "ELSE", "DISTINCT", "VALUES", "ARRAY",
    "UNION", "EXCEPT", "INTERSECT", "LIMIT", "OFFSET", "PIVOT", "UNPIVOT",
}) | INSPECTION_FIRST
# Unreserved words that are syntax only in one place, judged as calls everywhere else:
# a window or an aggregate filter right after a call's ")", and BY after GROUP, ORDER
# or PARTITION. EXCLUDE and REPLACE are star modifiers only after a select-all "*"
# (see is_select_star); after any other "*" they would be a multiplication by a call.
AFTER_CLOSE_PAREN = frozenset({"OVER", "FILTER"})
BY_LEADERS = frozenset({"GROUP", "ORDER", "PARTITION"})

# Where DuckDB may read a single- or dollar-quoted text as a table name (read from the
# grammar of v1.5.6 and v2.0.1 as text, not compared with DuckDB's parser): right after one
# of these words (FROM 'x', JOIN 'x', DESCRIBE 'x', TABLE 'x'), also through opening
# parentheses (FROM ('x')), and inside a FROM list (FROM a, 'x' and FROM a: 'x').
TABLE_NAME_WORDS = frozenset({
    "FROM", "JOIN", "LATERAL", "ONLY", "TABLE", "DESCRIBE", "DESC", "SUMMARIZE", "SHOW",
    "PIVOT", "UNPIVOT", "PIVOT_WIDER", "PIVOT_LONGER",
})
# A FROM list runs from FROM to the next of these words at the same bracket level. Each is a
# reserved keyword in DuckDB's keyword files for v1.5.6 and v2.0.1, so none can be a table
# alias that would end the list early.
FROM_LIST_ENDS = frozenset({
    "SELECT", "WHERE", "GROUP", "HAVING", "QUALIFY", "WINDOW", "ORDER", "LIMIT", "OFFSET",
    "UNION", "EXCEPT", "INTERSECT",
})
# Inside a FROM list a text is data only right after one of these: an operator, a list or
# struct bracket, or a word that takes a value (an ON condition, CASE, an alias after AS).
# Anywhere else in a FROM list it counts as a table-name position. Fail closed.
VALUE_BEFORE_PUNCT = frozenset("=<>!+-*/%|&^~[{")
VALUE_BEFORE_WORDS = frozenset({
    "AND", "OR", "NOT", "IN", "IS", "LIKE", "ILIKE", "BETWEEN", "WHEN", "THEN", "ELSE", "AS",
})

# A function that opens a file takes its path from the query text. The guard can
# only judge a path it can read, so these must be given a quoted path (or a
# bracketed list of quoted paths) as the first argument.
READER_WORDS = {"GLOB", "SNIFF_CSV", "PARQUET_SCAN", "JSON_SCAN", "CSV_SCAN", "ST_READ", "ST_READOSM"}
READER_PREFIXES = ("READ_", "PARQUET_", "ICEBERG_", "DELTA_", "DUCKLAKE_", "ST_READ")
READER_SUFFIXES = ("_SCAN", "_QUERY")


def is_reader(word):
    return word in READER_WORDS or word.startswith(READER_PREFIXES) or word.endswith(READER_SUFFIXES)


EXPORT_OPTION_WORDS = {
    "FORMAT", "CSV", "PARQUET", "JSON", "XLSX", "HEADER", "DELIMITER", "DELIM",
    "SEP", "QUOTE", "ESCAPE", "NULL", "NULLSTR", "COMPRESSION", "CODEC", "ZSTD",
    "SNAPPY", "GZIP", "UNCOMPRESSED", "LZ4", "BROTLI", "ARRAY", "TRUE", "FALSE",
    "ROW_GROUP_SIZE", "DATEFORMAT", "TIMESTAMPFORMAT", "SHEET",
}
EXPORT_EXTENSIONS = {".csv", ".tsv", ".parquet", ".pq", ".json", ".jsonl", ".ndjson", ".xlsx"}
DATA_EXTENSIONS = EXPORT_EXTENSIONS | {".txt", ".xls", ".db", ".duckdb", ".sqlite", ".sqlite3", ".avro", ".gz", ".zst"}
URL_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*://")
WORD_START = re.compile(r"[A-Za-z_]")
WORD_REST = re.compile(r"[A-Za-z0-9_$]")
NUMBER = re.compile(r"\d+(?:_\d+)*(?:\.(?:\d+(?:_\d+)*)?)?(?:[eE][+-]?\d+)?")
PLAIN_NAME = re.compile(r"[A-Z_][A-Z0-9_$]*")


TWO_STRINGS = "two strings in a row are joined into one by DuckDB, so neither can be checked alone; write one string"
# Where a block comment ends depends on whether the parser counts nested /* */ pairs, which
# the guard cannot confirm, so a /* anywhere outside a string or a quoted name (even inside
# a -- comment) is refused rather than read.
BLOCK_COMMENT = "block comments are not allowed; use -- line comments"
# Names are matched after upper-casing, and how DuckDB folds a character outside ASCII was
# not checked, so a double-quoted name may hold one only when it reads as a file path. The
# name is not repeated in the reason, since it may hold data.
NON_ASCII_NAME = (
    "a double-quoted name with a character outside ASCII is not allowed unless it is a file "
    "path; spell the name in ASCII, or read the column with SELECT *"
)
# The same reasoning for a single- or dollar-quoted text, which DuckDB reads as a table name
# in a FROM list or after JOIN, DESCRIBE, SHOW or TABLE. Elsewhere such a text is data.
NON_ASCII_TEXT_NAME = (
    "a quoted text with a character outside ASCII is not allowed where DuckDB could read it as "
    "a table name (after FROM, JOIN, DESCRIBE, SUMMARIZE, SHOW or TABLE, in a FROM list, or next "
    "to a dot) unless it is a file path; write a file with its folder ('./name.csv'), or compare "
    "the text in a WHERE clause"
)


class Refused(Exception):
    def __init__(self, reason, line=None):
        super().__init__(reason)
        self.reason = reason
        self.line = line


def tokenize(text):
    """Split SQL into (kind, value, line) tokens; refuse what cannot be read for certain."""
    for ch in text:
        if ch == "\x00" or (ord(ch) < 32 and ch not in "\n\r\t\f"):
            raise Refused("a control character is not allowed, not even inside a string")
    tokens = []
    i, n, line = 0, len(text), 1
    line_start = True
    while i < n:
        c = text[i]
        if c == "\x00" or (ord(c) < 32 and c not in "\n\r\t\f"):
            raise Refused("a control character is not allowed", line)
        if c == "\n":
            line += 1
            i += 1
            line_start = True
            continue
        if c in " \t\r\f":
            i += 1
            continue
        if line_start and c == "." and not (i + 1 < n and text[i + 1].isdigit()):
            raise Refused("a line starting with a dot is a command-line tool command, not SQL", line)
        was_start, line_start = line_start, False
        if c == "-" and text.startswith("--", i):
            # DuckDB ends a line comment at a carriage return as well as a newline.
            line_start = was_start
            m = re.compile(r"[\n\r]").search(text, i)
            end = n if m is None else m.start()
            if "/*" in text[i:end]:
                raise Refused(BLOCK_COMMENT, line)
            i = end
            continue
        if c == "/" and text.startswith("/*", i):
            raise Refused(BLOCK_COMMENT, line)
        if c == "'":
            if tokens and tokens[-1][0] == "word" and tokens[-1][1] == "E" and text[i - 1] in "eE":
                raise Refused("an escape string (E'...') is not allowed; write the text without escapes", line)
            if len(tokens) >= 2 and tokens[-1][:2] == ("punct", "&") and tokens[-2][:2] == ("word", "U") and text[i - 1] == "&":
                raise Refused("a Unicode escape string (U&'...') is not allowed", line)
            j = i + 1
            start_line = line
            while True:
                if j >= n:
                    raise Refused("a string is not closed", start_line)
                if text[j] == "\n":
                    line += 1
                if text[j] == "'":
                    if j + 1 < n and text[j + 1] == "'":
                        j += 2
                        continue
                    break
                j += 1
            if tokens and tokens[-1][0] == "string":
                raise Refused(TWO_STRINGS, line)
            tokens.append(("string", text[i + 1:j].replace("''", "'"), start_line))
            i = j + 1
            continue
        if c == "`":
            raise Refused("a backtick is not allowed outside a string; quote a name with double quotes", line)
        if c == '"':
            if len(tokens) >= 2 and tokens[-1][:2] == ("punct", "&") and tokens[-2][:2] == ("word", "U") and text[i - 1] == "&":
                raise Refused('a Unicode escape name (U&"...") is not allowed', line)
            j = i + 1
            start_line = line
            while True:
                if j >= n:
                    raise Refused("a quoted name is not closed", start_line)
                if text[j] == '"':
                    if j + 1 < n and text[j + 1] == '"':
                        j += 2
                        continue
                    break
                if text[j] == "\n":
                    line += 1
                j += 1
            name = text[i + 1:j].replace('""', '"')
            if not name.isascii() and not path_like(name):
                raise Refused(NON_ASCII_NAME, start_line)
            tokens.append(("quoted", name, start_line))
            i = j + 1
            continue
        if c == "$":
            m = re.match(r"\$([A-Za-z_][A-Za-z0-9_]*)?\$", text[i:])
            if m:
                tag = m.group(0)
                j = text.find(tag, i + len(tag))
                if j < 0:
                    raise Refused("a dollar-quoted string is not closed", line)
                body = text[i + len(tag):j]
                if tokens and tokens[-1][0] == "string":
                    raise Refused(TWO_STRINGS, line)
                tokens.append(("string", body, line))
                line += body.count("\n")
                i = j + len(tag)
                continue
        if WORD_START.match(c):
            j = i + 1
            while j < n and WORD_REST.match(text[j]):
                j += 1
            tokens.append(("word", text[i:j].upper(), line))
            i = j
            continue
        if c.isdigit():
            j = NUMBER.match(text, i).end()
            if j < n and (text[j].isalnum() or text[j] in "_$."):
                # DuckDB reads 1abs(x) as the number 1 and then a call, so a number
                # glued to a word could hide a name from the checks below.
                raise Refused("a number directly followed by a letter or a dot is not allowed; put a space or an operator between them", line)
            tokens.append(("number", text[i:j], line))
            i = j
            continue
        if ord(c) > 127:
            raise Refused("a non-ASCII character outside a string or quoted name is not allowed", line)
        if c == "\\":
            raise Refused("a backslash outside a string is not allowed", line)
        tokens.append(("punct", c, line))
        i += 1
    return tokens


def strip_end(tokens):
    """Drop one trailing semicolon; refuse any other semicolon (a second statement)."""
    if tokens and tokens[-1][:2] == ("punct", ";"):
        tokens = tokens[:-1]
    for kind, value, line in tokens:
        if (kind, value) == ("punct", ";"):
            raise Refused("more than one statement; run one statement per file", line)
    if not tokens:
        raise Refused("the file holds no statement")
    return tokens


def path_segments(value):
    """The parts of a path, decoded and trimmed, so '%2e%2e', ' ..' and a tab before '..' all read as '..'."""
    return [part.strip() for part in re.split(r"[\\/]", unquote(value))]


def path_like(value):
    return bool(
        value.startswith(("/", "./", "../", "~", "\\\\"))
        or re.match(r"^[A-Za-z]:[\\/]", value)
        or ".." in path_segments(value)
        or Path(value.lower()).suffix in DATA_EXTENSIONS
        or any(ch in value for ch in "*?") and ("/" in value or "." in value)
    )


WINDOWS_REASON = ("Windows is not supported: the guard reads only a path that starts with / as absolute "
                  "and refuses a drive path such as C:\\data, so it would refuse every query")

RELATIVE_REASON = ("a relative path is not allowed; write the absolute path, so the guard and DuckDB "
                   "judge the same file")


def is_absolute(value):
    return value.startswith("/")


def resolve(value):
    """The real path of an absolute path. Nothing is ever read against the guard's own
    folder: a relative path is refused here too, should one reach this far."""
    if not is_absolute(value):
        raise Refused(RELATIVE_REASON)
    return Path(os.path.realpath(value))


def inside(child, parent):
    return child == parent or parent in child.parents


SCHEME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:")


def has_scheme(value):
    """True for any 'name:' prefix (file:/x, http:x, s3://b, a:/x). Used where the text
    is a path: a Windows drive letter is refused too, since DuckDB may strip the prefix."""
    return bool(SCHEME_PATTERN.match(value))


def text_scheme_refused(value, in_from):
    """A 'name:' text is refused only where DuckDB could read it as a file: in a FROM or
    JOIN position, or when what follows the colon looks like a path. Ordinary codes such as
    ICD10CM:E11.9 and 'Note: ok' stay allowed."""
    m = SCHEME_PATTERN.match(value)
    if not m:
        return False
    tail = value[m.end():]
    return in_from or bool(re.search(r"[\\/]", tail)) or Path(tail.lower()).suffix in DATA_EXTENSIONS


def inside_any(path, allow_dirs):
    return any(inside(path, d) for d in allow_dirs)


def outside_error(line):
    return Refused("the path is outside the allowed folders", line)


def check_glob(value, line, allow_dirs):
    """Judge a wildcard path by walking it. At each wildcard, the folder it searches must
    resolve inside an allowed folder, and so must every entry it lists (symlinks followed,
    as DuckDB does), so a link in the allowed folder cannot lead a later wildcard out of it.
    The final path is checked last. A recursive ** is refused, because its reach cannot be
    listed in full. Listing every entry is a superset of the matches, so it fails closed."""
    if "**" in value:
        raise Refused("a recursive ** glob is not allowed; name each folder level", line)
    candidates = {"/"}
    seen = 0
    for seg in [part for part in re.split(r"[\\/]+", value) if part not in ("", ".")]:
        if not any(ch in seg for ch in "*?["):
            candidates = {os.path.join(folder, seg) for folder in candidates}
            continue
        listed = set()
        for folder in candidates:
            if not os.path.isdir(folder):
                continue
            if not inside_any(resolve(folder), allow_dirs):
                raise outside_error(line)
            try:
                entries = list(os.scandir(folder))
            except OSError:
                raise Refused("a folder in the wildcard path cannot be listed, so it cannot be checked", line)
            for entry in entries:
                seen += 1
                if seen > MAX_GLOB_ENTRIES:
                    raise Refused(f"the wildcard path reaches more than {MAX_GLOB_ENTRIES} entries; name a narrower folder", line)
                path = os.path.join(folder, entry.name)
                if not inside_any(resolve(path), allow_dirs):
                    raise outside_error(line)
                listed.add(path)
        candidates = listed
    for path in candidates:
        if not inside_any(resolve(path), allow_dirs):
            raise outside_error(line)


def check_path_value(value, line, allow_dirs):
    if has_scheme(value):
        raise Refused("a URL, scheme or remote path is not allowed; use local files", line)
    if value.startswith("~"):
        raise Refused("a path starting with ~ is not allowed; use an absolute path", line)
    wildcard = any(ch in value for ch in "*?[")
    if ".." in path_segments(value) or (wildcard and ".." in value):
        raise Refused("a path with .. is not allowed, and a wildcard path may not contain ..", line)
    if wildcard and re.search(r"\[[^\]]*[./\\][^\]]*\]", value):
        raise Refused("a wildcard class holding . or a separator is not allowed", line)
    if not is_absolute(value):
        # DuckDB reads a relative path against its own folder, which the guard cannot
        # see, so a text that looks like a path must be absolute wherever it sits.
        raise Refused(RELATIVE_REASON, line)
    if wildcard:
        check_glob(value, line, allow_dirs)
        return
    if not inside_any(resolve(value), allow_dirs):
        raise outside_error(line)


def in_from_position(tokens, idx):
    """True when the token at idx follows FROM or JOIN, or follows '(' that does."""
    def is_from_or_join(i):
        return i >= 0 and tokens[i][0] == "word" and tokens[i][1] in ("FROM", "JOIN")
    if is_from_or_join(idx - 1):
        return True
    return idx >= 2 and tokens[idx - 1][:2] == ("punct", "(") and is_from_or_join(idx - 2)


def check_strings(tokens, allow_dirs, skip_index=None):
    # DuckDB reads a quoted name that looks like a file ("/etc/x.csv") as a
    # file, exactly as it reads a quoted string, so both kinds are checked.
    for idx, (kind, value, line) in enumerate(tokens):
        if kind not in ("string", "quoted") or idx == skip_index:
            continue
        if text_scheme_refused(value, in_from_position(tokens, idx)):
            raise Refused("a URL, scheme or remote path is not allowed; use local files", line)
        if not path_like(value):
            continue
        check_path_value(value, line, allow_dirs)


OPENING = {"(": ")", "[": "]", "{": "}"}
CLOSING = frozenset(OPENING.values())


def token_is(tokens, idx, kind, value):
    return idx < len(tokens) and tokens[idx][:2] == (kind, value)


def bracket_ends(tokens):
    """Pair brackets so each CTE body or direct reader call can be skipped in one step."""
    ends, stack = {}, []
    for idx, (kind, value, _line) in enumerate(tokens):
        if kind != "punct":
            continue
        if value in OPENING:
            stack.append((idx, OPENING[value]))
        elif value in CLOSING:
            if stack and stack[-1][1] == value:
                start, _closing = stack.pop()
                ends[start] = idx
            else:
                stack.clear()
    return ends


def call_arguments(tokens, open_idx, name, line):
    """The arguments of the call whose "(" is tokens[open_idx], split at its own commas.
    Brackets must match, so the split is the one DuckDB's parser makes."""
    args, current, stack = [], [], []
    for j in range(open_idx + 1, len(tokens)):
        kind, value = tokens[j][:2]
        if kind == "punct" and value in OPENING:
            stack.append(OPENING[value])
        elif kind == "punct" and value in CLOSING:
            if not stack:
                if value != ")":
                    raise Refused(f"the brackets in {name}() do not match", line)
                args.append(current)
                return args
            if stack.pop() != value:
                raise Refused(f"the brackets in {name}() do not match", line)
        elif (kind, value) == ("punct", ",") and not stack:
            args.append(current)
            current = []
            continue
        current.append(tokens[j])
    raise Refused(f"{name}() is not closed", line)


def path_argument(arg):
    """The path tokens when arg is exactly one quoted path or exactly one bracketed list of
    quoted paths ([ 'a' , 'b' ]), with nothing before or after it; otherwise None. A list
    followed by anything (|| ..., [1:], ::VARCHAR[]) is not a list of paths: DuckDB would
    build the paths while the query runs."""
    if len(arg) == 1 and arg[0][0] == "string":
        return arg
    if len(arg) < 3 or arg[0][:2] != ("punct", "[") or arg[-1][:2] != ("punct", "]"):
        return None
    inner = arg[1:-1]
    if len(inner) % 2 == 0:
        return None
    paths, commas = inner[0::2], inner[1::2]
    if all(t[0] == "string" for t in paths) and all(t[:2] == ("punct", ",") for t in commas):
        return paths
    return None


def is_named_option(arg):
    """name = value or name := value. DuckDB turns a comparison whose left side is a plain
    name into a named option of a table function, never a positional argument."""
    if not arg or arg[0][0] not in ("word", "quoted"):
        return False
    if len(arg) >= 3 and arg[1][:2] == ("punct", "="):
        return True
    return len(arg) >= 4 and arg[1][:2] == ("punct", ":") and arg[2][:2] == ("punct", "=")


def check_readers(tokens, allow_dirs):
    """Refuse a file-reading function unless its first argument is one quoted path or one
    bracketed list of quoted paths, each inside an input folder, and every later argument
    is a named option."""
    for idx, (kind, value, line) in enumerate(tokens):
        if kind == "quoted":
            # DuckDB accepts a double-quoted function name, in any case, so
            # a quoted name followed by "(" is judged as the word would be.
            value = value.upper()
            if idx + 1 < len(tokens) and tokens[idx + 1][:2] == ("punct", "(") and value in BANNED:
                raise Refused(f"the function {value} is not allowed in a read-only query", line)
        elif kind != "word":
            continue
        if not is_reader(value):
            continue
        if idx + 1 >= len(tokens) or tokens[idx + 1][:2] != ("punct", "("):
            continue
        name = shown(value)
        if value.endswith("_QUERY"):
            raise Refused(f"the function {name} opens a database connection and is not allowed", line)
        args = call_arguments(tokens, idx + 1, name, line)
        paths = path_argument(args[0])
        if paths is None:
            raise Refused(f"{name}() must be given one quoted path, or one bracketed list of quoted paths, as its first argument and nothing more; a path built while the query runs cannot be checked", line)
        for later in args[1:]:
            if not is_named_option(later):
                raise Refused(f"{name}() takes only named options (name = value) after its path; another argument cannot be checked", line)
        for _, path_value, path_line in paths:
            check_path_value(path_value, path_line, allow_dirs)


def check_words(tokens):
    for idx, (kind, value, line) in enumerate(tokens):
        if kind != "word":
            continue
        if value in BANNED:
            raise Refused(f"the word {value} is not allowed in a read-only query (quote it if it is a column name)", line)
        if value == "WITH" and idx + 1 < len(tokens) and tokens[idx + 1][:2] == ("word", "RECURSIVE"):
            raise Refused("WITH RECURSIVE is not allowed because the guard cannot check that it terminates", line)


def check_cte_column_lists(tokens, ends):
    """Read each WITH list at its own bracket level, skipping the CTE bodies.

    This check only adds a refusal. It never exempts a call from the allowlist.
    """
    for idx, (kind, value, _line) in enumerate(tokens):
        if (kind, value) != ("word", "WITH"):
            continue
        name = idx + 1
        while name < len(tokens) and tokens[name][0] in ("word", "quoted"):
            if token_is(tokens, name + 1, "punct", "("):
                raise Refused(
                    "a column list on a CTE name is not allowed. Name the columns with AS inside the CTE query",
                    tokens[name][2],
                )
            if not token_is(tokens, name + 1, "word", "AS"):
                break
            body = name + 2
            if token_is(tokens, body, "word", "NOT") and token_is(tokens, body + 1, "word", "MATERIALIZED"):
                body += 2
            elif token_is(tokens, body, "word", "MATERIALIZED"):
                body += 1
            close = ends.get(body)
            if close is None or not token_is(tokens, body, "punct", "("):
                break
            if not token_is(tokens, close + 1, "punct", ","):
                break
            name = close + 2


INSPECTION_REASON = (
    "DESCRIBE, DESC, SUMMARIZE and SHOW require a quoted absolute input path, an allowed "
    "file reader or a checked read query. Catalog listings and named tables or settings "
    "are not supported"
)


def is_inspection_target(tokens, start, ends):
    """Allow only a complete file target or the start of a query, never a named object."""
    if start == len(tokens):
        return False
    kind, value, _line = tokens[start]
    if kind in ("string", "quoted") and is_absolute(value):
        # check_strings checks the absolute path against the allowed input folders.
        end = start + 1
    elif (kind in ("word", "quoted") and value.upper() in FILE_READERS
          and token_is(tokens, start + 1, "punct", "(") and start + 1 in ends):
        # check_readers and check_calls also validate the whole call.
        end = ends[start + 1] + 1
    else:
        while token_is(tokens, start, "punct", "("):
            start += 1
        return start < len(tokens) and tokens[start][0] == "word" and tokens[start][1] in QUERY_FIRST
    return end == len(tokens) or token_is(tokens, end, "punct", ")")


def check_inspection_targets(tokens, ends):
    # These keywords are reserved. DESC also serves as a sort direction after ORDER BY.
    # A nested expression starts its own level, with a separate ORDER BY state.
    order_by = [False]
    for idx, (kind, value, line) in enumerate(tokens):
        if kind == "punct":
            if value in OPENING:
                order_by.append(False)
            elif value in CLOSING and len(order_by) > 1:
                order_by.pop()
        elif kind == "word":
            if value in FROM_LIST_ENDS:
                order_by[-1] = value == "ORDER" and token_is(tokens, idx + 1, "word", "BY")
            if value in INSPECTION_FIRST and not (value == "DESC" and order_by[-1]):
                if not is_inspection_target(tokens, idx + 1, ends):
                    raise Refused(INSPECTION_REASON, line)


def shown(name):
    """A name for a message: plain identifiers as they are, anything else quoted and cut short."""
    return name if PLAIN_NAME.fullmatch(name) else repr(name[:64])


STRING_NAME_REASON = (
    "a quoted text that names a catalog, settings, secret or extension object is not allowed: "
    "DuckDB reads a text in a FROM, JOIN or DESCRIBE position as a table name. A text is refused when "
    "a part between dots starts with duckdb_, pragma_, pg_ or sqlite_, or is information_schema, "
    "current_setting, load_extension, getvariable or which_secret"
)


def name_parts(value):
    """The parts of a quoted name or text between dots, trimmed of spaces and stray double
    quotes and upper-cased, so 'main.duckdb_settings' reads as MAIN and DUCKDB_SETTINGS."""
    return [part.strip().strip('"').strip().upper() for part in value.split(".")]


def refused_name(part):
    return part in REFUSED_NAMES or part.startswith(REFUSED_NAME_PREFIXES)


def is_comparison_from(tokens, k):
    """True when tokens[k] is the FROM of IS DISTINCT FROM or IS NOT DISTINCT FROM, a
    comparison rather than a FROM clause. IS is never a column or table name in DuckDB."""
    def word(i, value):
        return i >= 0 and tokens[i][:2] == ("word", value)
    return (word(k, "FROM") and word(k - 1, "DISTINCT")
            and (word(k - 2, "IS") or (word(k - 2, "NOT") and word(k - 3, "IS"))))


def from_list_states(tokens):
    """For each token, whether its bracket level is inside a FROM list: after FROM and before
    the next FROM_LIST_ENDS word at that level. An opening or closing bracket gets the state of
    the level around it; a new level starts outside a FROM list."""
    states, outer, current = [], [], False
    for idx, (kind, value, _line) in enumerate(tokens):
        if kind == "punct" and value in OPENING:
            states.append(current)
            outer.append(current)
            current = False
            continue
        if kind == "punct" and value in CLOSING:
            current = outer.pop() if outer else False
            states.append(current)
            continue
        if kind == "word":
            if value == "FROM" and not is_comparison_from(tokens, idx):
                current = True
            elif value in FROM_LIST_ENDS:
                current = False
        states.append(current)
    return states


def table_name_position(tokens, idx, states):
    """True where DuckDB could read the text at tokens[idx] as a table name: next to a dot,
    right after a TABLE_NAME_WORDS word, or inside a FROM list anywhere but right after a
    VALUE_BEFORE_PUNCT or VALUE_BEFORE_WORDS token. Opening parentheses right before the text
    are looked through, so FROM ('x') and FROM a, ('x') count while upper('x') and IN ('x')
    do not. A position inside a FROM list that is not known to hold a value counts."""
    if idx + 1 < len(tokens) and tokens[idx + 1][:2] == ("punct", "."):
        return True
    if idx >= 1 and tokens[idx - 1][:2] == ("punct", "."):
        return True
    k = idx - 1
    while k >= 0 and tokens[k][:2] == ("punct", "("):
        k -= 1
    if k < 0:
        return True
    kind, value = tokens[k][:2]
    if kind == "word" and value in TABLE_NAME_WORDS:
        return not is_comparison_from(tokens, k)
    if not states[k]:
        return False
    if kind == "word":
        # Through "(", a word is a call or a keyword's list (upper('x'), IN ('x'), USING ('x')).
        return k == idx - 1 and value not in VALUE_BEFORE_WORDS
    if kind == "punct":
        return value not in VALUE_BEFORE_PUNCT
    return True


def check_names(tokens):
    """Refuse catalog, settings, secret and extension names wherever they appear: as a word,
    a double-quoted name, or a single- or dollar-quoted text, which DuckDB reads as a table
    name in a FROM, JOIN or DESCRIBE position. Quoted names and texts are judged part by part,
    so "main.duckdb_secrets" and 'information_schema.tables' are refused like the bare names.
    A single- or dollar-quoted text with a character outside ASCII is refused in a table-name
    position unless it is a file path, as a double-quoted name is (see tokenize). A refused
    text is not repeated in the reason, since it may hold data."""
    states = from_list_states(tokens)
    for idx, (kind, value, line) in enumerate(tokens):
        if kind == "word":
            parts = [value]
        elif kind in ("quoted", "string"):
            parts = name_parts(value)
        else:
            continue
        for part in parts:
            if not refused_name(part):
                continue
            if kind == "string":
                raise Refused(STRING_NAME_REASON, line)
            raise Refused(f"the name {shown(part)} is not allowed: catalog, settings, secret and extension names are refused wherever they appear, quoted or not", line)
        if (kind == "string" and not value.isascii() and not path_like(value)
                and table_name_position(tokens, idx, states)):
            raise Refused(NON_ASCII_TEXT_NAME, line)


def is_select_star(tokens, k):
    """True when tokens[k] is the "*" of SELECT *, t.*, a list item or COLUMNS(*), not a
    multiplication: a multiplication's "*" always follows a value."""
    if k < 1 or tokens[k][:2] != ("punct", "*"):
        return False
    before = tokens[k - 1][:2]
    return before in (("word", "SELECT"), ("word", "DISTINCT"), ("punct", ","), ("punct", "("), ("punct", "."))


def judge_call(tokens, i):
    """tokens[i] is a name followed by "(": a call. It must be unqualified and allowed."""
    kind, value, line = tokens[i]
    name = value if kind == "word" else value.upper()
    if i >= 1 and tokens[i - 1][:2] == ("punct", "."):
        raise Refused(f"the function {shown(name)} is called with a schema, catalog or value in front of it; call an allowed function by its plain name", line)
    if name not in FUNCTIONS_ALLOWED:
        raise Refused(f"the function {shown(name)} is not on the allowed list (FUNCTIONS_ALLOWED in sql_guard.py)", line)


def check_calls(tokens):
    """Find every "(" and decide, from the token before it, whether it opens a call. A name
    before it is a call unless DuckDB's grammar makes that word syntax in that position;
    every call is then judged by judge_call. A "(" right after a string, a number or a
    closing bracket is refused, since the guard could not name what it calls."""
    stack = []  # per open "(": True when it opens a star EXCLUDE list
    exclude_closes = set()
    for idx, (kind, value, line) in enumerate(tokens):
        if (kind, value) == ("punct", ")"):
            if not stack:
                raise Refused("a closing parenthesis has no opening one", line)
            if stack.pop():
                exclude_closes.add(idx)
            continue
        if (kind, value) != ("punct", "("):
            continue
        opens_exclude = False
        prev = tokens[idx - 1] if idx >= 1 else None
        if prev is None or (prev[0] == "punct" and prev[1] not in ")]}"):
            pass  # grouping, a subquery or an argument list's inner parenthesis
        elif prev[0] in ("string", "number") or prev[0] == "punct":
            raise Refused("a parenthesis right after a string, a number or a closing bracket is not allowed", line)
        else:
            word = prev[1] if prev[0] == "word" else None
            before = tokens[idx - 2][:2] if idx >= 2 else None
            if word in GRAMMAR_BEFORE_PAREN:
                pass
            elif word in AFTER_CLOSE_PAREN and before == ("punct", ")"):
                pass
            elif word == "BY" and before is not None and before[0] == "word" and before[1] in BY_LEADERS:
                pass
            elif word == "EXCLUDE" and is_select_star(tokens, idx - 2):
                opens_exclude = True
            elif word == "REPLACE" and (is_select_star(tokens, idx - 2) or idx - 2 in exclude_closes):
                pass
            elif before == ("word", "AS"):
                pass  # a table alias naming its columns, or a type with a size: CAST(x AS DECIMAL(10, 2))
            else:
                judge_call(tokens, idx - 1)
        stack.append(opens_exclude)
    if stack:
        raise Refused("an opening parenthesis is not closed", tokens[-1][2])


def check_read(tokens, allow_dirs):
    first = tokens[0]
    if first[0] != "word" or first[1] not in READ_FIRST:
        raise Refused(
            "a read-only statement starts with SELECT, nonrecursive WITH, FROM, VALUES, EXPLAIN, "
            "or DESCRIBE, DESC, SUMMARIZE or SHOW with a checked input or query", first[2],
        )
    ends = bracket_ends(tokens)
    check_cte_column_lists(tokens, ends)
    check_inspection_targets(tokens, ends)
    check_words(tokens)
    check_names(tokens)
    check_readers(tokens, allow_dirs)
    check_calls(tokens)
    check_strings(tokens, allow_dirs)
    return first[1]


def check_export(tokens, allow_dirs, out_dir):
    if out_dir is None:
        raise Refused("export mode needs --out-dir")
    if tokens[0][:2] != ("word", "COPY") or len(tokens) < 2 or tokens[1][:2] != ("punct", "("):
        raise Refused("export mode accepts only COPY ( <query> ) TO 'file'", tokens[0][2])
    depth, close = 0, None
    for idx in range(1, len(tokens)):
        if tokens[idx][:2] == ("punct", "("):
            depth += 1
        elif tokens[idx][:2] == ("punct", ")"):
            depth -= 1
            if depth == 0:
                close = idx
                break
    if close is None:
        raise Refused("the parentheses after COPY are not balanced", tokens[1][2])
    inner = tokens[2:close]
    if not inner:
        raise Refused("COPY has an empty query", tokens[1][2])
    check_read(inner, allow_dirs)
    rest = tokens[close + 1:]
    if len(rest) < 2 or rest[0][:2] != ("word", "TO") or rest[1][0] != "string":
        raise Refused("expected TO followed by one quoted file path", tokens[close][2])
    dest_value, dest_line = rest[1][1], rest[1][2]
    if has_scheme(dest_value):
        raise Refused("a remote destination is not allowed", dest_line)
    if dest_value.startswith("~"):
        raise Refused("a destination starting with ~ is not allowed; use an absolute path", dest_line)
    if not is_absolute(dest_value):
        raise Refused(RELATIVE_REASON, dest_line)
    dest = resolve(dest_value)
    if not inside(dest, out_dir) or dest == out_dir:
        raise Refused("the destination is outside the output folder", dest_line)
    if dest.suffix.lower() not in EXPORT_EXTENSIONS:
        raise Refused("the destination must end in .csv, .tsv, .parquet, .json, .jsonl, .ndjson or .xlsx", dest_line)
    if any(inside(dest, d) for d in allow_dirs):
        raise Refused("the destination is inside an input folder; never overwrite an input", dest_line)
    options = rest[2:]
    if options:
        if options[0][:2] != ("punct", "(") or options[-1][:2] != ("punct", ")"):
            raise Refused("COPY options must be one parenthesised list", options[0][2])
        for kind, value, line in options[1:-1]:
            if kind == "word" and value not in EXPORT_OPTION_WORDS:
                raise Refused(f"the COPY option {value} is not on the allowed list", line)
            if kind == "quoted":
                raise Refused("a quoted name is not allowed in COPY options", line)
            if kind == "punct" and value not in ",":
                raise Refused("unexpected punctuation in COPY options", line)
            if kind == "string" and path_like(value):
                raise Refused("a path is not allowed in COPY options", line)
    return "COPY"


def judge(sql_text, mode, allow_dirs, out_dir):
    tokens = strip_end(tokenize(sql_text))
    if mode == "export":
        return check_export(tokens, allow_dirs, out_dir)
    return check_read(tokens, allow_dirs)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sql_file")
    parser.add_argument("--mode", choices=("read", "export"), default="read")
    parser.add_argument("--allow-dir", action="append", default=[], help="an existing folder the query may read (repeat)")
    parser.add_argument("--out-dir", help="the one existing folder an export may write to")
    args = parser.parse_args(argv)

    if sys.platform == "win32":
        print(json.dumps({"ok": False, "reason": WINDOWS_REASON}))
        return EXIT_REFUSED
    if not all(is_absolute(d) for d in args.allow_dir + [args.out_dir or "/"]):
        print(json.dumps({"ok": False, "reason": "--allow-dir and --out-dir must be absolute paths"}))
        return EXIT_REFUSED
    allow_dirs = [Path(os.path.realpath(d)) for d in args.allow_dir]
    out_dir = Path(os.path.realpath(args.out_dir)) if args.out_dir else None
    if not all(d.is_dir() for d in allow_dirs):
        # A single file has no option here: refuse rather than guess what it allows.
        print(json.dumps({"ok": False, "reason": "--allow-dir must name an existing folder; for one file, put it in a folder of its own and name that folder"}))
        return EXIT_REFUSED
    if out_dir is not None and not out_dir.is_dir():
        print(json.dumps({"ok": False, "reason": "--out-dir must name an existing folder"}))
        return EXIT_REFUSED
    if out_dir is not None and any(inside(out_dir, d) or inside(d, out_dir) for d in allow_dirs):
        print(json.dumps({"ok": False, "reason": "the output folder and an input folder overlap"}))
        return EXIT_REFUSED
    path = Path(args.sql_file)
    try:
        if path.is_symlink() or not path.is_file():
            raise Refused("the SQL file must be a regular file, not a link or folder")
        if path.stat().st_size > MAX_BYTES:
            raise Refused("the SQL file is larger than 256 KiB")
        try:
            text = path.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            raise Refused("the SQL file is not valid UTF-8")
        statement = judge(text, args.mode, allow_dirs, out_dir)
    except Refused as err:
        out = {"ok": False, "reason": err.reason}
        if err.line is not None:
            out["line"] = err.line
        print(json.dumps(out))
        return EXIT_REFUSED
    print(json.dumps({"ok": True, "mode": args.mode, "statement": statement}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

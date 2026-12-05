#!/usr/bin/env python3
"""Tests for sql_guard.py. Run: python3 -I scripts/test_sql_guard.py
(from the skill folder). Uses invented folders under a temporary directory."""

import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sql_guard  # noqa: E402


class GuardBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(os.path.realpath(self.tmp.name))
        self.inp = root / "in"
        self.out = root / "out"
        self.inp.mkdir()
        self.out.mkdir()
        self.root = root

    def tearDown(self):
        self.tmp.cleanup()

    def judge(self, sql, mode="read"):
        # @IN@ stands for the input folder's absolute path: the guard refuses relative paths.
        return sql_guard.judge(sql.replace("@IN@", str(self.inp)), mode, [self.inp], self.out)

    def refused(self, sql, mode="read", fragment=None):
        with self.assertRaises(sql_guard.Refused) as ctx:
            self.judge(sql, mode)
        if fragment:
            self.assertIn(fragment, ctx.exception.reason)

    def run_main(self, sql, mode="read", cwd=None, extra=None):
        sql_file = self.root / "q.sql"
        sql_file.write_text(sql.replace("@IN@", str(self.inp)), encoding="utf-8")
        argv = [str(sql_file), "--mode", mode, "--allow-dir", str(self.inp)]
        if mode == "export":
            argv += ["--out-dir", str(self.out)]
        argv += extra or []
        before = os.getcwd()
        os.chdir(cwd or self.inp)
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = sql_guard.main(argv)
        finally:
            os.chdir(before)
        return code, json.loads(buf.getvalue())


class GuardTests(GuardBase):
    def test_accepts_plain_reads(self):
        p = self.inp / "a.csv"
        self.assertEqual(self.judge(f"SELECT count(*) FROM '{p}'"), "SELECT")
        self.assertEqual(self.judge(f"SELECT * FROM read_csv('{p}', header = true) LIMIT 5;"), "SELECT")
        self.assertEqual(self.judge(f"SELECT * FROM read_parquet(['{p}', '{self.inp}/b.parquet'])"), "SELECT")
        self.assertEqual(self.judge(f'SELECT "id" FROM "{p}"'), "SELECT")
        self.assertEqual(self.judge("SELECT a, b FROM \"my table\" AS t"), "SELECT")

    def test_single_quoted_path_outside(self):
        self.refused("SELECT * FROM '/etc/hosts.csv'", fragment="outside the allowed")

    def test_double_quoted_path_outside(self):
        self.refused('SELECT * FROM "/etc/hosts.csv"', fragment="outside the allowed")
        self.refused('SELECT * FROM "../x.parquet"', fragment="..")
        self.refused('SELECT * FROM "https://example.org/a.csv"', fragment="URL")

    def test_escape_strings_refused(self):
        self.refused("SELECT * FROM E'\\x2fetc/hosts'", fragment="escape string")
        self.refused("SELECT * FROM e'\\x2fetc/hosts'", fragment="escape string")
        self.refused("SELECT U&'\\002f'", fragment="Unicode escape")

    def test_path_built_at_run_time_refused(self):
        self.refused("SELECT * FROM read_csv(concat(chr(47), 'etc', chr(47), 'hosts'))", fragment="built while")
        self.refused("SELECT * FROM read_csv_auto(path_col)", fragment="built while")
        self.refused("SELECT * FROM read_text(chr(47) || 'etc')", fragment="built while")
        self.refused("SELECT * FROM glob(concat(chr(47), '*'))", fragment="built while")
        self.refused("SELECT * FROM parquet_scan(concat('a', 'b'))", fragment="built while")
        self.refused("SELECT * FROM read_csv([concat('a', 'b')])", fragment="built while")
        self.refused("SELECT * FROM read_csv('a.csv' || 'b')", fragment="built while")

    def test_quoted_function_name_is_judged_like_a_word(self):
        p = self.inp / "a.csv"
        self.refused('SELECT * FROM "read_csv"(concat(chr(47), chr(101)))', fragment="built while")
        self.refused('SELECT * FROM "READ_CSV_AUTO"(path_col)', fragment="built while")
        self.refused('SELECT * FROM "Glob"(concat(chr(47), \'*\'))', fragment="built while")
        self.refused('SELECT * FROM "parquet_scan"(concat(\'a\', \'b\'))', fragment="built while")
        self.refused('SELECT * FROM "query"(\'select 1\')', fragment="not allowed")
        self.assertEqual(self.judge(f'SELECT * FROM "read_csv"(\'{p}\')'), "SELECT")
        self.assertEqual(self.judge('SELECT "read_csv" FROM t'), "SELECT")

    def test_backslash_outside_string_refused(self):
        self.refused("SELECT 1 \\x2f")

    def test_mutations_and_second_statement_refused(self):
        self.refused("DROP TABLE t")
        self.refused("SELECT 1; SELECT 2", fragment="more than one")
        self.refused("SELECT * FROM t WHERE x = 1 OR (SELECT getenv('HOME')) = ''")
        self.refused("SET enable_external_access = true")

    def test_select_into_is_refused_in_both_modes(self):
        sql = "SELECT * INTO t FROM '@IN@/x.csv'"
        for query, mode in ((sql, "read"), (f"COPY ({sql}) TO '{self.out}/r.csv'", "export")):
            with self.subTest(mode=mode):
                code, out = self.run_main(query, mode)
                self.assertEqual(code, 3, out)
                self.assertIn("INTO is not allowed in a read-only query", out["reason"])
        self.assertEqual(self.judge('SELECT "into", \'into\' FROM x'), "SELECT")

    def test_inspection_refuses_any_catalog_or_named_target(self):
        for sql in (
            "SHOW SCHEMAS;",
            "SHOW threads;",
            "SHOW TABLES;",
            "SHOW ALL TABLES;",
            "show databases;",
            "DESCRIBE ALL;",
            "DESCRIBE t;",
            'DESCRIBE "t";',
            "SUMMARIZE 't';",
            "SUMMARIZE ALL;",
            "DESC t;",
            "EXPLAIN SHOW SCHEMAS;",
            "EXPLAIN ANALYZE DESC -- note\nt;",
            "EXPLAIN SHOW -- note\nTABLES;",
            "SELECT * FROM (SHOW TABLES);",
            "SELECT * FROM (DESCRIBE t);",
            "DESCRIBE (t);",
            'DESCRIBE "@IN@/x.csv".t;',
            "DESCRIBE 'duckdb_secrets';",
            "SUMMARIZE 'duckdb_tables';",
            "SHOW 'duckdb_views';",
            "DESCRIBE '\uff49nformation_schema.tables';",
            "SUMMARIZE 'duc\u212adb_settings';",
            "SHOW 'duc\u212adb_settings';",
        ):
            with self.subTest(sql=sql):
                code, out = self.run_main(sql)
                self.assertEqual(code, 3, out)
                self.assertIn("require a quoted absolute input path", out["reason"])

    def test_inspection_does_not_echo_refused_targets(self):
        cases = (
            ("SHOW invented_target_42;", "invented_target_42", "require a quoted absolute input path"),
            (f"DESCRIBE '{self.out}/x.csv';", str(self.out), "outside the allowed folders"),
        )
        for sql, target, reason in cases:
            with self.subTest(sql=sql):
                code, out = self.run_main(sql)
                self.assertEqual(code, 3, out)
                self.assertIn(reason, out["reason"])
                self.assertNotIn(target.lower(), out["reason"].lower())

    def test_inspection_accepts_approved_paths_readers_and_queries(self):
        for sql in (
            "DESCRIBE '@IN@/x.csv';",
            'DESC "@IN@/x.csv";',
            "DESCRIBE read_csv('@IN@/x.csv');",
            'DESCRIBE "read_csv"(\'@IN@/x.csv\');',
            "DESCRIBE SELECT * FROM '@IN@/x.csv';",
            "DESCRIBE (SELECT * FROM '@IN@/x.csv');",
            "SUMMARIZE FROM '@IN@/x.csv';",
            "SHOW VALUES (1);",
            "DESCRIBE WITH t AS (SELECT 1 AS n) SELECT n FROM t;",
        ):
            with self.subTest(sql=sql):
                code, out = self.run_main(sql)
                self.assertEqual((code, out["ok"]), (0, True), out)

    def test_desc_remains_a_sort_direction(self):
        for sql in (
            "SELECT * FROM '@IN@/x.csv' ORDER BY 1 DESC;",
            "SELECT * FROM '@IN@/x.csv' ORDER BY 1 DESC NULLS LAST, 2 DESC LIMIT 3;",
            "SELECT rank() OVER (ORDER BY n DESC) FROM '@IN@/x.csv';",
        ):
            with self.subTest(sql=sql):
                self.assertEqual(self.judge(sql), "SELECT")

    def test_explain_analyze_checks_the_query_it_runs(self):
        self.assertEqual(self.judge("EXPLAIN ANALYZE SELECT count(*) FROM '@IN@/a.csv'"), "EXPLAIN")
        self.refused("EXPLAIN ANALYZE CREATE TABLE t AS SELECT 1", fragment="CREATE")
        self.refused("EXPLAIN ANALYZE SELECT * INTO t FROM x", fragment="INTO")
        self.refused("EXPLAIN ANALYZE SELECT abs(1)", fragment="ABS")

    def test_recursive_ctes_are_refused_when_termination_cannot_be_checked(self):
        sql = "WITH RECURSIVE t AS (SELECT 1 AS n UNION ALL SELECT n + 1 FROM t) SELECT * FROM t"
        reason = "WITH RECURSIVE is not allowed because the guard cannot check that it terminates"
        self.refused(sql, fragment=reason)
        self.refused(f"SELECT * FROM ({sql})", fragment=reason)
        self.refused(f"COPY ({sql}) TO '{self.out}/r.csv'", "export", reason)
        self.refused(sql.replace("FROM t)", "FROM t WHERE n < 10)"), fragment=reason)
        code, out = self.run_main("WITH RECURSIVE r AS (SELECT 1) SELECT * FROM r;")
        self.assertEqual(code, 3, out)
        self.assertIn(reason, out["reason"])

    def test_cte_column_lists_are_refused_with_a_cte_diagnostic(self):
        for sql in (
            "WITH t(n) AS (SELECT 1) SELECT n FROM t;",
            "WITH count(n,) AS (SELECT 1) SELECT n FROM count;",
            "WITH t('n') AS (SELECT 1) SELECT n FROM t;",
            "WITH a AS (SELECT 1 AS x), count(n) AS (SELECT 2) SELECT * FROM a;",
            'WITH a AS MATERIALIZED (SELECT 1, [2, 3]), "t"("n", m) AS (SELECT 1, 2) SELECT * FROM "t";',
            "WITH a AS NOT MATERIALIZED (SELECT 1), read_csv(n) AS (SELECT 1) SELECT * FROM a;",
            "SELECT * FROM (WITH t() AS (SELECT 1) SELECT * FROM t);",
        ):
            with self.subTest(sql=sql):
                code, out = self.run_main(sql)
                self.assertEqual(code, 3, out)
                self.assertIn("a column list on a CTE name is not allowed", out["reason"])
        self.assertEqual(self.judge("WITH t AS (SELECT 1 AS n) SELECT n FROM t;"), "WITH")
        self.assertEqual(self.judge("WITH t AS (SELECT 1 AS n) SELECT n, count(n) AS k FROM t GROUP BY n;"), "WITH")

    def test_unpivot_uses_the_parenthesized_read_only_form(self):
        prefix = "WITH t AS (SELECT 1 AS a, 2 AS b)"
        sql = f"{prefix}, u AS (UNPIVOT t ON a, b INTO NAME item VALUE amount) SELECT * FROM u;"
        code, out = self.run_main(sql)
        self.assertEqual(code, 3, out)
        self.assertIn("INTO is not allowed in a read-only query", out["reason"])
        self.assertEqual(self.judge(f"{prefix} FROM t UNPIVOT (v FOR k IN (a, b));"), "WITH")

    def test_export_inside_output_folder_only(self):
        p = self.inp / "a.csv"
        ok = f"COPY (SELECT * FROM '{p}') TO '{self.out}/r.csv' (FORMAT CSV, HEADER)"
        self.assertEqual(self.judge(ok, "export"), "COPY")
        self.refused(f"COPY (SELECT * FROM '{p}') TO '/tmp/r.csv'", "export", "outside the output")
        self.refused(f"COPY (SELECT * FROM '{p}') TO '{self.inp}/r.csv'", "export")
        self.refused(f"COPY (SELECT * FROM \"/etc/hosts.csv\") TO '{self.out}/r.csv'", "export", "outside the allowed")

    def test_glob_cannot_climb_out_with_dotdot(self):
        d = self.inp
        self.refused(f"SELECT * FROM '{d}/*/../../*.csv'", fragment="..")
        self.refused(f"SELECT * FROM read_csv('{d}/**/../../x/*.csv')", fragment="..")
        self.refused(f"SELECT * FROM glob('{d}/*/../../*')", fragment="..")
        self.refused(f"SELECT * FROM '{d}/..*/x.csv'", fragment="..")
        self.refused(f"SELECT * FROM '{d}/[.][.]/x/*.csv'")
        self.refused(f'SELECT * FROM "{d}/*/../../*.parquet"', fragment="..")

    def test_scheme_prefixes_are_refused_in_reads_and_exports(self):
        for sql in ("SELECT * FROM read_csv('file:/etc/passwd')", "SELECT * FROM 'file:/etc/passwd.csv'",
                    "SELECT * FROM 'a:/x.csv'", "SELECT * FROM 'file:x.csv'", "SELECT * FROM 'C:\\\\x.csv'"):
            with self.assertRaises(sql_guard.Refused, msg=sql):
                sql_guard.judge(sql, "read", [self.inp], self.out)
        with self.assertRaises(sql_guard.Refused):
            sql_guard.judge("COPY (SELECT 1) TO 'file:/x.csv'", "export", [self.inp], self.out)

    def test_odd_path_forms(self):
        d = self.inp
        self.refused(f"SELECT * FROM '{d}\\\\..\\\\x.csv'", fragment="..")
        self.refused(f"SELECT * FROM '{d}/a\\\\..\\\\..\\\\x.csv'", fragment="..")
        self.refused("SELECT * FROM '//etc/x.csv'", fragment="outside the allowed")
        self.refused("SELECT * FROM '//*'", fragment="outside the allowed")

    def test_symlink_inside_allowed_folder_cannot_escape(self):
        link = self.inp / "out_link"
        os.symlink(self.out, link)
        self.refused(f"SELECT * FROM '{link}/*.csv'", fragment="outside the allowed")
        self.refused(f"SELECT * FROM '{link}/x.csv'", fragment="outside the allowed")

    def test_wildcard_cannot_reach_a_symlinked_folder_outside_the_allowed_folder(self):
        secret = self.root / "secret"
        secret.mkdir()
        (secret / "passwd.csv").write_text("x\n")
        os.symlink(secret, self.inp / "lnk")
        self.refused(f"SELECT * FROM '{self.inp}/*/passwd.csv'", fragment="outside the allowed")
        self.refused(f"SELECT * FROM read_csv('{self.inp}/*/passwd.csv')", fragment="outside the allowed")
        self.refused(f"SELECT * FROM '{self.inp}/*/*.csv'", fragment="outside the allowed")
        self.refused(f"SELECT * FROM '{self.inp}/**/passwd.csv'", fragment="**")

    def test_wildcard_in_last_segment_cannot_match_a_symlinked_file(self):
        target = self.root / "outside.csv"
        target.write_text("x\n")
        os.symlink(target, self.inp / "leak.csv")
        self.refused(f"SELECT * FROM '{self.inp}/*.csv'", fragment="outside the allowed")
        self.refused(f"SELECT * FROM '{self.inp}/l*.csv'", fragment="outside the allowed")

    def test_wildcard_inside_the_allowed_folder_still_passes(self):
        (self.inp / "sub").mkdir()
        (self.inp / "sub" / "x.csv").write_text("1\n")
        self.assertEqual(self.judge(f"SELECT * FROM '{self.inp}/*/x.csv'"), "SELECT")
        self.assertEqual(self.judge(f"SELECT * FROM '{self.inp}/*.csv'"), "SELECT")

    def test_scheme_text_outside_a_path_position_is_allowed(self):
        self.assertEqual(self.judge("SELECT * FROM t WHERE c = 'ICD10CM:E11.9'"), "SELECT")
        self.assertEqual(self.judge("SELECT 'Note: ok' AS n, 'SNOMED:44054006' AS code"), "SELECT")
        self.assertEqual(self.judge("SELECT 'LOINC:2160-0' AS code FROM t"), "SELECT")

    def test_scheme_text_in_a_path_position_is_refused(self):
        self.refused("SELECT * FROM 'file:x'", fragment="scheme")
        self.refused("SELECT * FROM read_csv('file:x')", fragment="scheme")
        self.refused("SELECT 'file:x.csv' AS f", fragment="scheme")
        self.refused("SELECT * FROM t JOIN 'a:x' USING (id)", fragment="scheme")

    def test_traversal_spellings_are_refused(self):
        d = self.inp
        self.refused(f"SELECT * FROM '{d}/ ../x.csv'", fragment="..")
        self.refused(f"SELECT * FROM '{d}/\t../x.csv'", fragment="..")
        self.refused(f"SELECT * FROM '{d}/%2e%2e/x.csv'", fragment="..")
        self.refused(f"SELECT * FROM '{d}/%2E%2E/x.csv'", fragment="..")
        self.refused(f"SELECT * FROM '{d}/**'", fragment="**")
        self.refused(f"SELECT * FROM '{d}/**/x.csv'", fragment="**")

    def test_export_cannot_write_through_a_symlink_in_the_output_folder(self):
        p = self.inp / "a.csv"
        p.write_text("a\n")
        os.symlink(self.root / "elsewhere.csv", self.out / "link.csv")
        self.refused(f"COPY (SELECT * FROM '{p}') TO '{self.out}/link.csv'", "export", "outside the output")
        os.symlink(p, self.out / "into_input.csv")
        self.refused(f"COPY (SELECT * FROM '{p}') TO '{self.out}/into_input.csv'", "export")

    def test_glob_with_empty_base_is_the_root_not_the_cwd(self):
        for sql in ("SELECT * FROM '/*.csv'", "SELECT * FROM '/*'", "SELECT * FROM read_csv('/*/*.csv')"):
            with self.assertRaises(sql_guard.Refused) as ctx:
                sql_guard.judge(sql, "read", [self.inp], self.out)
            self.assertIn("outside the allowed", ctx.exception.reason)

    def test_glob_prefix_is_judged_by_its_folder(self):
        self.assertEqual(self.judge(f"SELECT * FROM '{self.inp}/*.csv'"), "SELECT")
        self.assertEqual(self.judge(f"SELECT * FROM '{self.inp}/part*/x.parquet'"), "SELECT")
        self.refused(f"SELECT * FROM '{self.inp}*/x.csv'", fragment="outside the allowed")

    def test_reader_path_is_always_checked_even_without_an_extension(self):
        self.refused("SELECT * FROM read_csv('passwd')", fragment="relative")
        self.refused("SELECT * FROM read_text('hosts')", fragment="relative")
        self.refused("SELECT * FROM read_blob('secret')", fragment="relative")
        self.refused("SELECT * FROM read_csv(['ok_a', 'ok_b'])", fragment="relative")
        self.refused(f"SELECT * FROM read_csv('{self.root}/passwd')", fragment="outside the allowed")
        self.refused(f"SELECT * FROM read_text('{self.root}/hosts')", fragment="outside the allowed")
        self.refused(f"SELECT * FROM read_blob('{self.root}/secret')", fragment="outside the allowed")
        self.refused(f"SELECT * FROM read_csv(['{self.inp}/ok_a', '{self.root}/ok_b'])", fragment="outside the allowed")
        self.refused("SELECT * FROM read_csv('/etc/passwd')", fragment="outside the allowed")
        self.assertEqual(self.judge(f"SELECT * FROM read_csv('{self.inp}/plain')"), "SELECT")

    def test_more_file_and_database_readers_are_judged(self):
        self.refused("SELECT * FROM st_read(concat('a', 'b'))", fragment="built while")
        self.refused("SELECT * FROM postgres_query('db', 'select 1')", fragment="not allowed")
        self.refused("SELECT * FROM iceberg_metadata(path_col)", fragment="built while")
        self.refused("SELECT * FROM delta_scan(path_col)", fragment="built while")
        self.refused("SELECT * FROM st_read('/etc/x.shp')", fragment="outside the allowed")

    def test_control_characters_refused_even_inside_strings(self):
        self.refused(f"SELECT * FROM '{self.inp}/a.csv\x00/../../etc/x.csv'", fragment="control character")
        self.refused("SELECT 'a\x07b'", fragment="control character")
        self.assertEqual(self.judge("SELECT 'a\tb'"), "SELECT")


    def test_json_serialized_sql_is_refused(self):
        # DuckDB runs SQL held in a string through these, so the path check above
        # would never see the inner reader.
        inner = "select a from read_csv(''/etc/passwd'')"
        self.refused(f"SELECT * FROM json_execute_serialized_sql(json_serialize_sql('{inner}'))", fragment="JSON_EXECUTE_SERIALIZED_SQL")
        self.refused("SELECT * FROM json_execute_serialized_sql('{}')", fragment="JSON_EXECUTE_SERIALIZED_SQL")
        self.refused("SELECT * FROM json_deserialize_sql('{}')", fragment="JSON_DESERIALIZE_SQL")
        self.refused('SELECT * FROM "json_execute_serialized_sql"(\'{}\')', fragment="JSON_EXECUTE_SERIALIZED_SQL")

    def test_metadata_table_functions_are_refused(self):
        self.refused("SELECT * FROM duckdb_secrets()", fragment="DUCKDB_SECRETS")
        self.refused("SELECT * FROM duckdb_settings()", fragment="DUCKDB_SETTINGS")
        self.refused("SELECT * FROM pragma_table_info('t')", fragment="PRAGMA_TABLE_INFO")
        self.refused('SELECT * FROM "duckdb_extensions"()', fragment="DUCKDB_EXTENSIONS")

    def test_table_functions_outside_the_allowlist_are_refused(self):
        self.refused("SELECT * FROM some_unknown_function(1)", fragment="not on the allowed list")
        self.refused("SELECT * FROM t JOIN some_unknown_function(1) ON true", fragment="not on the allowed list")
        self.refused("SELECT * FROM (some_unknown_function(1))", fragment="not on the allowed list")
        self.refused("SELECT * FROM t, some_unknown_function(1)", fragment="not on the allowed list")
        self.refused("SELECT * FROM t WHERE x IN (SELECT y FROM t2, some_unknown_function(1))", fragment="not on the allowed list")

    def test_documented_table_functions_still_pass(self):
        # range and generate_series were allowed before; no documented example uses them,
        # so they are refused now (see test_an_unlisted_function_in_a_select_list_is_refused).
        self.assertEqual(self.judge("SELECT * FROM unnest([1, 2])"), "SELECT")
        self.assertEqual(self.judge("SELECT count(*) FROM unnest([1, 2]) AS r(x)"), "SELECT")
        self.assertEqual(self.judge("SELECT * FROM t, unnest([1, 2]) AS r(x)"), "SELECT")
        self.assertEqual(self.judge("SELECT upper(a), lower(c) FROM unnest(['a']) AS r(a)"), "SELECT")
        self.assertEqual(self.judge("SELECT * FROM unnest([1, 2]) AS r(x) WHERE x IN (1, length('ab'))"), "SELECT")


SKILL_DIR = Path(__file__).resolve().parent.parent
DOC_FILES = [SKILL_DIR / "SKILL.md"] + sorted((SKILL_DIR / "references").glob("*.md"))

# These test sets were copied by hand from DuckDB v2.0.1 (8d78114e90a53823803660bf821f6073ac87da8c):
# src/parser/peg/grammar/keywords/{reserved_keyword,column_name_keyword}.list.
# The syntax words were also reviewed against v1.5.6 (069cc9f9), using
# third_party/libpg_query/include/parser/kwlist.hpp as text.
# The tests compare the guard to the hand copies. They do not query DuckDB.
DUCKDB_RESERVED = set("""
ALL ANALYSE ANALYZE AND ANY ARRAY AS ASC ASYMMETRIC BOTH CASE CAST CHECK COLLATE COLUMN
CONSTRAINT CREATE DEFAULT DEFERRABLE DESC DESCRIBE DISTINCT DO ELSE END EXCEPT FALSE FETCH
FOR FOREIGN FROM GROUP HAVING QUALIFY IN INITIALLY INTERSECT INTO LAMBDA LATERAL LEADING
LIMIT NOT NULL OFFSET ON ONLY OR ORDER PIVOT PIVOT_WIDER PIVOT_LONGER PLACING PRIMARY
REFERENCES RETURNING SELECT SHOW SOME SUMMARIZE SYMMETRIC TABLE THEN TO TRAILING TRUE UNION
UNIQUE UNPIVOT USING VARIADIC WHEN WHERE WINDOW WITH
""".split())
DUCKDB_COLUMN_NAME = set("""
BETWEEN BIGINT BIT BOOLEAN CHAR CHARACTER COALESCE COLUMNS DEC DECIMAL EXISTS EXTRACT FLOAT
GENERATED GROUPING GROUPING_ID INOUT INT INTEGER INTERVAL MAP NATIONAL NCHAR NONE NULLIF
NUMERIC OUT OVERLAY POSITION PRECISION REAL ROW SETOF SMALLINT SUBSTRING STRUCT TIME
TIMESTAMP TREAT TRIM TRY_CAST TUPLE VALUES VARCHAR XMLATTRIBUTES XMLCONCAT XMLELEMENT
XMLEXISTS XMLFOREST XMLNAMESPACES XMLPARSE XMLPI XMLROOT XMLSERIALIZE XMLTABLE
""".split())


def documented_sql_blocks():
    """The fenced ```sql blocks, one statement or one expression line at a time."""
    out = []
    for path in DOC_FILES:
        for block in re.findall(r"^```sql\n(.*?)^```$", path.read_text(encoding="utf-8"), flags=re.M | re.S):
            code = "\n".join(line.split("--")[0] for line in block.splitlines())
            first = re.match(r"\s*([A-Za-z]+)", code).group(1).upper()
            if first in sql_guard.READ_FIRST:
                out += [s.strip() for s in block.split(";") if s.strip()]
            else:
                for line in block.splitlines():
                    expr = line.split("--")[0].strip()
                    if expr:
                        out.append(f"SELECT {expr} FROM t")
    return out


# The calls the tables in references/ document, written as whole statements.
DOCUMENTED_STATEMENTS = [
    "SELECT * FROM read_csv('/data/in/file.csv', delim = '\\t', header = true, all_varchar = true)",
    "SELECT * FROM read_parquet('/data/in/file.parquet')",
    "SELECT * FROM read_parquet('/data/in/dir/part-*.parquet', filename = true, union_by_name = true)",
    "SELECT * FROM read_json('/data/in/file.jsonl', format = 'newline_delimited')",
    "SELECT * FROM read_xlsx('/data/in/file.xlsx', sheet = 'Sheet1', header = true)",
    "SELECT * FROM read_csv('/data/in/file.csv', store_rejects = true)",
    "SELECT a, count(*) FROM t GROUP BY ALL ORDER BY ALL",
    "SELECT * EXCLUDE (note, free_text) FROM t",
    "SELECT * REPLACE (upper(site) AS site) FROM t",
    "SELECT * EXCLUDE (note) REPLACE (upper(site) AS site) FROM t",
    "SELECT min(COLUMNS('^lab_')) FROM t",
    "SELECT * FROM a UNION ALL BY NAME SELECT * FROM b",
    "SELECT * FROM t USING SAMPLE 1000 ROWS",
    "SELECT * FROM t LIMIT 10%",
    "SELECT count() FROM t",
    "SELECT max(value, 3), arg_max(id, value, 3) FROM t",
    "SELECT DISTINCT ON (person_id) * FROM t ORDER BY person_id, visit_date",
    "SELECT price * qty AS total, total * 0.2 AS tax FROM t",
    "SELECT a // b, try_cast(x AS INTEGER) FROM t",
    "SELECT * FROM t WHERE x ILIKE '%term%' OR regexp_matches(x, 'pattern')",
    "SELECT unnest(list_col), list_col[1], struct_col.field FROM t",
    "SELECT * FROM a ASOF JOIN b ON a.id = b.id AND a.t >= b.t",
    "FROM t UNPIVOT (v FOR k IN (a, b))",
    "SELECT * FROM t WHERE NOT EXISTS (SELECT 1 FROM b WHERE b.id = t.id)",
    "SELECT 100.0 * n / sum(n) OVER (), NULLIF(a, 0) FROM t",
    "SELECT lag(v) OVER (PARTITION BY id ORDER BY d), lead(v) OVER (PARTITION BY id ORDER BY d), rank() OVER (ORDER BY v) FROM t",
    "SELECT count(*) FILTER (WHERE outcome = 'yes') FROM cohort GROUP BY site",
    "SELECT sum(CASE WHEN outcome = 'yes' THEN 1 ELSE 0 END) FROM cohort",
    "SELECT avg(x), median(x), quantile_cont(x, 0.9), stddev_samp(x), round(avg(x), 2) FROM t",
    "SELECT a || b, concat(a, b), coalesce(x, 0), if(c, a, b), now(), current_date FROM t",
    "SELECT date_diff('day', a, b), d + INTERVAL 30 DAY, year(d), month(d), extract(year FROM d) FROM t",
    "SELECT CAST(x AS DATE), try_cast(x AS DATE), length(s), strpos(s, sub), substring(s, 1, 3) FROM t",
    "SELECT string_agg(x, ','), uuid(), lower(a) = lower(b) FROM t",
    "SELECT * FROM t CROSS JOIN LATERAL (SELECT 1 AS x)",
    "SELECT * FROM t LIMIT 5 OFFSET 10",
]


class FunctionAllowlistTests(GuardBase):
    """Every call must name a function on FUNCTIONS_ALLOWED, wherever it sits."""

    def test_lateral_metadata_functions_are_refused(self):
        self.refused('SELECT * FROM unnest([1]) AS u(x), LATERAL "duckdb_secrets"()', fragment="DUCKDB_SECRETS")
        self.refused("SELECT * FROM unnest([1]) AS u(x), LATERAL duckdb_secrets()", fragment="DUCKDB_SECRETS")
        self.refused('SELECT * FROM t CROSS JOIN LATERAL "pragma_database_list"()', fragment="PRAGMA_DATABASE_LIST")
        self.refused("SELECT * FROM t, LATERAL pragma_table_info('t')", fragment="PRAGMA_TABLE_INFO")
        self.refused('from range(1) t, lateral "duckdb_secrets"()')
        self.refused("SELECT * FROM unnest([1]) AS u(x), LATERAL some_unknown_function(1)", fragment="not on the allowed list")

    def test_quoted_catalog_names_are_refused_with_or_without_a_call(self):
        self.refused('SELECT "pragma_database_list"()', fragment="PRAGMA_DATABASE_LIST")
        self.refused('SELECT * FROM "pragma_database_list"', fragment="PRAGMA_DATABASE_LIST")
        self.refused('SELECT * FROM "DuckDB_Settings"()', fragment="DUCKDB_SETTINGS")
        self.refused('SELECT * FROM "duckdb_views"', fragment="DUCKDB_VIEWS")
        self.refused("SELECT * FROM pg_settings", fragment="PG_SETTINGS")
        self.refused("SELECT * FROM information_schema.tables", fragment="INFORMATION_SCHEMA")
        self.refused('SELECT * FROM "main.duckdb_secrets"', fragment="DUCKDB_SECRETS")

    def test_schema_and_catalog_qualified_calls_are_refused(self):
        self.refused("SELECT * FROM main.duckdb_secrets()", fragment="DUCKDB_SECRETS")
        self.refused("SELECT * FROM system.main.duckdb_settings()")
        self.refused('SELECT * FROM "system"."main"."duckdb_settings"()', fragment="DUCKDB_SETTINGS")
        self.refused('SELECT * FROM "main"."duckdb_secrets"()', fragment="DUCKDB_SECRETS")
        self.refused("SELECT * FROM pg_catalog.pg_settings", fragment="PG_")
        self.refused("SELECT main.count(*) FROM t", fragment="COUNT")
        self.refused("SELECT x.upper() FROM t", fragment="UPPER")

    def test_a_comment_or_space_between_name_and_parenthesis_does_not_hide_a_call(self):
        self.refused('SELECT * FROM t, LATERAL "duckdb_secrets" -- note\n()', fragment="DUCKDB_SECRETS")
        self.refused("SELECT current_setting -- note\n('memory_limit')", fragment="CURRENT_SETTING")
        self.refused("SELECT abs -- note\n (1) FROM t", fragment="ABS")
        self.refused("SELECT abs\n\t (1) FROM t", fragment="ABS")

    def test_names_are_judged_in_any_case(self):
        self.refused("SELECT Current_Setting('threads')", fragment="CURRENT_SETTING")
        self.refused('SELECT "DuCkDb_SeCrEtS"()', fragment="DUCKDB_SECRETS")
        self.refused("SELECT AbS(1) FROM t", fragment="ABS")
        self.refused('SELECT "Load_Extension"(\'x\')', fragment="LOAD_EXTENSION")

    def test_an_unlisted_function_in_a_select_list_is_refused(self):
        self.refused("SELECT abs(x) FROM t", fragment="ABS")
        self.refused("SELECT f(a, b) FROM t", fragment="not on the allowed list")
        self.refused("SELECT getvariable('x')", fragment="GETVARIABLE")
        self.refused("SELECT a FROM t WHERE x = chr(47)", fragment="CHR")
        self.refused("SELECT a FROM t ORDER BY random()", fragment="RANDOM")
        self.refused(f"SELECT * FROM read_text('{self.inp}/a.txt')", fragment="READ_TEXT")
        self.refused("SELECT * FROM range(3)", fragment="RANGE")
        self.refused("SELECT * FROM generate_series(1, 3)", fragment="GENERATE_SERIES")
        self.refused('SELECT "in"(1)', fragment="not on the allowed list")

    def test_settings_and_extension_functions_are_refused_wherever_they_appear(self):
        self.refused("SELECT current_setting('memory_limit')", fragment="CURRENT_SETTING")
        self.refused("SELECT 1 WHERE current_setting('threads') = '4'", fragment="CURRENT_SETTING")
        self.refused('SELECT "current_setting"(\'threads\')', fragment="CURRENT_SETTING")
        self.refused("SELECT current_setting FROM t", fragment="CURRENT_SETTING")
        self.refused("SELECT load_extension('x')", fragment="LOAD_EXTENSION")
        self.refused("SELECT * FROM t, LATERAL load_extension('x')", fragment="LOAD_EXTENSION")
        self.refused("SELECT which_secret('x', 'y')", fragment="WHICH_SECRET")

    def test_the_lexer_reads_the_query_as_duckdb_does(self):
        # DuckDB ends a -- comment at a carriage return as well as a newline.
        self.refused("SELECT 1 -- note\r, abs(1)", fragment="ABS")
        self.refused("SELECT 1 -- note\r, current_setting('threads')", fragment="CURRENT_SETTING")
        # A number glued to a word is two tokens to DuckDB.
        self.refused("SELECT 1current_setting('threads')")
        self.refused("SELECT 1.upper() FROM t")
        # Backticks quote names in DuckDB 2.
        self.refused("SELECT `abs`(1)", fragment="backtick")
        self.refused(f"SELECT * FROM `{self.root}/secret.csv`", fragment="backtick")
        # U&"..." spells a name with escapes.
        self.refused('SELECT * FROM U&"\\0070ragma_database_list"', fragment="Unicode escape")
        # DuckDB 1.x joins two strings split by a newline into one.
        with self.assertRaises(sql_guard.Refused) as ctx:
            sql_guard.judge(f"SELECT * FROM '{self.inp}'\n'side/x.csv'", "read", [self.inp], self.out)
        self.assertIn("two strings", ctx.exception.reason)
        # A parenthesis right after a value is not a call the guard can name.
        self.refused("SELECT 'a'(1)")
        self.refused("SELECT (1)(2)")

    def test_syntax_words_before_a_parenthesis_are_not_calls(self):
        self.assertEqual(self.judge("SELECT * FROM unnest([1, 2]) AS u(x)"), "SELECT")
        self.assertEqual(self.judge("SELECT CAST(x AS DECIMAL(10, 2)) FROM t"), "SELECT")
        self.assertEqual(self.judge("WITH a AS (SELECT 1 AS x) SELECT x FROM a WHERE x IN (1, 2) AND (x > 0 OR NOT (x < 0))"), "WITH")
        self.assertEqual(self.judge("SELECT * FROM t ORDER BY (a + b)"), "SELECT")
        self.assertEqual(self.judge("SELECT * FROM t WHERE x BETWEEN (1) AND (2)"), "SELECT")
        self.assertEqual(self.judge("VALUES (1, 'a'), (2, 'b')"), "VALUES")

    def test_syntax_words_are_syntax_only_where_duckdb_reads_them_so(self):
        self.refused("SELECT 2 * replace(s, 'a', 'b') FROM t", fragment="REPLACE")
        self.refused("SELECT x, filter([1], y -> y > 0) FROM t", fragment="FILTER")
        self.refused("SELECT over(1)", fragment="OVER")
        self.refused("SELECT by(1)", fragment="BY")
        self.refused("SELECT * FROM t JOIN (SELECT 1) AS s ON true", fragment="JOIN")
        self.refused("SELECT * FROM unnest([1, 2]) u(x)", fragment="U")
        self.refused("WITH t(a) AS (SELECT 1) SELECT * FROM t", fragment="T")
        self.refused("SELECT x::DECIMAL(10, 2) FROM t", fragment="DECIMAL")

    def test_previously_closed_probes_are_still_refused(self):
        for sql, fragment in (
            ("SELECT * FROM json_execute_serialized_sql('{}')", "JSON_EXECUTE_SERIALIZED_SQL"),
            ('SELECT * FROM "json_deserialize_sql"(\'{}\')', "JSON_DESERIALIZE_SQL"),
            ("SELECT * FROM query('select 1')", "QUERY"),
            ("SELECT * FROM query_table('t')", "QUERY_TABLE"),
            ("SELECT getenv('HOME')", "GETENV"),
            ("SELECT * FROM read_csv(concat(chr(47), 'etc'))", "built while"),
            ("SELECT * FROM postgres_query('db', 'select 1')", "not allowed"),
            ("SELECT * FROM duckdb_secrets()", "DUCKDB_SECRETS"),
            ("SELECT * FROM pragma_table_info('t')", "PRAGMA_TABLE_INFO"),
            ("SELECT * FROM t JOIN some_unknown_function(1) ON true", "not on the allowed list"),
            ("SELECT * FROM t, some_unknown_function(1)", "not on the allowed list"),
            ("SELECT * FROM (some_unknown_function(1))", "not on the allowed list"),
            ("SELECT * FROM t WHERE x IN (SELECT y FROM t2, some_unknown_function(1))", "not on the allowed list"),
            ("SELECT * FROM '/etc/hosts.csv'", "outside the allowed"),
            ("SELECT * FROM read_csv('file:/etc/passwd')", "scheme"),
        ):
            with self.subTest(sql=sql):
                self.refused(sql, fragment=fragment)

    def test_a_refusal_names_the_function(self):
        with self.assertRaises(sql_guard.Refused) as ctx:
            self.judge("SELECT levenshtein(a, b) FROM t")
        self.assertIn("LEVENSHTEIN", ctx.exception.reason)


# '@IN@/a.csv' is inside the input folder (the tests read paths against the folder above
# it). 'x/etc/passwd' is not path-like on its own, so only the reader check can catch a
# query that slices or joins it into /etc/passwd while it runs.
LIST_BYPASSES = (
    "select * from read_csv(['@IN@/a.csv'] || ['x/etc/passwd'][1:])",
    "select * from read_csv(['@IN@/a.csv'] || [('x/etc/passwd')[2:]])",
    "select * from read_csv(['@IN@/a.csv'] || [substring('x/etc/passwd',2)])",
    "select * from read_csv(['@IN@/a.csv']::VARCHAR[] || ['x/etc/hosts'])",
    "select * from read_csv(['@IN@/a.csv'][1:])",
    "select * from read_csv(['@IN@/a.csv'] -- c\n|| ['x/etc/passwd'][1:])",
    "select * from read_parquet(['@IN@/a.csv'] || ['x/etc/passwd'][1:])",
    "select * from read_xlsx(['@IN@/a.csv'] || ['x/etc/passwd'][1:])",
    "select * from read_json(['@IN@/a.csv'] || ['x/etc/passwd'][1:])",
    "select * from \"READ_CSV\"(['@IN@/a.csv'] || ['x/etc/passwd'][1:])",
    "select * from \"read_csv\" (['@IN@/a.csv'] || ['x/etc/passwd'][1:])",
    "select * from read_csv(['@IN@/a.csv']) as a, read_csv(['@IN@/a.csv'] || ['x/etc/passwd'][1:]) as b",
)

# A second positional argument is not a named option, so the guard cannot say what
# DuckDB would do with it.
SECOND_POSITIONAL = (
    "select * from read_csv('@IN@/a.csv', ['x/etc/passwd'][2:])",
    "select * from read_csv(['@IN@/a.csv'], 'x/etc/passwd')",
    "select * from read_csv(['@IN@/a.csv'], ['x/etc/passwd'][2:])",
    "select * from read_csv('@IN@/a.csv', substring('x/etc/passwd', 2))",
    "select * from read_csv('@IN@/a.csv', header = true, 'x/etc/passwd')",
)

# Catalog, settings and secret names written as single-quoted text. DuckDB reads a text
# in a FROM, JOIN or DESCRIBE position as a table name, so these name the same objects
# the bare words do.
STRING_CATALOG_NAMES = (
    "select * from 'duckdb_secrets'",
    "select * from 'information_schema.tables'",
    "select * from 'main.duckdb_settings'",
    "select * from 'system.main.duckdb_settings'",
    "select * from 'sqlite_master'",
    "select * from 'DUCKDB_SECRETS'",
    "select * from 'DuckDB_Secrets'",
    "select * from ' duckdb_secrets '",
    "select * from 'pragma_database_list'",
    "select * from 'pg_catalog.pg_settings'",
    "from 'duckdb_secrets'",
    "select * from t join 'duckdb_secrets' on true",
    "select * from t, 'pg_settings'",
    "select * from t, lateral 'duckdb_secrets'",
    "select * from $$duckdb_secrets$$",
    "select * from $x$information_schema.tables$x$",
    "select 'current_setting' as n",
)


class ReaderArgumentTests(GuardBase):
    """A reader's first argument is exactly one quoted path or one bracketed list of
    quoted paths, and every later argument is a named option."""

    def setUp(self):
        super().setUp()
        (self.inp / "a.csv").write_text("x\n1\n")
        (self.inp / "b.csv").write_text("x\n2\n")

    def test_a_list_of_paths_cannot_be_extended_sliced_or_cast(self):
        for sql in LIST_BYPASSES:
            with self.subTest(sql=sql):
                self.refused(sql, fragment="built while")

    def test_the_list_bypass_is_refused_in_export_mode(self):
        for sql in LIST_BYPASSES:
            with self.subTest(sql=sql):
                self.refused(f"COPY ({sql}) TO '{self.out}/r.csv'", "export", "built while")

    def test_a_second_positional_argument_is_refused(self):
        for sql in SECOND_POSITIONAL:
            with self.subTest(sql=sql):
                self.refused(sql, fragment="named option")

    def test_a_single_path_followed_by_an_operator_is_refused(self):
        for sql in (
            "select * from read_csv('@IN@/a.csv' || 'x')",
            "select * from read_csv('@IN@/a.csv'::VARCHAR)",
            "select * from read_csv('@IN@/a.csv'[1:])",
            "select * from read_csv()",
            "select * from read_csv([])",
            "select * from read_csv(['@IN@/a.csv',])",
        ):
            with self.subTest(sql=sql):
                self.refused(sql, fragment="built while")

    def test_plain_paths_lists_and_named_options_still_pass(self):
        for sql in (
            "select * from read_csv('@IN@/a.csv')",
            "select * from read_csv(['@IN@/a.csv'])",
            "select * from read_csv(['@IN@/a.csv', '@IN@/b.csv'], header = true, union_by_name = true)",
            "select * from read_csv('@IN@/a.csv', header := true, delim = ',')",
            "select * from read_csv('@IN@/a.csv', names = ['x'], types = {'x': 'INTEGER'})",
            "select * from \"READ_CSV\"('@IN@/a.csv', all_varchar = true)",
            "select * from read_parquet(['@IN@/a.csv', '@IN@/b.csv'])",
            "select * from read_csv(['@IN@/a.csv']) as a, read_csv(['@IN@/b.csv']) as b",
        ):
            with self.subTest(sql=sql):
                self.assertEqual(self.judge(sql), "SELECT")
        self.assertEqual(self.judge(f"COPY (select * from read_csv(['@IN@/a.csv', '@IN@/b.csv'])) TO '{self.out}/r.csv'", "export"), "COPY")

    def test_every_path_in_a_list_is_still_checked(self):
        self.refused("select * from read_csv(['@IN@/a.csv', '/etc/passwd'])", fragment="outside the allowed")
        self.refused("select * from read_csv(['@IN@/a.csv', '@IN@/../../x.csv'])", fragment="..")


class StringNameTests(GuardBase):
    """Catalog, settings, secret and extension names are refused in single-quoted and
    dollar-quoted text too, judged part by part like a double-quoted name."""

    def test_catalog_names_written_as_text_are_refused(self):
        for sql in STRING_CATALOG_NAMES:
            with self.subTest(sql=sql):
                self.refused(sql, fragment="quoted text")

    def test_catalog_names_written_as_text_are_refused_in_export_mode(self):
        self.refused(f"COPY (from 'duckdb_secrets') TO '{self.out}/r.csv'", "export", "quoted text")
        self.refused(f"COPY (select * from 'information_schema.tables') TO '{self.out}/r.csv'", "export", "quoted text")

    def test_the_refusal_does_not_echo_the_text(self):
        with self.assertRaises(sql_guard.Refused) as ctx:
            self.judge("select * from t where note = 'pg_ZQX_private_77'")
        self.assertNotIn("ZQX", ctx.exception.reason)
        self.assertNotIn("zqx", ctx.exception.reason.lower())

    def test_ordinary_text_and_paths_still_pass(self):
        (self.inp / "a.csv").write_text("x\n1\n")
        (self.inp / "duckdb_export.csv").write_text("x\n1\n")
        for sql in (
            "select * from '@IN@/a.csv'",
            "select * from '@IN@/a.csv'",
            "select * from '@IN@/duckdb_export.csv'",
            "select 'duckdb is fast' as note",
            "select 'see pg_settings for details.' as note",
            "select * from t where code = 'ICD10CM:E11.9'",
        ):
            with self.subTest(sql=sql):
                self.assertEqual(self.judge(sql), "SELECT")

    def test_a_file_named_like_a_catalog_object_is_read_with_its_folder(self):
        (self.inp / "duckdb_export.csv").write_text("x\n1\n")
        with self.assertRaises(sql_guard.Refused) as ctx:
            sql_guard.judge("select * from 'duckdb_export.csv'", "read", [self.inp], self.out)
        self.assertIn("quoted text", ctx.exception.reason)
        self.assertEqual(sql_guard.judge(f"select * from '{self.inp}/duckdb_export.csv'", "read", [self.inp], self.out), "SELECT")


class RelativePathTests(GuardBase):
    """A relative path is refused wherever it sits, whatever folder the guard runs in:
    DuckDB reads it against its own folder, which the guard cannot see. Each case runs the
    guard's command line from inside the input folder, where the old guard read a relative
    path against its own folder and passed it."""

    def setUp(self):
        super().setUp()
        (self.inp / "a.csv").write_text("x\n1\n")
        (self.inp / "sub").mkdir()
        (self.inp / "sub" / "a.csv").write_text("x\n1\n")

    def test_a_relative_reader_path_is_refused_from_inside_the_input_folder(self):
        for sql in (
            "SELECT * FROM 'a.csv'",
            'SELECT * FROM "a.csv"',
            "SELECT * FROM read_csv('a.csv')",
            "SELECT * FROM read_parquet(['a.csv'])",
            f"SELECT * FROM read_csv(['{self.inp}/a.csv', 'a.csv'])",
            "SELECT * FROM './a.csv'",
            "SELECT * FROM 'sub/a.csv'",
            "SELECT * FROM '*.csv'",
            "SELECT * FROM 'a*.csv'",
            "SELECT * FROM t, 'a.csv'",
        ):
            with self.subTest(sql=sql):
                code, out = self.run_main(sql)
                self.assertEqual(code, sql_guard.EXIT_REFUSED, out)
                self.assertIn("relative", out["reason"])

    def test_the_absolute_spelling_passes(self):
        code, out = self.run_main(f"SELECT * FROM '{self.inp}/a.csv'")
        self.assertEqual((code, out["ok"]), (0, True), out)

    def test_a_relative_export_destination_is_refused_from_inside_the_output_folder(self):
        code, out = self.run_main(f"COPY (SELECT * FROM '{self.inp}/a.csv') TO 'r.csv'", mode="export", cwd=self.out)
        self.assertEqual(code, sql_guard.EXIT_REFUSED, out)
        self.assertIn("relative", out["reason"])
        code, out = self.run_main(f"COPY (SELECT * FROM '{self.inp}/a.csv') TO '{self.out}/r.csv'", mode="export", cwd=self.out)
        self.assertEqual((code, out["ok"]), (0, True), out)

    def test_folder_options_must_be_absolute_existing_folders(self):
        sql_file = self.root / "q.sql"
        sql_file.write_text(f"SELECT * FROM '{self.inp}/a.csv'", encoding="utf-8")
        cases = {
            "a file as --allow-dir": [str(sql_file), "--allow-dir", str(self.inp / "a.csv")],
            "a missing --allow-dir": [str(sql_file), "--allow-dir", str(self.root / "nowhere")],
            "a relative --allow-dir": [str(sql_file), "--allow-dir", "in"],
            "a missing --out-dir": [str(sql_file), "--mode", "export", "--allow-dir", str(self.inp), "--out-dir", str(self.root / "nowhere")],
            "a relative --out-dir": [str(sql_file), "--mode", "export", "--allow-dir", str(self.inp), "--out-dir", "out"],
        }
        for name, argv in cases.items():
            with self.subTest(case=name):
                before = os.getcwd()
                os.chdir(self.root)
                try:
                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        code = sql_guard.main(argv)
                finally:
                    os.chdir(before)
                self.assertEqual(code, sql_guard.EXIT_REFUSED, buf.getvalue())
                self.assertFalse(json.loads(buf.getvalue())["ok"])


# The two probes from the review of 90f167cb: with nested counting the guard read
# everything up to the last */ as comment, while a parser that does not nest ends the
# comment at the first */ and runs the call. Every block comment is refused now.
BLOCK_COMMENTS = (
    "select 1 /* /* */ , duckdb_secrets() -- */",
    'select 1 /* /* */ , (select * from read_csv("/etc/passwd")) -- */',
    "/* x */ select 1",
    "select 1 /* x */",
    "select /**/ 1",
    "select 1 /* not closed",
    "select 1 /* a\nb */ from t",
    "select 1 -- see /* here",
    "select 1 -- note\n/* x */",
    "select count(*) from t where a = 1/*2*/",
)

# Names spelled with a character outside ASCII. Python's upper() leaves the Kelvin sign
# (U+212A) as it is, so "duc\u212adb_secrets" never matched the duckdb_ prefix; whether
# DuckDB folds it to k was not checked, so such a name is refused unless it is a path.
NON_ASCII_NAMES = (
    'select * from "duc\u212adb_secrets"',
    'select * from "DUC\u212aDB_SETTINGS"',
    'select * from "main"."duc\u212adb_secrets"',
    'select * from "main.duc\u212adb_secrets"',
    'select "caf\u00e9" from t',
    'select 1 as "\u212a"',
    'select * from t as "\u0442"',
)


class BlockCommentTests(GuardBase):
    """A /* outside a string or a quoted name is refused, even inside a -- comment."""

    def test_every_block_comment_is_refused(self):
        for sql in BLOCK_COMMENTS:
            with self.subTest(sql=sql):
                self.refused(sql, fragment="block comments are not allowed; use -- line comments")

    def test_a_block_comment_is_refused_in_export_mode(self):
        self.refused(f"COPY (select 1 /* /* */ , duckdb_secrets() -- */) TO '{self.out}/r.csv'", "export", "block comments")
        self.refused(f"COPY (select 1) TO '{self.out}/r.csv' /* x */", "export", "block comments")

    def test_line_comments_still_pass(self):
        for sql in ("select 1 -- note", "-- note\nselect 1", "select 1 -- a */ b", "select 1 --\n"):
            with self.subTest(sql=sql):
                self.assertEqual(self.judge(sql), "SELECT")

    def test_comment_marks_inside_strings_and_names_are_data(self):
        # A text holding / and * looks like a wildcard path, so it is judged as one: inside
        # the input folder it passes, and written relative it is refused as relative.
        self.assertEqual(self.judge("select '@IN@/a /* b */ c' as note"), "SELECT")
        self.assertEqual(self.judge("select $$@IN@/x /* text */ $$ as note"), "SELECT")
        self.refused("select $$ /* text */ $$ as note", fragment="relative")
        self.assertEqual(self.judge('select "@IN@/a/*b" from t'), "SELECT")
        self.refused("select 'a /* b */ c' as note", fragment="relative")
        self.refused('select "a/*b" from t', fragment="relative")


class NonAsciiNameTests(GuardBase):
    """A double-quoted name holding a character outside ASCII is refused unless it is a
    file path; a path keeps the path rules, and a single-quoted text stays data outside a
    table-name position (see NonAsciiTextNameTests)."""

    def test_a_non_ascii_quoted_name_is_refused(self):
        for sql in NON_ASCII_NAMES:
            with self.subTest(sql=sql):
                self.refused(sql, fragment="outside ASCII")

    def test_a_non_ascii_quoted_name_is_refused_in_export_mode(self):
        self.refused(f'COPY (select * from "duc\u212adb_secrets") TO \'{self.out}/r.csv\'', "export", "outside ASCII")

    def test_the_refusal_does_not_echo_the_name(self):
        with self.assertRaises(sql_guard.Refused) as ctx:
            self.judge('select "Zq\u00e9x_private" from t')
        self.assertNotIn("Zq", ctx.exception.reason)

    def test_a_non_ascii_quoted_path_keeps_the_path_rules(self):
        (self.inp / "caf\u00e9.csv").write_text("x\n1\n")
        self.assertEqual(self.judge(f'select * from "{self.inp}/caf\u00e9.csv"'), "SELECT")
        self.assertEqual(self.judge('select * from "@IN@/caf\u00e9.csv"'), "SELECT")
        self.refused('select * from "/etc/caf\u00e9.csv"', fragment="outside the allowed")
        self.refused('select * from "@IN@/../caf\u00e9.csv"', fragment="..")

    def test_non_ascii_text_and_ascii_names_still_pass(self):
        self.assertEqual(self.judge("select 'caf\u00e9' as note, 'K\u212a' as unit"), "SELECT")
        self.assertEqual(self.judge('select "note" from "my table" as "t"'), "SELECT")


# Single- and dollar-quoted texts with a character outside ASCII where DuckDB reads a text
# as a table name. Python's upper() leaves the Kelvin sign (U+212A) and the fullwidth i
# (U+FF49) outside ASCII, so none of these matched a refused name before; whether DuckDB
# folds them to k and i was not checked. (The dotless i and the long s upper-case to I and
# S in Python, so those spellings were already refused as catalog names.)
NON_ASCII_TEXT_NAMES = (
    "select * from 'duc\u212adb_secrets'",
    "from 'duc\u212adb_secrets'",
    "select * from 'DUC\u212aDB_SETTINGS'",
    "select * from 'main.duc\u212adb_secrets'",
    "select * from $$duc\u212adb_secrets$$",
    "select * from $q$duc\u212adb_secrets$q$",
    "select * from ('duc\u212adb_secrets')",
    "select * from (('duc\u212adb_secrets'))",
    "select * from t, 'duc\u212adb_secrets'",
    "select * from t as a, ('duc\u212adb_secrets')",
    "select * from t join 'duc\u212adb_secrets' on true",
    "select * from t cross join 'duc\u212adb_secrets'",
    "select * from t join u on t.id = u.id, 'duc\u212adb_secrets'",
    "select * from t join u using (id), 'duc\u212adb_secrets'",
    "select * from t, lateral 'duc\u212adb_secrets'",
    "select * from x: 'duc\u212adb_secrets'",
    "select * from t where exists (from '\uff49nformation_schema.tables')",
    "select * from t where x in (select y from u, 'duc\u212adb_secrets')",
    "select * from (table 'duc\u212adb_secrets')",
    "select * from (pivot 'duc\u212adb_secrets' on x)",
    "select * from main.'duc\u212adb_secrets'",
    "select distinct from 'duc\u212adb_secrets'",
    "select * from 'caf\u00e9'",
)

# The same characters as data: compared, listed, selected or passed to a function, outside
# a table-name position. These must keep passing.
NON_ASCII_TEXT_VALUES = (
    "select * from '@IN@/a.csv' where city = 'Z\u00fcrich'",
    "select * from '@IN@/a.csv' where city in ('Z\u00fcrich', 'Gen\u00e8ve')",
    "select * from '@IN@/a.csv' where city is distinct from 'Z\u00fcrich'",
    "select * from '@IN@/a.csv' where city is not distinct from 'Z\u00fcrich'",
    "select 'Z\u00fcrich' as city, '\u00b5g/mL' as unit from '@IN@/a.csv'",
    "from '@IN@/a.csv' select 'Z\u00fcrich', 'Gen\u00e8ve'",
    "select * from '@IN@/a.csv' as t join '@IN@/b.csv' as u on t.city = 'Z\u00fcrich' and u.city like 'Gen\u00e8%'",
    "select * from '@IN@/a.csv' as t join '@IN@/b.csv' as u on t.city in ('Z\u00fcrich') or upper(u.city) = upper('Gen\u00e8ve')",
    "select * from '@IN@/a.csv' as t join '@IN@/b.csv' as u on t.city = u.city and not t.city = 'Z\u00fcrich'",
    "select case when x = 1 then 'Z\u00fcrich' else 'Gen\u00e8ve' end from '@IN@/a.csv'",
    "select * from '@IN@/a.csv' where city = 'Z\u00fcrich' order by city",
    "select * from read_csv('@IN@/a.csv', delim = '\u00a6')",
    "select * from '@IN@/caf\u00e9.csv'",
    "select string_agg(city, '\u00b7') from '@IN@/a.csv' group by all",
    "select * from '@IN@/a.csv' union all select * from '@IN@/b.csv' where city = 'Z\u00fcrich'",
    "select [ 'Z\u00fcrich' ] as l, {'k': 'Gen\u00e8ve'} as s from '@IN@/a.csv'",
    "select * from '@IN@/a.csv' as t join '@IN@/b.csv' as u on t.l = ['Z\u00fcrich']",
)


class NonAsciiTextNameTests(GuardBase):
    """A single- or dollar-quoted text holding a character outside ASCII is refused where
    DuckDB could read it as a table name, unless it is a file path, and stays data
    elsewhere."""

    def test_a_non_ascii_text_in_a_table_name_position_is_refused(self):
        for sql in NON_ASCII_TEXT_NAMES:
            with self.subTest(sql=sql):
                self.refused(sql, fragment="outside ASCII")

    def test_a_non_ascii_text_in_a_table_name_position_is_refused_in_export_mode(self):
        self.refused(f"COPY (select * from 'duc\u212adb_secrets') TO '{self.out}/r.csv'", "export", "outside ASCII")
        self.refused(f"COPY (from '@IN@/a.csv', 'duc\u212adb_secrets') TO '{self.out}/r.csv'", "export", "outside ASCII")

    def test_the_refusal_does_not_echo_the_text(self):
        with self.assertRaises(sql_guard.Refused) as ctx:
            self.judge("select * from '@IN@/a.csv', 'Zq\u212ax_private'")
        self.assertIn("outside ASCII", ctx.exception.reason)
        self.assertNotIn("Zq", ctx.exception.reason)

    def test_a_non_ascii_text_as_data_still_passes(self):
        for sql in NON_ASCII_TEXT_VALUES:
            with self.subTest(sql=sql):
                self.assertEqual(self.judge(sql), sql.split()[0].upper())

    def test_a_non_ascii_text_path_keeps_the_path_rules(self):
        self.assertEqual(self.judge("select * from '@IN@/caf\u00e9.csv', '@IN@/d\u00e9j\u00e0.parquet'"), "SELECT")
        self.refused("select * from '/etc/caf\u00e9.csv'", fragment="outside the allowed")
        self.refused("select * from '@IN@/a.csv', '@IN@/../caf\u00e9.csv'", fragment="..")

    def test_from_list_ends_are_reserved_keywords_in_the_copied_lists(self):
        # A word that ends a FROM list must never be a table alias, or a later comma in the
        # list would be read as outside it. v1.5.6's kwlist.hpp also marks each RESERVED.
        self.assertEqual(sorted(sql_guard.FROM_LIST_ENDS - DUCKDB_RESERVED), [])


class AllowlistIsDocumentedTests(unittest.TestCase):
    def test_every_allowed_function_is_used_in_the_documented_examples(self):
        called = set()
        with patch.object(sql_guard, "judge_call", wraps=sql_guard.judge_call) as judge_call:
            for sql in documented_sql_blocks():
                sql_guard.check_calls(sql_guard.tokenize(sql))
            for call in judge_call.call_args_list:
                tokens, name_index = call.args
                called.add(tokens[name_index][1].upper())
        self.assertTrue(sql_guard.FUNCTIONS_ALLOWED)
        missing = sorted(sql_guard.FUNCTIONS_ALLOWED - called)
        self.assertEqual(missing, [], "allowed but never called in a fenced SQL example")

    def test_the_allowlist_is_exactly_this(self):
        # A change to the list is a change to what a query can reach: review it, then edit here.
        self.assertEqual(sorted(sql_guard.FUNCTIONS_ALLOWED), sorted([
            "READ_CSV", "READ_PARQUET", "READ_JSON", "READ_XLSX",
            "COUNT", "SUM", "MIN", "MAX", "ARG_MAX", "AVG", "MEDIAN", "QUANTILE_CONT", "STDDEV_SAMP", "STRING_AGG",
            "ROW_NUMBER", "RANK", "LAG", "LEAD",
            "COALESCE", "NULLIF", "IF", "CAST", "TRY_CAST", "EXTRACT", "ROUND", "UPPER", "LOWER", "LENGTH",
            "STRPOS", "SUBSTRING", "CONCAT", "REGEXP_MATCHES", "DATE_TRUNC", "DATE_DIFF", "YEAR", "MONTH",
            "STRPTIME", "STRFTIME", "NOW", "UUID",
            "UNNEST", "COLUMNS",
        ]))

    def test_no_allowed_function_carries_a_refused_name(self):
        for name in sql_guard.FUNCTIONS_ALLOWED:
            self.assertFalse(name.startswith(sql_guard.REFUSED_NAME_PREFIXES), name)
            self.assertNotIn(name, sql_guard.REFUSED_NAMES)
            self.assertNotIn(name, sql_guard.BANNED)

    def test_syntax_words_are_reserved_or_column_name_keywords_in_the_copied_lists(self):
        self.assertEqual(sorted(sql_guard.GRAMMAR_BEFORE_PAREN - (DUCKDB_RESERVED | DUCKDB_COLUMN_NAME)), [])

    def test_the_documented_sql_passes_the_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(os.path.realpath(tmp))
            inp, out = root / "in", root / "out"
            inp.mkdir()
            out.mkdir()
            statements = documented_sql_blocks() + DOCUMENTED_STATEMENTS
            self.assertGreater(len(documented_sql_blocks()), 8)
            for sql in statements:
                with self.subTest(sql=sql):
                    sql_guard.judge(sql.replace("/data/in/", f"{inp}/").replace("/data/out/", f"{out}/"), "read", [inp], out)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Tests for sql_guard.py. Run: python3 -I scripts/test_sql_guard.py
(from the skill folder). Uses invented folders under a temporary directory."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sql_guard  # noqa: E402


class GuardTests(unittest.TestCase):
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
        return sql_guard.judge(sql, mode, [self.inp], self.out, str(self.root))

    def refused(self, sql, mode="read", fragment=None):
        with self.assertRaises(sql_guard.Refused) as ctx:
            self.judge(sql, mode)
        if fragment:
            self.assertIn(fragment, ctx.exception.reason)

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
                sql_guard.judge(sql, "read", [self.inp], self.out, str(self.inp))
        with self.assertRaises(sql_guard.Refused):
            sql_guard.judge("COPY (SELECT 1) TO 'file:/x.csv'", "export", [self.inp], self.out, str(self.out))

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
                sql_guard.judge(sql, "read", [self.inp], self.out, str(self.inp))
            self.assertIn("outside the allowed", ctx.exception.reason)

    def test_glob_prefix_is_judged_by_its_folder(self):
        self.assertEqual(self.judge(f"SELECT * FROM '{self.inp}/*.csv'"), "SELECT")
        self.assertEqual(self.judge(f"SELECT * FROM '{self.inp}/part*/x.parquet'"), "SELECT")
        self.refused(f"SELECT * FROM '{self.inp}*/x.csv'", fragment="outside the allowed")

    def test_reader_path_is_always_checked_even_without_an_extension(self):
        self.refused("SELECT * FROM read_csv('passwd')", fragment="outside the allowed")
        self.refused("SELECT * FROM read_text('hosts')", fragment="outside the allowed")
        self.refused("SELECT * FROM read_blob('secret')", fragment="outside the allowed")
        self.refused("SELECT * FROM read_csv(['ok_a', 'ok_b'])", fragment="outside the allowed")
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

    def test_allowlisted_table_functions_still_pass(self):
        self.assertEqual(self.judge("SELECT * FROM range(3)"), "SELECT")
        self.assertEqual(self.judge("SELECT * FROM generate_series(1, 3)"), "SELECT")
        self.assertEqual(self.judge("SELECT * FROM unnest([1, 2])"), "SELECT")
        self.assertEqual(self.judge("SELECT count(*) FROM range(3) AS r(x)"), "SELECT")
        self.assertEqual(self.judge("SELECT * FROM t, range(3) AS r(x)"), "SELECT")
        self.assertEqual(self.judge("SELECT f(a, b), abs(c) FROM range(3) AS r(x)"), "SELECT")
        self.assertEqual(self.judge("SELECT * FROM range(3) AS r(x) WHERE x IN (1, abs(2))"), "SELECT")


if __name__ == "__main__":
    unittest.main()

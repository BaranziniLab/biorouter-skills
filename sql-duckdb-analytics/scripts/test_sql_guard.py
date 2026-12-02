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
        self.refused('SELECT * FROM "../x.parquet"', fragment="outside the allowed")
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


if __name__ == "__main__":
    unittest.main()

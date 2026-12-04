"""Tests for the sql-duckdb-analytics helper scripts.

Every folder, file name and statement here is invented. No test runs SQL or
needs DuckDB: the scripts under test only read a SQL file and print text.
"""

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SKILLS = Path(__file__).resolve().parents[2]
SCRIPTS = SKILLS / "sql-duckdb-analytics" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import make_prelude  # noqa: E402
import run_locked  # noqa: E402
import sandbox_selftest  # noqa: E402
import sql_guard  # noqa: E402


class Execd(Exception):
    """Raised in place of exec, so an in-process test never starts the command."""


class Sandbox(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(os.path.realpath(self._tmp.name))
        self.inp = base / "input"
        self.out = base / "output"
        self.inp.mkdir()
        self.out.mkdir()
        (self.inp / "visits.csv").write_text("a,b\n1,2\n")
        self.base = base

    def tearDown(self):
        self._tmp.cleanup()

    def guard(self, sql, *extra, mode="read", cwd=None):
        # @IN@ stands for the input folder: the guard refuses a relative path.
        path = self.base / "q.sql"
        path.write_text(sql.replace("@IN@", str(self.inp)), encoding="utf-8")
        done = subprocess.run(
            [sys.executable, "-I", str(SCRIPTS / "sql_guard.py"), str(path), "--mode", mode,
             "--allow-dir", str(self.inp), *extra],
            capture_output=True, text=True, check=False, cwd=cwd or self.base,
        )
        return done.returncode, json.loads(done.stdout)


class GuardRead(Sandbox):
    def ok(self, sql):
        code, out = self.guard(sql)
        self.assertEqual((code, out["ok"]), (0, True), out)

    def refused(self, sql, fragment=None):
        code, out = self.guard(sql)
        self.assertEqual((code, out["ok"]), (3, False), out)
        if fragment:
            self.assertIn(fragment, out["reason"])

    def test_accepts_plain_reads(self):
        self.ok("SELECT count(*) FROM '@IN@/visits.csv';")
        self.ok("FROM '@IN@/visits.csv' LIMIT 5")
        self.ok("WITH t AS (SELECT 1 AS x) SELECT * FROM t")
        self.ok("DESCRIBE FROM read_csv('@IN@/visits.csv', all_varchar = true)")
        self.ok("SUMMARIZE FROM '@IN@/visits.csv'")
        self.ok("EXPLAIN ANALYZE SELECT 1")
        self.ok("-- a comment\nSELECT 'a;b' AS text_with_semicolon;")
        self.ok("SELECT .5 + 1")

    def test_accepts_path_inside_input_folder_by_absolute_name(self):
        self.ok(f"SELECT * FROM '{self.inp}/visits.csv'")
        self.ok(f"SELECT * FROM read_csv('{self.inp}/*.csv')")

    def test_refuses_state_changes_and_loading(self):
        for sql in (
            "INSTALL httpfs", "LOAD httpfs", "ATTACH 'x.db'", "SET enable_external_access = true",
            "PRAGMA database_list", "CREATE TABLE t AS SELECT 1", "DROP TABLE t",
            "INSERT INTO t VALUES (1)", "COPY (SELECT 1) TO 'out.csv'", "CALL pragma_version()",
            "EXPORT DATABASE 'd'", "UPDATE t SET x = 1", "DELETE FROM t", "RESET threads",
        ):
            with self.subTest(sql=sql):
                self.refused(sql)

    def test_refuses_a_state_change_hidden_after_a_read_word(self):
        self.refused("WITH t AS (SELECT 1) INSERT INTO u SELECT * FROM t", "INSERT")
        self.refused("SELECT 1 -- x\n; DROP TABLE t", "more than one statement")
        self.refused("SELECT 1; SELECT 2", "more than one statement")

    def test_refuses_sql_built_from_a_string(self):
        self.refused("SELECT * FROM query('DROP TABLE t')", "QUERY")
        self.refused("SELECT * FROM query_table('t')", "QUERY_TABLE")
        self.refused("SELECT getenv('HOME')", "GETENV")

    def test_a_banned_word_inside_a_string_or_quoted_name_is_data(self):
        self.ok("SELECT 'drop table t' AS note")
        self.ok('SELECT "copy", "set" FROM \'@IN@/visits.csv\'')
        self.ok("SELECT $$install and load$$ AS note")
        self.ok("SELECT 1 -- set x")

    def test_a_banned_word_is_refused_even_in_mixed_case(self):
        self.refused("select 1 from t where x in (select y from u) ; Drop table t")
        self.refused("sElEcT * FrOm t WhErE 1=1 UnIoN aTtAcH 'x'")

    def test_refuses_command_line_tool_commands(self):
        self.refused(".shell echo hi", "dot")
        self.refused("SELECT 1\n.system id", "dot")
        self.refused("-- x\n.read other.sql", "dot")
        self.refused("   .open file.db", "dot")

    def test_refuses_paths_outside_the_input_folder(self):
        self.refused("SELECT * FROM '/etc/hosts'", "outside")
        self.refused("SELECT * FROM '../secret.csv'", "..")
        self.refused("SELECT * FROM 'sub/../../secret.csv'", "..")
        self.refused("SELECT * FROM read_text('/Users/someone/.ssh/id_rsa')", "outside")
        self.refused("SELECT * FROM glob('/tmp/*')", "outside")
        self.refused("SELECT * FROM read_csv('~/data.csv')", "~")

    def test_refuses_urls_and_remote_schemes(self):
        for url in ("https://example.org/a.csv", "s3://bucket/a.parquet", "gs://b/a", "az://c/a", "file:///etc/hosts"):
            with self.subTest(url=url):
                self.refused(f"SELECT * FROM '{url}'", "URL")

    def test_refuses_a_symlink_that_points_outside(self):
        outside = self.base / "secret.csv"
        outside.write_text("x\n1\n")
        (self.inp / "link.csv").symlink_to(outside)
        self.refused("SELECT * FROM '@IN@/link.csv'", "outside")

    def test_fails_closed_on_what_it_cannot_read(self):
        self.refused("SELECT 'unclosed")
        self.refused("SELECT /* unclosed")
        self.refused('SELECT "unclosed')
        self.refused("SELECT $$unclosed")
        self.refused("")
        self.refused("-- only a comment")
        self.refused("SELECT 1\x00")
        self.refused("SELECTѕet")  # a Cyrillic letter in a keyword
        self.refused("SELECT 1 \\ 2")

    def test_refuses_an_empty_allow_list_for_any_path(self):
        path = self.base / "q.sql"
        path.write_text("SELECT * FROM '@IN@/visits.csv'")
        done = subprocess.run(
            [sys.executable, "-I", str(SCRIPTS / "sql_guard.py"), str(path)],
            capture_output=True, text=True, check=False, cwd=self.inp,
        )
        self.assertEqual(done.returncode, 3)

    def test_oversize_link_and_missing_files_are_refused(self):
        big = self.base / "big.sql"
        big.write_text("SELECT 1 -- " + "x" * (256 * 1024))
        done = subprocess.run([sys.executable, "-I", str(SCRIPTS / "sql_guard.py"), str(big)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 3)
        link = self.base / "link.sql"
        link.symlink_to(self.base / "q.sql")
        (self.base / "q.sql").write_text("SELECT 1")
        done = subprocess.run([sys.executable, "-I", str(SCRIPTS / "sql_guard.py"), str(link)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 3)
        done = subprocess.run([sys.executable, "-I", str(SCRIPTS / "sql_guard.py"), str(self.base / "none.sql")], capture_output=True, text=True)
        self.assertEqual(done.returncode, 3)

    def test_every_call_must_be_on_the_allowed_list_from_the_command_line(self):
        self.refused('SELECT * FROM unnest([1]) AS u(x), LATERAL "duckdb_secrets"()', "DUCKDB_SECRETS")
        self.refused('from range(1) t, lateral "duckdb_secrets"()')
        self.refused('SELECT "pragma_database_list"()', "PRAGMA_DATABASE_LIST")
        self.refused('SELECT * FROM "main"."duckdb_secrets"()', "DUCKDB_SECRETS")
        self.refused("SELECT current_setting -- c\n('memory_limit')", "CURRENT_SETTING")
        self.refused("SELECT load_extension('x')", "LOAD_EXTENSION")
        self.refused("SELECT abs(1)", "ABS")
        self.refused("SELECT 1 -- note\r, abs(1)", "ABS")
        self.ok("SELECT count(*) FILTER (WHERE a > 1), upper(b) FROM '@IN@/visits.csv' GROUP BY ALL")

    def test_a_reader_takes_only_quoted_paths_from_the_command_line(self):
        # 'x/etc/passwd' is not path-like alone; slicing or joining it would reach /etc/passwd.
        for sql in (
            "select * from read_csv(['@IN@/visits.csv'] || ['x/etc/passwd'][1:])",
            "select * from read_csv(['@IN@/visits.csv']::VARCHAR[] || ['x/etc/hosts'])",
            "select * from \"READ_CSV\"(['@IN@/visits.csv'] || [substring('x/etc/passwd', 2)])",
            "select * from read_parquet(['@IN@/visits.csv'] || [('x/etc/passwd')[2:]])",
        ):
            with self.subTest(sql=sql):
                self.refused(sql, "built while")
        self.refused("select * from read_csv(['@IN@/visits.csv'], 'x/etc/passwd')", "named option")
        self.ok("select * from read_csv(['@IN@/visits.csv', '@IN@/visits.csv'], header = true)")

    def test_block_comments_are_refused_from_the_command_line(self):
        # The two probes from the review of 90f167cb: nested counting hid the call.
        for sql in (
            "select 1 /* /* */ , duckdb_secrets() -- */",
            'select 1 /* /* */ , (select * from read_csv("/etc/passwd")) -- */',
            "/* x */ select 1",
            "/* x */ .read other.sql",
            "SELECT /* unclosed",
            "select 1 -- see /* here",
        ):
            with self.subTest(sql=sql):
                self.refused(sql, "block comments are not allowed; use -- line comments")
        self.ok("select 1 -- note")
        self.ok("select '@IN@/a /* b */ c' as note from '@IN@/visits.csv'")

    def test_a_non_ascii_quoted_name_is_refused_from_the_command_line(self):
        self.refused('select * from "duc\u212adb_secrets"', "outside ASCII")
        self.refused('select "caf\u00e9" from \'visits.csv\'', "outside ASCII")
        (self.inp / "caf\u00e9.csv").write_text("a\n1\n", encoding="utf-8")
        self.ok('select * from "@IN@/caf\u00e9.csv"')
        self.ok("select 'caf\u00e9' as note from '@IN@/visits.csv'")

    def test_a_non_ascii_text_in_a_table_name_position_is_refused_from_the_command_line(self):
        # The probe from the review of cde62f25: a Kelvin sign in a single-quoted text.
        for sql in (
            "select * from 'duc\u212adb_secrets'",
            "select * from '@IN@/visits.csv', 'duc\u212adb_secrets'",
            "select * from '@IN@/visits.csv' join $$duc\u212adb_settings$$ on true",
            "describe '\uff49nformation_schema.tables'",
        ):
            with self.subTest(sql=sql):
                self.refused(sql, "outside ASCII")
        self.ok("select * from '@IN@/visits.csv' where a = 'Z\u00fcrich'")
        self.ok("from '@IN@/visits.csv' select 'Z\u00fcrich', 'Gen\u00e8ve'")

    def test_catalog_names_in_quoted_text_are_refused_from_the_command_line(self):
        for sql in (
            "select * from 'duckdb_secrets'",
            "select * from 'information_schema.tables'",
            "from 'main.duckdb_settings'",
            "describe 'sqlite_master'",
            "select * from '@IN@/visits.csv' join 'DUCKDB_SECRETS' on true",
        ):
            with self.subTest(sql=sql):
                self.refused(sql, "quoted text")
        self.ok("select 'duckdb is fast' as note from '@IN@/visits.csv'")

    def test_a_relative_path_is_refused_whatever_folder_the_guard_runs_in(self):
        # The old guard read a relative path against its own folder (--cwd, by default
        # the folder it ran from), so from inside the input folder these passed.
        for sql in ("SELECT * FROM 'visits.csv'", "SELECT * FROM read_csv('visits.csv')",
                    "SELECT * FROM './visits.csv'", "SELECT * FROM '*.csv'",
                    "SELECT * FROM read_csv(['@IN@/visits.csv', 'visits.csv'])"):
            with self.subTest(sql=sql):
                code, out = self.guard(sql, cwd=self.inp)
                self.assertEqual((code, out["ok"]), (3, False), out)
                self.assertIn("relative", out["reason"])
        self.ok("SELECT * FROM '@IN@/visits.csv'")

    def test_the_cwd_option_is_gone(self):
        path = self.base / "q.sql"
        path.write_text("SELECT 1")
        done = subprocess.run([sys.executable, "-I", str(SCRIPTS / "sql_guard.py"), str(path),
                               "--allow-dir", str(self.inp), "--cwd", str(self.inp)],
                              capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 2, done.stderr)

    def test_a_file_or_relative_folder_is_refused_as_allow_dir(self):
        for extra in (["--allow-dir", str(self.inp / "visits.csv")], ["--allow-dir", "input"]):
            with self.subTest(extra=extra):
                path = self.base / "q.sql"
                path.write_text(f"SELECT * FROM '{self.inp}/visits.csv'")
                done = subprocess.run([sys.executable, "-I", str(SCRIPTS / "sql_guard.py"), str(path), *extra],
                                      capture_output=True, text=True, check=False, cwd=self.base)
                self.assertEqual(done.returncode, 3, done.stdout)

    def test_the_guard_refuses_at_once_on_windows_and_says_so(self):
        path = self.base / "q.sql"
        path.write_text(f"SELECT * FROM '{self.inp}/visits.csv'", encoding="utf-8")
        out = io.StringIO()
        with mock.patch.object(sys, "platform", "win32"), contextlib.redirect_stdout(out):
            code = sql_guard.main([str(path), "--allow-dir", str(self.inp)])
        self.assertEqual(code, 3)
        verdict = json.loads(out.getvalue())
        self.assertFalse(verdict["ok"])
        self.assertIn("Windows is not supported", verdict["reason"])
        self.assertIn("drive path", verdict["reason"])

    def test_the_reason_never_echoes_a_string_value(self):
        secret = "ZQX-private-77"
        code, out = self.guard(f"SELECT '{secret}' AS v; DROP TABLE t")
        self.assertEqual(code, 3)
        self.assertNotIn(secret, json.dumps(out))


class GuardExport(Sandbox):
    def run_export(self, sql):
        return self.guard(sql, "--out-dir", str(self.out), mode="export")

    def test_accepts_one_export_into_the_output_folder(self):
        code, out = self.run_export(f"COPY (SELECT * FROM '@IN@/visits.csv') TO '{self.out}/r.parquet' (FORMAT parquet, COMPRESSION zstd);")
        self.assertEqual((code, out["ok"]), (0, True), out)
        code, out = self.run_export(f"COPY (FROM '@IN@/visits.csv') TO '{self.out}/r.csv' (FORMAT csv, HEADER, DELIMITER '\\t')")
        self.assertEqual(code, 0, out)
        code, out = self.run_export(f"COPY (FROM '@IN@/visits.csv') TO '{self.out}/r.xlsx'")
        self.assertEqual(code, 0, out)

    def test_refuses_a_destination_outside_or_over_an_input(self):
        for dest in ("/tmp/r.csv", f"{self.inp}/visits.csv", f"{self.out}/../r.csv", "https://x.org/r.csv", "~/r.csv", f"{self.out}", f"{self.out}/r.sh"):
            with self.subTest(dest=dest):
                code, out = self.run_export(f"COPY (SELECT 1) TO '{dest}'")
                self.assertEqual(code, 3, out)

    def test_refuses_extra_statements_options_and_inner_writes(self):
        cases = (
            f"COPY (SELECT 1) TO '{self.out}/r.csv'; DROP TABLE t",
            f"COPY (SELECT 1) TO '{self.out}/r.csv' (FORMAT csv, PARTITION_BY (a))",
            f"COPY (SELECT 1) TO '{self.out}/r.csv' (FORMAT csv, FILE_SIZE_BYTES '1GB')",
            f"COPY (INSERT INTO t VALUES (1)) TO '{self.out}/r.csv'",
            f"COPY (SELECT * FROM '/etc/hosts') TO '{self.out}/r.csv'",
            f"COPY t TO '{self.out}/r.csv'",
            f"COPY (SELECT 1 TO '{self.out}/r.csv'",
            "SELECT 1",
        )
        for sql in cases:
            with self.subTest(sql=sql):
                code, out = self.run_export(sql)
                self.assertEqual(code, 3, out)

    def test_refuses_overlapping_folders(self):
        code, out = self.guard("SELECT 1", "--out-dir", str(self.inp), mode="export")
        self.assertEqual(code, 3)
        code, out = self.guard("SELECT 1", "--out-dir", str(self.inp / "sub"), mode="export")
        self.assertEqual(code, 3)

    def test_a_relative_destination_is_refused_from_inside_the_output_folder(self):
        code, out = self.guard("COPY (FROM '@IN@/visits.csv') TO 'r.csv'", "--out-dir", str(self.out),
                               mode="export", cwd=self.out)
        self.assertEqual(code, 3, out)
        self.assertIn("relative", out["reason"])

    def test_export_needs_an_output_folder(self):
        code, out = self.guard(f"COPY (SELECT 1) TO '{self.out}/r.csv'", mode="export")
        self.assertEqual(code, 3, out)


class Prelude(Sandbox):
    def make(self, *args):
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPTS / "make_prelude.py"), *args],
            capture_output=True, text=True, check=False,
        )

    def test_order_and_lock(self):
        done = self.make("--read", str(self.inp), "--write-dir", str(self.out), "--load", "excel")
        self.assertEqual(done.returncode, 0, done.stderr)
        lines = [ln for ln in done.stdout.splitlines() if ln and not ln.startswith("--")]
        self.assertEqual(lines[0], "LOAD excel;")
        self.assertEqual(lines[-1], ".safe_mode")
        self.assertEqual(lines[-2], "SET lock_configuration = true;")
        self.assertEqual(lines[-3], "SET enable_external_access = false;")
        self.assertIn("SET temp_directory = '';", lines)
        self.assertLess(lines.index("SET temp_directory = '';"), lines.index("SET enable_external_access = false;"))
        names = [ln.split("=")[0].strip() for ln in lines]
        self.assertLess(names.index("SET allowed_directories"), names.index("SET enable_external_access"))
        self.assertLess(names.index("SET autoload_known_extensions"), names.index("SET lock_configuration"))
        self.assertIn(f"'{self.inp}'", done.stdout)
        self.assertIn(f"'{self.out}'", done.stdout)
        self.assertIn("allow_persistent_secrets = false", done.stdout)

    def test_the_python_client_has_no_dot_command(self):
        done = self.make("--read", str(self.inp), "--client", "python")
        self.assertEqual(done.returncode, 0, done.stderr)
        lines = [ln for ln in done.stdout.splitlines() if ln and not ln.startswith("--")]
        self.assertEqual(lines[-1], "SET lock_configuration = true;")
        self.assertNotIn(".safe_mode", done.stdout)
        self.assertEqual(self.make("--read", str(self.inp), "--client", "jdbc").returncode, 3)

    def test_a_read_only_prelude_allows_no_write_folder(self):
        done = self.make("--read", str(self.inp))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(f"SET allowed_directories = ['{self.inp}'];", done.stdout)

    def test_the_spill_folder_is_named_and_allowed(self):
        spill = self.base / "spill"
        spill.mkdir()
        done = self.make("--read", str(self.inp), "--write-dir", str(self.out), "--temp-dir", str(spill))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(f"SET temp_directory = '{spill}';", done.stdout)
        self.assertIn(f"'{spill}'];", done.stdout)
        self.assertNotIn("SET temp_directory = '';", done.stdout)

    def test_a_spill_folder_that_overlaps_an_input_or_the_output_is_refused(self):
        (self.out / "spill").mkdir()
        (self.inp / "spill").mkdir()
        cases = {
            "the input folder": ["--read", str(self.inp), "--temp-dir", str(self.inp)],
            "inside the input folder": ["--read", str(self.inp), "--temp-dir", str(self.inp / "spill")],
            "around the input folder": ["--read", str(self.inp), "--temp-dir", str(self.base)],
            "the output folder": ["--read", str(self.inp), "--write-dir", str(self.out), "--temp-dir", str(self.out)],
            "inside the output folder": ["--read", str(self.inp), "--write-dir", str(self.out), "--temp-dir", str(self.out / "spill")],
            "a file input's own folder": ["--read", str(self.inp / "visits.csv"), "--temp-dir", str(self.inp)],
        }
        for name, args in cases.items():
            with self.subTest(case=name):
                done = self.make(*args)
                self.assertEqual(done.returncode, 3, (name, done.stdout, done.stderr))
                self.assertIn("spill folder", done.stderr)
                self.assertEqual(done.stdout, "")

    def test_a_single_file_goes_into_allowed_paths(self):
        done = self.make("--read", str(self.inp / "visits.csv"))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("SET allowed_paths = [", done.stdout)
        self.assertNotIn("SET allowed_directories", done.stdout)

    def test_quotes_are_doubled(self):
        odd = self.base / "it's here"
        odd.mkdir()
        done = self.make("--read", str(odd))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("it''s here", done.stdout)
        self.assertEqual(make_prelude.quote("a'b"), "'a''b'")

    def test_refusals(self):
        home = str(Path.home())
        cases = [
            [],
            ["--read", "relative/dir"],
            ["--read", "/"],
            ["--read", home],
            ["--read", str(self.inp / "*.csv")],
            ["--read", str(self.inp) + "\n"],
            ["--read", str(self.base / "missing")],
            ["--read", str(self.inp), "--write-dir", str(self.inp)],
            ["--read", str(self.inp), "--write-dir", str(self.inp / "sub")],
            ["--read", str(self.inp), "--write-dir", str(self.base)],
            ["--read", str(self.inp), "--memory-limit", "4GB; DROP"],
            ["--read", str(self.inp), "--threads", "0"],
            ["--read", str(self.inp), "--load", "httpfs"],
            ["--read", str(self.inp), "--write-dir", str(self.base / "missing")],
        ]
        (self.base / "x" / ".ssh").mkdir(parents=True)
        cases.append(["--read", str(self.base / "x" / ".ssh")])
        for args in cases:
            with self.subTest(args=args):
                done = self.make(*args)
                self.assertEqual(done.returncode, 3, (args, done.stdout, done.stderr))
                self.assertEqual(done.stdout, "")

    def test_a_symlink_to_the_home_folder_is_refused(self):
        link = self.base / "home-link"
        link.symlink_to(Path.home())
        self.assertEqual(self.make("--read", str(link)).returncode, 3)

    def test_a_file_input_allows_an_output_subfolder_of_its_folder(self):
        sub = self.inp / "results"
        sub.mkdir()
        done = self.make("--read", str(self.inp / "visits.csv"), "--write-dir", str(sub))
        self.assertEqual(done.returncode, 0, done.stderr)
        done = self.make("--read", str(self.inp / "visits.csv"), "--write-dir", str(self.inp))
        self.assertEqual(done.returncode, 3)

    def test_a_file_input_allows_a_spill_subfolder_of_its_folder(self):
        # overlaps() accepts a folder below a single input file's own folder. That is
        # harmless: the file sits beside the folder, not in it, so neither DuckDB's allowed
        # folder nor the write lock's writable folder reaches the file.
        spill = self.inp / "spill"
        spill.mkdir()
        done = self.make("--read", str(self.inp / "visits.csv"), "--temp-dir", str(spill))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(f"SET allowed_directories = ['{spill}'];", done.stdout)
        self.assertIn(f"SET allowed_paths = ['{self.inp / 'visits.csv'}'];", done.stdout)
        self.assertNotIn(f"'{self.inp}'", done.stdout)
        self.assertFalse(make_prelude.overlaps(spill, self.inp / "visits.csv"))
        self.assertTrue(make_prelude.overlaps(self.inp, self.inp / "visits.csv"))


class Locked(Sandbox):
    """run_locked.py, the write lock. Each test starts only /bin/sh, never DuckDB."""

    def locked(self, *args, cwd=None):
        return subprocess.run([sys.executable, "-I", str(SCRIPTS / "run_locked.py"), *args],
                              capture_output=True, text=True, check=False, cwd=cwd or self.base)

    def available(self):
        return self.locked("--check").returncode == 0

    def test_check_names_the_lock_or_says_there_is_none(self):
        done = self.locked("--check")
        self.assertIn(done.returncode, (0, 4))
        self.assertTrue(done.stdout.startswith("write lock: "), done.stdout)

    def test_refusals(self):
        for args in ([], ["--write-dir", "out", "--", "/bin/sh", "-c", "true"],
                     ["--write-dir", str(self.base / "missing"), "--", "/bin/sh", "-c", "true"],
                     ["--write-dir", "/", "--", "/bin/sh", "-c", "true"]):
            with self.subTest(args=args):
                self.assertEqual(self.locked(*args).returncode, 3)

    def test_only_the_write_folder_is_writable(self):
        if not self.available():
            self.skipTest("no write lock on this machine")
        original = (self.inp / "visits.csv").read_text()
        script = (f'echo x > "{self.inp}/new.csv"; echo y > "{self.inp}/visits.csv"; '
                  f'mkdir "{self.inp}/sub"; mv "{self.inp}/visits.csv" "{self.inp}/moved.csv"; '
                  f'echo z > "{self.base}/beside.csv"; echo ok > "{self.out}/r.csv"; echo n > /dev/null')
        done = self.locked("--write-dir", str(self.out), "--", "/bin/sh", "-c", script)
        self.assertEqual(sorted(p.name for p in self.inp.iterdir()), ["visits.csv"], done.stderr)
        self.assertEqual((self.inp / "visits.csv").read_text(), original)
        self.assertFalse((self.base / "beside.csv").exists())
        self.assertEqual((self.out / "r.csv").read_text(), "ok\n")

    def test_without_a_write_folder_nothing_is_writable(self):
        if not self.available():
            self.skipTest("no write lock on this machine")
        done = self.locked("--", "/bin/sh", "-c", f'echo ok > "{self.out}/r.csv"; cat "{self.inp}/visits.csv"')
        self.assertFalse((self.out / "r.csv").exists())
        self.assertIn("a,b", done.stdout)

    def test_the_command_keeps_its_exit_status(self):
        if not self.available():
            self.skipTest("no write lock on this machine")
        self.assertEqual(self.locked("--", "/bin/sh", "-c", "exit 7").returncode, 7)

    def in_process(self, platform, lock, *args):
        """run_locked.main as if on another system. lock_name and exec are replaced, so
        nothing is started and no system call of another system is made."""
        err, out = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "platform", platform), \
                mock.patch.object(run_locked, "lock_name", return_value=lock), \
                mock.patch.object(run_locked, "apply_landlock", side_effect=Execd), \
                mock.patch.object(run_locked.os, "execvp", side_effect=Execd) as execvp, \
                mock.patch.object(run_locked.os, "execv", side_effect=Execd), \
                contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            try:
                code = run_locked.main(list(args))
            except Execd:
                code = "exec"
        return code, out.getvalue() + err.getvalue(), execvp

    def test_windows_is_refused_with_or_without_the_option(self):
        for args in (["--", "/bin/sh", "-c", "true"],
                     ["--without-os-lock", "--", "/bin/sh", "-c", "true"],
                     ["--without-os-lock", "--write-dir", str(self.out), "--", "/bin/sh", "-c", "true"]):
            with self.subTest(args=args):
                code, text, execvp = self.in_process("win32", None, *args)
                self.assertEqual(code, 4, text)
                self.assertIn("Windows is not supported", text)
                self.assertIn("Nothing ran", text)
                execvp.assert_not_called()
        code, text, _ = self.in_process("win32", None, "--check")
        self.assertEqual(code, 4)
        self.assertTrue(text.startswith("write lock: none; Windows is not supported"), text)

    def test_without_os_lock_is_only_for_a_linux_kernel_without_landlock(self):
        command = ["--without-os-lock", "--", "/bin/sh", "-c", "true"]
        for platform, lock in (("darwin", "sandbox-exec"), ("darwin", None), ("freebsd14", None),
                               ("linux", "landlock (ABI 3)")):
            with self.subTest(platform=platform, lock=lock):
                code, text, execvp = self.in_process(platform, lock, *command)
                self.assertEqual(code, 3, text)
                self.assertIn("only for a Linux kernel without Landlock", text)
                execvp.assert_not_called()
        code, text, execvp = self.in_process("linux", None, *command)
        self.assertEqual(code, "exec", text)
        execvp.assert_called_once_with("/bin/sh", ["/bin/sh", "-c", "true"])
        self.assertIn("only sql_guard.py", text)

    def test_the_no_lock_refusal_offers_the_option_only_on_linux(self):
        code, text, _ = self.in_process("freebsd14", None, "--", "/bin/sh", "-c", "true")
        self.assertEqual(code, 4)
        self.assertNotIn("--without-os-lock", text)


class SelfTestOptions(unittest.TestCase):
    """sandbox_selftest.py's own refusals. None of these starts DuckDB."""

    def selftest(self, platform, lock, *args):
        out = io.StringIO()
        with mock.patch.object(sys, "platform", platform), \
                mock.patch.object(run_locked, "lock_name", return_value=lock), \
                mock.patch.object(sandbox_selftest, "run_selftest", side_effect=Execd), \
                mock.patch.object(sandbox_selftest.shutil, "which", return_value=None), \
                contextlib.redirect_stdout(out):
            code = sandbox_selftest.main(list(args))
        return code, out.getvalue()

    def test_windows_is_refused(self):
        for args in ([], ["--without-os-lock"], ["--python"]):
            with self.subTest(args=args):
                code, text = self.selftest("win32", None, "--duckdb", "/x/duckdb", *args)
                self.assertEqual(code, 2)
                self.assertIn("Windows is not supported", text)

    def test_without_os_lock_is_only_for_a_linux_kernel_without_landlock(self):
        for platform, lock in (("darwin", "sandbox-exec"), ("freebsd14", None), ("linux", "landlock (ABI 8)")):
            with self.subTest(platform=platform, lock=lock):
                code, text = self.selftest(platform, lock, "--duckdb", "/x/duckdb", "--without-os-lock")
                self.assertEqual(code, 2)
                self.assertIn("only for a Linux kernel without Landlock", text)
                self.assertIn("Nothing ran", text)
        # Where it applies, the option gets past the check (and here stops at the missing tool).
        code, text = self.selftest("linux", None, "--duckdb", "", "--without-os-lock")
        self.assertEqual(code, 2)
        self.assertIn("duckdb was not found", text)


class Skill(unittest.TestCase):
    def test_the_skill_never_puts_sql_on_a_command_line(self):
        text = (SKILLS / "sql-duckdb-analytics" / "SKILL.md").read_text()
        self.assertNotIn(" -c ", text)
        for forbidden in ("state.sql", "httpfs", "INSTALL spatial"):
            self.assertNotIn(forbidden, text.replace("no `httpfs`", ""))
        ref = (SKILLS / "sql-duckdb-analytics" / "references" / "sandbox-and-run.md").read_text()
        self.assertIn("-f query.sql", ref)
        self.assertIn("lock_configuration", ref)


if __name__ == "__main__":
    unittest.main()

"""Tests for the sql-duckdb-analytics helper scripts.

Every folder, file name and statement here is invented. No test runs SQL or
needs DuckDB: the scripts under test only read a SQL file and print text.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
SCRIPTS = SKILLS / "sql-duckdb-analytics" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import make_prelude  # noqa: E402
import sql_guard  # noqa: E402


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

    def guard(self, sql, *extra, mode="read"):
        path = self.base / "q.sql"
        path.write_text(sql, encoding="utf-8")
        done = subprocess.run(
            [sys.executable, "-I", str(SCRIPTS / "sql_guard.py"), str(path), "--mode", mode,
             "--allow-dir", str(self.inp), "--cwd", str(self.inp), *extra],
            capture_output=True, text=True, check=False,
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
        self.ok("SELECT count(*) FROM 'visits.csv';")
        self.ok("FROM 'visits.csv' LIMIT 5")
        self.ok("WITH t AS (SELECT 1 AS x) SELECT * FROM t")
        self.ok("DESCRIBE FROM read_csv('visits.csv', all_varchar = true)")
        self.ok("SUMMARIZE FROM 'visits.csv'")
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
        self.ok('SELECT "copy", "set" FROM \'visits.csv\'')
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
        self.refused("SELECT * FROM 'link.csv'", "outside")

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
        path.write_text("SELECT * FROM 'visits.csv'")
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
        self.ok("SELECT count(*) FILTER (WHERE a > 1), upper(b) FROM 'visits.csv' GROUP BY ALL")

    def test_a_reader_takes_only_quoted_paths_from_the_command_line(self):
        # 'x/etc/passwd' is not path-like alone; slicing or joining it would reach /etc/passwd.
        for sql in (
            "select * from read_csv(['visits.csv'] || ['x/etc/passwd'][1:])",
            "select * from read_csv(['visits.csv']::VARCHAR[] || ['x/etc/hosts'])",
            "select * from \"READ_CSV\"(['visits.csv'] || [substring('x/etc/passwd', 2)])",
            "select * from read_parquet(['visits.csv'] || [('x/etc/passwd')[2:]])",
        ):
            with self.subTest(sql=sql):
                self.refused(sql, "built while")
        self.refused("select * from read_csv(['visits.csv'], 'x/etc/passwd')", "named option")
        self.ok("select * from read_csv(['visits.csv', 'visits.csv'], header = true)")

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
        self.ok("select 'a /* b */ c' as note from 'visits.csv'")

    def test_a_non_ascii_quoted_name_is_refused_from_the_command_line(self):
        self.refused('select * from "duc\u212adb_secrets"', "outside ASCII")
        self.refused('select "caf\u00e9" from \'visits.csv\'', "outside ASCII")
        (self.inp / "caf\u00e9.csv").write_text("a\n1\n", encoding="utf-8")
        self.ok('select * from "caf\u00e9.csv"')
        self.ok("select 'caf\u00e9' as note from 'visits.csv'")

    def test_a_non_ascii_text_in_a_table_name_position_is_refused_from_the_command_line(self):
        # The probe from the review of cde62f25: a Kelvin sign in a single-quoted text.
        for sql in (
            "select * from 'duc\u212adb_secrets'",
            "select * from 'visits.csv', 'duc\u212adb_secrets'",
            "select * from 'visits.csv' join $$duc\u212adb_settings$$ on true",
            "describe '\uff49nformation_schema.tables'",
        ):
            with self.subTest(sql=sql):
                self.refused(sql, "outside ASCII")
        self.ok("select * from 'visits.csv' where a = 'Z\u00fcrich'")
        self.ok("from 'visits.csv' select 'Z\u00fcrich', 'Gen\u00e8ve'")

    def test_catalog_names_in_quoted_text_are_refused_from_the_command_line(self):
        for sql in (
            "select * from 'duckdb_secrets'",
            "select * from 'information_schema.tables'",
            "from 'main.duckdb_settings'",
            "describe 'sqlite_master'",
            "select * from 'visits.csv' join 'DUCKDB_SECRETS' on true",
        ):
            with self.subTest(sql=sql):
                self.refused(sql, "quoted text")
        self.ok("select 'duckdb is fast' as note from 'visits.csv'")

    def test_the_reason_never_echoes_a_string_value(self):
        secret = "ZQX-private-77"
        code, out = self.guard(f"SELECT '{secret}' AS v; DROP TABLE t")
        self.assertEqual(code, 3)
        self.assertNotIn(secret, json.dumps(out))


class GuardExport(Sandbox):
    def run_export(self, sql):
        return self.guard(sql, "--out-dir", str(self.out), mode="export")

    def test_accepts_one_export_into_the_output_folder(self):
        code, out = self.run_export(f"COPY (SELECT * FROM 'visits.csv') TO '{self.out}/r.parquet' (FORMAT parquet, COMPRESSION zstd);")
        self.assertEqual((code, out["ok"]), (0, True), out)
        code, out = self.run_export(f"COPY (FROM 'visits.csv') TO '{self.out}/r.csv' (FORMAT csv, HEADER, DELIMITER '\\t')")
        self.assertEqual(code, 0, out)
        code, out = self.run_export(f"COPY (FROM 'visits.csv') TO '{self.out}/r.xlsx'")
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
        self.assertEqual(lines[-1], "SET lock_configuration = true;")
        self.assertEqual(lines[-2], "SET enable_external_access = false;")
        names = [ln.split("=")[0].strip() for ln in lines]
        self.assertLess(names.index("SET allowed_directories"), names.index("SET enable_external_access"))
        self.assertLess(names.index("SET autoload_known_extensions"), names.index("SET lock_configuration"))
        self.assertIn(f"'{self.inp}'", done.stdout)
        self.assertIn(f"'{self.out}'", done.stdout)
        self.assertIn("allow_persistent_secrets = false", done.stdout)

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

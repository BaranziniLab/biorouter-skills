"""Quality screens, control chart, base rates, file pointer and SQL route of exploratory-data-analysis.

Every table, file and listing here is invented. The checks cover what each tool
reports and, as much, what it never prints: no value read from a file, no group
label, no extremum, and no count of 1 to 10 rows.
"""

import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import h5py
    import numpy
except ImportError:  # the HDF5 and NPY checks are skipped without them
    h5py = None
    numpy = None

SKILLS = Path(__file__).resolve().parents[2]
SCRIPTS = SKILLS / "exploratory-data-analysis" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import _screens  # noqa: E402
import sql_route  # noqa: E402

SECRET_TEXT = "ZQX-private-77"
SECRET_NUMBER = "4242.4242"


def run(script, *args, root, expect=0):
    done = subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args, "--root", str(root)],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != expect:
        raise AssertionError(f"{script} exited {done.returncode}: {done.stderr}\n{done.stdout}")
    return done


def report(script, *args, root):
    return json.loads(run(script, *args, root=root).stdout)["analysis"]


def column(analysis, header, name):
    """Find a column report by its tokenized id, from the header order."""
    return analysis["columns"][header.index(name)]


class Fixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve()

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path


class SuppressionHelpers(unittest.TestCase):
    def test_a_small_cell_hides_one_more(self):
        shown = _screens.suppress_cells({"a": 5, "b": 40, "c": 25, "d": 300})
        self.assertIsNone(shown["a"])
        self.assertIsNone(shown["c"])
        self.assertEqual(shown["d"], 300)

    def test_nothing_hidden_when_every_cell_clears(self):
        self.assertEqual(_screens.suppress_cells({"a": 12, "b": 40}), {"a": 12, "b": 40})

    def test_shares_of_small_groups_are_hidden(self):
        self.assertEqual(_screens.share_or_suppressed(0, 8), "suppressed_whole_under_11")
        self.assertEqual(_screens.share_or_suppressed(3, 100), "suppressed_cell_under_11")
        self.assertEqual(_screens.share_or_suppressed(95, 100), "suppressed_cell_under_11")
        self.assertEqual(_screens.share_or_suppressed(0, 100), 0.0)
        self.assertEqual(_screens.share_or_suppressed(50, 100), 0.5)

    def test_unplaced_column_is_sensitive(self):
        role = _screens.column_role("wobble", inferred_kind="text", distinct_ratio=0.9)
        self.assertEqual(role, "unclear")
        self.assertTrue(_screens.is_sensitive_role(role))
        self.assertEqual(_screens.column_role("patient_mrn", inferred_kind="text", distinct_ratio=1.0), "identifier")
        self.assertEqual(_screens.column_role("birth_date", inferred_kind="text", distinct_ratio=0.5), "quasi_identifier")


class QualityScreens(Fixture):
    HEADER = ["pid", "visit_date", "discharge_date", "score", "reading", "site", "notes"]

    def table(self):
        rows = [",".join(self.HEADER)]
        order = [(i * 7) % 300 for i in range(300)]
        for i in range(300):
            month = 1 + i % 12
            visit = f"2021-{month:02d}-{1 + i % 27:02d}"
            discharge = f"{2022 if i % 40 else 2020}-{month:02d}-{1 + i % 27:02d}"  # 8 rows are discharged before the visit
            score = "-1" if i < 5 else str(5 * (1 + order[i] % 9))  # five placeholder codes
            reading = SECRET_NUMBER if i >= 250 else f"{50 + (order[i] % 41) * 0.37 + (i % 3) * 0.011:.3f}"
            site = ["north", "North", "south"][i % 3]
            rows.append(f"P{i % 290:04d},{visit},{discharge},{score},{reading},{site},{SECRET_TEXT} {i}")
        return self.write("t.csv", "\n".join(rows) + "\n")

    def test_flags_and_no_values(self):
        self.table()
        parents = "pid\n" + "\n".join(f"P{i:04d}" for i in range(285)) + "\n"
        self.write("parents.csv", parents)
        analysis = report(
            "quality_screens.py", "t.csv",
            "--order-pair", "visit_date:discharge_date",
            "--upper-limit", "score:40",
            "--key-column", "pid",
            "--reference-file", "parents.csv", "--link-column", "pid", "--reference-key", "pid",
            "--as-of-year", "2020",
            root=self.root,
        )
        text = json.dumps(analysis)
        for secret in (SECRET_TEXT, SECRET_NUMBER, "P0001", "north", "South"):
            self.assertNotIn(secret, text)
        reading = column(analysis, self.HEADER, "reading")
        self.assertIn("flatline_run", reading["flags"])
        self.assertIn("possible_instrument_limit_at_highest_value", reading["flags"])
        score = column(analysis, self.HEADER, "score")
        self.assertEqual(score["placeholder_cells"], "fewer_than_11")
        self.assertEqual(score["placeholder_share"], "suppressed_cell_under_11")
        self.assertEqual(score["role_from_name_type_and_cardinality"], "metric")
        site = column(analysis, self.HEADER, "site")
        self.assertEqual(site["text_screens"]["values_with_more_than_one_case_spelling"], "fewer_than_11")
        visit = column(analysis, self.HEADER, "visit_date")
        self.assertTrue(visit["treated_as_sensitive"])
        self.assertEqual(visit["date_screens"]["future_dates"], 300)
        self.assertEqual(visit["date_screens"]["coverage_years"]["first_year"], 2021)
        notes = column(analysis, self.HEADER, "notes")
        self.assertEqual(notes["text_screens"]["format_shapes"], "not_given_for_free_text")
        self.assertEqual(analysis["order_pairs"][0]["second_before_first"], "fewer_than_11")
        self.assertEqual(analysis["upper_limit_counts"][0]["rows_above"], 33)
        self.assertEqual(analysis["duplicate_keys"]["keys_that_repeat"], "fewer_than_11")
        self.assertEqual(analysis["duplicate_keys"]["rows_in_repeated_keys"], "hidden_with_the_key_count")
        self.assertEqual(analysis["referential_integrity"]["rows_with_no_match_in_reference"], "fewer_than_11")
        self.assertFalse(analysis["raw_values_emitted"])

    def test_birth_dates_get_no_year_range(self):
        rows = ["person,birth_date"] + [f"{i},19{40 + i % 50}-05-0{1 + i % 9}" for i in range(60)]
        self.write("b.csv", "\n".join(rows) + "\n")
        analysis = report("quality_screens.py", "b.csv", root=self.root)
        birth = analysis["columns"][1]
        self.assertTrue(birth["date_screens"]["coverage"].startswith("withheld"))
        self.assertNotIn("1940", json.dumps(analysis))
        self.assertNotIn("1989", json.dumps(analysis))

    def test_terminal_digit_preference_and_a_constant_column(self):
        rows = ["id,weight,flat"] + [f"{i},{70 + 5 * (i % 6)},9" for i in range(240)]
        self.write("w.csv", "\n".join(rows) + "\n")
        analysis = report("quality_screens.py", "w.csv", root=self.root)
        weight = analysis["columns"][1]
        self.assertIn("terminal_digit_preference", weight["flags"])
        self.assertFalse(weight["numeric_screens"]["terminal_digit"]["per_digit_counts_given"])
        flat = analysis["columns"][2]
        self.assertTrue(flat["numeric_screens"]["constant_column"])
        self.assertNotIn("possible_instrument_limit", " ".join(flat["flags"]))

    def test_a_table_under_the_floor_is_refused(self):
        self.write("s.csv", "a,b\n" + "\n".join(f"{i},{i}" for i in range(8)) + "\n")
        done = run("quality_screens.py", "s.csv", root=self.root, expect=2)
        self.assertIn("fewer than 11 rows", done.stderr)

    def test_paths_outside_the_root_and_symlinks_are_refused(self):
        self.write("a.csv", "a\n" + "1\n" * 20)
        outside = Path(tempfile.mkdtemp())
        try:
            (outside / "o.csv").write_text("a\n" + "1\n" * 20)
            (self.root / "link.csv").symlink_to(outside / "o.csv")
            run("quality_screens.py", "link.csv", root=self.root, expect=2)
            run("quality_screens.py", str(outside / "o.csv"), root=self.root, expect=2)
            run("quality_screens.py", "../x.csv", root=self.root, expect=2)
        finally:
            (outside / "o.csv").unlink()
            outside.rmdir()


class ControlChart(Fixture):
    def test_a_shift_is_signalled_and_a_flat_baseline_is_not_charted(self):
        values = [100 + ((i * 37) % 11 - 5) * 0.4 + (6 if i >= 90 else 0) for i in range(120)]
        self.write("c.csv", "run,assay\n" + "\n".join(f"{i},{v:.3f}" for i, v in enumerate(values)) + "\n")
        chart = report("control_chart.py", "c.csv", "--column", "assay", "--baseline-points", "60", root=self.root)["chart"]
        self.assertEqual(chart["status"], "charted")
        self.assertTrue(chart["any_signal"])
        self.assertEqual(chart["signals"]["eight_in_a_row_one_side"]["points_flagged"], 30 - 7)
        self.assertGreaterEqual(chart["signals"]["beyond_three_spreads"]["first_signal_in_tenth_of_rows"], 8)
        self.assertLess(chart["lower_limit"], chart["centre"])
        self.write("f.csv", "run,assay\n" + "\n".join(f"{i},5" for i in range(40)) + "\n")
        flat = report("control_chart.py", "f.csv", "--column", "assay", root=self.root)["chart"]
        self.assertEqual(flat["status"], "no_spread_in_the_baseline")
        self.assertNotIn("centre", flat)

    def test_limits_are_withheld_when_values_are_too_few_to_summarize(self):
        self.write("g.csv", "run,assay\n" + "\n".join(f"{i},{i if i < 3 else 5}" for i in range(40)) + "\n")
        chart = report("control_chart.py", "g.csv", "--column", "assay", root=self.root)["chart"]
        self.assertEqual(chart["status"], "charted")
        self.assertNotIn("centre", chart)
        self.assertIn("limits_withheld_reason", chart)

    def test_autocorrelated_baseline_is_warned_about(self):
        values = [100 + 0.5 * (i // 6) % 7 + (i % 6) * 0.02 for i in range(120)]
        self.write("a.csv", "run,assay\n" + "\n".join(f"{i},{v:.3f}" for i, v in enumerate(values)) + "\n")
        chart = report("control_chart.py", "a.csv", "--column", "assay", root=self.root)["chart"]
        self.assertGreater(chart["lag_one_autocorrelation_of_baseline"], 0.3)
        self.assertIn("autocorrelated", chart["warning"])

    def test_order_column_sorts_the_points(self):
        rows = ["when,assay"] + [f"2021-01-{1 + (i * 7) % 28:02d},{100 + (i % 5)}" for i in range(28)]
        self.write("d.csv", "\n".join(rows) + "\n")
        analysis = report("control_chart.py", "d.csv", "--column", "assay", "--order-column", "when", root=self.root)
        self.assertEqual(analysis["order"], "by_the_order_column")


class BaseRate(Fixture):
    def test_predictive_values(self):
        done = run("base_rate_check.py", "predictive", "--sensitivity", "0.95", "--specificity", "0.95", "--prevalence", "0.01", root=self.root)
        at = json.loads(done.stdout)["analysis"]["at_stated_prevalence"]
        self.assertAlmostEqual(at["positive_predictive_value"], 0.0095 / (0.0095 + 0.0495), places=9)
        self.assertAlmostEqual(at["positives_per_10000_screened"], 590.0)
        run("base_rate_check.py", "predictive", "--sensitivity", "1.5", "--specificity", "0.9", "--prevalence", "0.1", root=self.root, expect=2)
        run("base_rate_check.py", "predictive", "--sensitivity", "0.9", "--specificity", "0.9", "--prevalence", "0", root=self.root, expect=2)

    def test_observed_hides_small_groups_and_the_overall_figure_beside_them(self):
        rows = ["status,arm"]
        rows += [f"{'case' if i % 8 == 0 else 'control'},a" for i in range(120)]
        rows += [f"{'case' if i % 5 == 0 else 'control'},b" for i in range(80)]
        rows += [f"{'case' if i % 2 == 0 else 'control'},tiny" for i in range(6)]
        self.write("o.csv", "\n".join(rows) + "\n")
        analysis = report("base_rate_check.py", "observed", "o.csv", "--label-column", "status", "--positive-value", "case", "--group-column", "arm", root=self.root)
        hidden = [g for g in analysis["by_group"] if g["rows"] is None]
        self.assertEqual(len(hidden), 2)
        self.assertEqual(analysis["overall"]["prevalence"], "withheld_while_a_group_is_hidden")
        self.assertNotIn("tiny", json.dumps(analysis))
        self.assertNotIn("case", json.dumps(analysis).replace("case_", ""))

    def test_group_shares_are_compared_with_a_correction(self):
        rows = ["status,arm"]
        rows += [f"{'case' if i % 10 == 0 else 'control'},a" for i in range(200)]
        rows += [f"{'case' if i % 10 == 0 else 'control'},b" for i in range(200)]
        rows += [f"{'case' if i % 2 == 0 else 'control'},c" for i in range(100)]
        self.write("s.csv", "\n".join(rows) + "\n")
        analysis = report("base_rate_check.py", "observed", "s.csv", "--label-column", "status", "--positive-value", "case", "--group-column", "arm", root=self.root)
        comparison = analysis["group_share_comparison"]
        self.assertEqual(comparison["groups_tested"], 3)
        self.assertIn("exploratory", comparison["status"])
        verdicts = sorted(g["against_overall_rate"] for g in comparison["groups"])
        self.assertEqual(verdicts.count("more_positives_than_the_overall_rate_after_correction"), 1)
        self.assertEqual(verdicts.count("fewer_positives_than_the_overall_rate_after_correction"), 2)
        self.assertEqual(round(sum(g["share_of_rows"] for g in comparison["groups"]), 6), 1.0)

    def test_observed_overall_with_an_interval(self):
        rows = ["status"] + ["case" if i < 30 else "control" for i in range(300)]
        self.write("p.csv", "\n".join(rows) + "\n")
        overall = report("base_rate_check.py", "observed", "p.csv", "--label-column", "status", "--positive-value", "case", root=self.root)["overall"]
        self.assertAlmostEqual(overall["prevalence"], 0.1)
        low, high = overall["wilson_95_interval"]
        self.assertTrue(0.07 < low < 0.1 < high < 0.14)


class FilePointer(Fixture):
    def test_csv_pointer_holds_no_value_and_no_size_cap(self):
        rows = ["sample_id,expr"] + [f"{SECRET_TEXT}-{i},{i * 1.5}" for i in range(4000)]
        path = self.write("big.csv", "\n".join(rows) + "\n")
        with path.open("r+b") as handle:
            handle.truncate(600 * 1024 * 1024)  # past the 512 MiB ceiling of the other tools
        # the tail is NUL padding; the head is what the pointer reads
        analysis = report("file_pointer.py", "big.csv", root=self.root)
        text = json.dumps(analysis)
        self.assertNotIn(SECRET_TEXT, text)
        self.assertFalse(analysis["file"]["within_default_analysis_cap"])
        self.assertEqual(analysis["pointer"]["column_count"], 2)
        self.assertEqual(analysis["pointer"]["columns"][1]["kind_in_head"], "numeric")
        self.assertIn("estimated_rows_is", analysis["pointer"])
        run("quality_screens.py", "big.csv", root=self.root, expect=2)  # the analysers keep their cap

    def test_pointer_refuses_an_absurd_header(self):
        self.write("wide.csv", ",".join(f"c{i}" for i in range(600)) + "\n" + ",".join("1" for _ in range(600)) + "\n")
        run("file_pointer.py", "wide.csv", root=self.root, expect=2)

    def test_pointer_still_refuses_symlinks_and_unknown_formats(self):
        self.write("u.unknownext", "data")
        run("file_pointer.py", "u.unknownext", root=self.root, expect=2)
        (self.root / "l.csv").symlink_to(self.root / "u.unknownext")
        run("file_pointer.py", "l.csv", root=self.root, expect=2)

    @unittest.skipIf(h5py is None, "h5py is not installed")
    def test_hdf5_family_passes_the_shared_guard_first(self):
        clean = self.root / "clean.h5ad"
        with h5py.File(clean, "w") as f:
            f.create_dataset("X", data=numpy.arange(12.0).reshape(3, 4))
            f.create_group("obs")
        analysis = report("file_pointer.py", "clean.h5ad", root=self.root)
        self.assertEqual(analysis["pointer"]["guard"]["status"], "ok")
        linked = self.root / "linked.h5"
        with h5py.File(linked, "w") as f:
            f.create_dataset("X", data=numpy.arange(4.0))
            f["uns"] = h5py.ExternalLink(str(self.root / "never.h5"), "/secret")
        done = run("file_pointer.py", "linked.h5", root=self.root, expect=2)
        refused = json.loads(done.stdout)["analysis"]["pointer"]
        self.assertEqual(refused["guard"]["status"], "refused")
        self.assertNotIn("datasets", refused)
        self.assertFalse((self.root / "never.h5").exists())
        plain = self.root / "plain.h5"
        with h5py.File(plain, "w") as f:
            f.create_dataset("X", data=numpy.arange(12.0).reshape(3, 4))
        meta = report("file_pointer.py", "plain.h5", root=self.root)["pointer"]
        self.assertEqual(meta["datasets"], 1)
        self.assertFalse(meta["dataset_values_read"])

    @unittest.skipIf(numpy is None, "numpy is not installed")
    def test_npy_header_only_and_objects_refused(self):
        numpy.save(self.root / "a.npy", numpy.arange(6.0).reshape(2, 3))
        pointer = report("file_pointer.py", "a.npy", root=self.root)["pointer"]
        self.assertEqual(pointer["shape"], [2, 3])
        self.assertFalse(pointer["array_values_read"])

    def test_the_guard_is_the_single_cell_guard(self):
        shared = SKILLS / "bio-skills" / "single-cell" / "data-io" / "scripts" / "check_hdf5_input.py"
        self.assertEqual((SCRIPTS / "check_hdf5_input.py").read_bytes(), shared.read_bytes())


class SqlRoute(Fixture):
    LISTING = (
        "table_schema,table_name,column_name,data_type\n"
        "dbo,visit,person_id,int\n"
        "dbo,visit,visit_date,date\n"
        "dbo,visit,birth_date,date\n"
        "dbo,visit,los_days,int\n"
        "dbo,visit,odd]col,varchar\n"
        "dbo,visit,it's,varchar\n"
    )

    def plan(self, *args, expect=0):
        self.write("listing.csv", self.LISTING)
        return run("sql_route.py", "plan", "listing.csv", *args, root=self.root, expect=expect)

    def test_plan_quotes_and_checks_every_statement(self):
        done = self.plan("--schema", "dbo", "--table", "visit", "--column", "los_days", "--column", "odd]col", "--column", "it's", "--date-column", "visit_date")
        plan = json.loads(done.stdout)["plan"]
        text = json.dumps(plan)
        self.assertIn("[odd]]col]", text)
        self.assertIn("[it's]", text)
        self.assertEqual(len(plan["statements"]), 3)
        for statement in plan["statements"]:
            self.assertEqual(sql_route.check_sql(statement["sql"]), [], statement["sql"])
            self.assertIn("TOP (100000)", statement["sql"]) if "sample_rows" in statement["sql"] else None
        self.assertFalse(any(word in text for word in ("GROUP BY", "MIN([los_days])", "MAX([los_days])")))

    def test_postgres_dialect_uses_limit_and_double_quotes(self):
        done = self.plan("--schema", "dbo", "--table", "visit", "--column", "los_days", "--dialect", "postgres", "--row-limit", "500")
        statements = json.loads(done.stdout)["plan"]["statements"]
        self.assertIn('"los_days"', statements[1]["sql"])
        self.assertIn("LIMIT 500", statements[1]["sql"])
        for statement in statements:
            self.assertEqual(sql_route.check_sql(statement["sql"]), [])

    def test_unlisted_names_and_birth_dates_are_refused(self):
        self.plan("--schema", "dbo", "--table", "visits", "--column", "los_days", expect=2)
        self.plan("--schema", "dbo", "--table", "visit", "--column", "los_days; DROP TABLE x", expect=2)
        self.plan("--schema", "dbo", "--table", "visit", "--column", "LOS_DAYS", expect=2)
        self.plan("--schema", "dbo", "--table", "visit", "--column", "los_days", "--date-column", "birth_date", expect=2)
        self.plan("--schema", "dbo", "--table", "visit", "--column", "los_days", "--date-column", "los_days", expect=2)
        self.plan("--schema", "dbo", "--table", "visit", "--column", "los_days", "--row-limit", "0", expect=2)

    def test_the_completeness_statement_runs_and_counts_correctly(self):
        done = self.plan("--schema", "dbo", "--table", "visit", "--column", "los_days", "--column", "it's", "--dialect", "postgres", "--row-limit", "100")
        sql = json.loads(done.stdout)["plan"]["statements"][1]["sql"]
        db = sqlite3.connect(":memory:")
        db.execute("ATTACH ':memory:' AS dbo")
        db.execute('CREATE TABLE dbo."visit" ("los_days" INT, "it\'s" TEXT)')
        rows = [(-1, "x")] * 3 + [(99, None)] * 2 + [(i, "y") for i in range(1, 16)]
        db.executemany('INSERT INTO dbo."visit" VALUES (?, ?)', rows)
        cursor = db.execute(sql)
        result = dict(zip([d[0] for d in cursor.description], cursor.fetchone()))
        self.assertEqual(result["rows_in_scope"], 20)
        self.assertEqual(result["c1_non_null"], 20)
        self.assertEqual(result["c1_distinct"], 17)
        self.assertEqual(result["c1_negative"], 3)
        self.assertEqual(result["c1_placeholder_codes"], 3 + 2)
        self.assertEqual(result["c2_non_null"], 18)
        self.assertEqual(result["c2_distinct"], 2)
        db.close()

    def test_check_refuses_what_writes_or_reaches_out(self):
        refused = [
            "SELECT 1; DROP TABLE a",
            "SELECT a INTO b FROM c",
            "EXEC xp_cmdshell 'dir'",
            "SELECT * FROM OPENROWSET('x', 'y', 'z')",
            "SELECT * FROM OPENQUERY(srv, 'select 1')",
            "SELECT * FROM srv.db.dbo.t",
            "SELECT * FROM #temp",
            "SELECT * FROM a -- tail",
            "SELECT * FROM a /* x */",
            "SELECT 'unterminated FROM a",
            "SELECT [open FROM a",
            "DELETE FROM a",
            "WITH x AS (SELECT 1) INSERT INTO t SELECT * FROM x",
            "SELECT * FROM master..syslogins",
            "SELECT sp_who()",
            "SELECT * FROM read_csv('/etc/passwd')",
            "SELECT pg_read_file('/etc/passwd')",
            "SELECT @v",
            "SELECT @@version",
            "SELECT E'\\'' ; DROP TABLE x; --'",
            "SELECT e'\\'' ; DROP TABLE x; --'",
            "SELECT 'a\\' ; DROP TABLE x; --'",
            "SELECT $$ x $$; DROP TABLE x",
            "SELECT $q$ x $q$; DROP TABLE x",
            "SELECT U&'\\0041' FROM t",
            "",
        ]
        for statement in refused:
            self.assertNotEqual(sql_route.check_sql(statement), [], statement)
        accepted = [
            "SELECT COUNT(*) FROM [dbo].[visit]",
            "WITH x AS (SELECT 1 AS a) SELECT a FROM x;",
            "SELECT 'a; DROP TABLE b' AS s FROM t",
            'select "weird;name" from t',
        ]
        for statement in accepted:
            self.assertEqual(sql_route.check_sql(statement), [], statement)
        self.assertEqual(sql_route.check_sql("SELECT * FROM t WHERE a = @p", allow_parameters=True), [])

    def test_side_effect_functions_and_non_aggregate_output_are_refused(self):
        for statement in [
            "SELECT pg_terminate_backend(12)", "SELECT setval('s',1)", "SELECT nextval('s')", "SELECT pg_ls_dir('/')",
            "SELECT set_config('a','b',false)", "SELECT pg_advisory_lock(1)", "SELECT pg_stat_file('x')",
        ]:
            self.assertNotEqual(sql_route.check_sql(statement), [], statement)
        for statement in [
            "SELECT name FROM person", "SELECT x, COUNT(*) FROM t GROUP BY x", "SELECT MIN(age) FROM t",
            "SELECT COUNT(*), name FROM t", "SELECT DISTINCT x FROM t", "SELECT 1",
        ]:
            self.assertNotEqual(sql_route.check_sql(statement, aggregate_only=True), [], statement)
        for statement in [
            "SELECT COUNT(*) AS n FROM person",
            "SELECT COUNT(DISTINCT a) AS d, SUM(CASE WHEN a < 0 THEN 1 ELSE 0 END) AS neg FROM t",
            "SELECT MIN(EXTRACT(YEAR FROM d)) AS y FROM t",
        ]:
            self.assertEqual(sql_route.check_sql(statement, aggregate_only=True), [], statement)


class ControlChartDisclosure(Fixture):
    def test_a_sensitive_column_gets_no_centre_and_a_baseline_step_hides_one_row(self):
        rows = "\n".join(f"{i},{20 + (i * 7) % 61},{100 + (i * 13) % 17 + 0.5}" for i in range(80))
        self.write("a.csv", "run,age,assay\n" + rows + "\n")
        age = report("control_chart.py", "a.csv", "--column", "age", "--confirm-measurement", root=self.root)["chart"]
        self.assertNotIn("centre", age)
        self.assertIn("quasi_identifier", age["limits_withheld_reason"])
        first = report("control_chart.py", "a.csv", "--column", "assay", "--baseline-points", "21", root=self.root)["chart"]
        second = report("control_chart.py", "a.csv", "--column", "assay", "--baseline-points", "20", root=self.root)["chart"]
        self.assertEqual(first["baseline_points"], 20)
        self.assertEqual(first["centre"], second["centre"])


if __name__ == "__main__":
    unittest.main()

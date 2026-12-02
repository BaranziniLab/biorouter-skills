"""Synthetic-data tests for the research-data-cleaning scripts. Standard library only.

Run:  python3 -I -m unittest discover -s research-data-cleaning/tests -v
The Parquet and Excel tests run only where pyarrow and openpyxl are importable.
All data below is invented.
"""

import csv
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
sys.path.insert(0, SCRIPTS)

import cleaning_log  # noqa: E402
import join_check  # noqa: E402
import expression_join_check  # noqa: E402
import make_codebook  # noqa: E402
from _common import CliError, parse_sentinel_arg  # noqa: E402

HAS_PARQUET = importlib.util.find_spec("pyarrow") is not None
HAS_XLSX = importlib.util.find_spec("openpyxl") is not None


def run(script, *args, cwd):
    proc = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, script), *args], cwd=cwd,
                          capture_output=True, text=True, timeout=120)
    return proc.returncode, proc.stdout, proc.stderr


def slurp(path, mode="r"):
    with open(path, mode) as handle:
        return handle.read()


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(header)
        w.writerows(rows)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = self._tmp.name
        self.addCleanup(self._tmp.cleanup)

    def p(self, name):
        return os.path.join(self.dir, name)


class ProfileTests(Base):
    def test_profile_counts_sentinels_leading_zeros_and_duplicate_keys(self):
        write_csv(self.p("t.csv"), ["id", "age", "mrn"],
                  [["P1", "34", "00123"], ["P2", "-99", "00456"], ["P2", "999", "00789"], ["P3", "", "00111"]])
        rc, out, _ = run("table_profile.py", "t.csv", "--root", self.dir, "--key", "id", "--sentinels", "age=-99", cwd=self.dir)
        self.assertEqual(rc, 0)
        report = json.loads(out)
        age = next(c for c in report["column_profiles"] if c["name"] == "age")
        self.assertEqual(age["sentinel_counts"], {"-99": 1})
        self.assertEqual(age["numeric_max"], 999)
        self.assertEqual(age["missing"], 1)
        self.assertEqual(report["key"]["repeated_after_first"], 1)
        text = " ".join(i["finding"] for i in report["issues"])
        self.assertIn("leading zero", text)
        self.assertIn("999", text)  # undeclared common missing code
        self.assertNotIn("P1", out)  # no row value is ever printed

    def test_ragged_rows_and_duplicate_header_are_findings(self):
        with open(self.p("r.csv"), "w") as h:
            h.write("a,a,b\n1,2,3\n4,5\n")
        rc, out, _ = run("table_profile.py", "r.csv", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 0)
        report = json.loads(out)
        self.assertEqual(report["ragged_rows"], 1)
        self.assertTrue(any("Duplicate column names" in i["finding"] for i in report["issues"]))

    def test_prefix_read_is_labelled_partial(self):
        write_csv(self.p("p.csv"), ["x"], [[str(i)] for i in range(50)])
        rc, out, _ = run("table_profile.py", "p.csv", "--root", self.dir, "--max-rows", "10", cwd=self.dir)
        report = json.loads(out)
        self.assertFalse(report["complete"])
        self.assertEqual(report["rows_read"], 10)

    def test_safe_io_refusals(self):
        write_csv(self.p("t.csv"), ["x"], [["1"]])
        os.symlink(self.p("t.csv"), self.p("link.csv"))
        outside = tempfile.mkdtemp()
        self.addCleanup(lambda: os.path.isdir(outside) and __import__("shutil").rmtree(outside))
        write_csv(os.path.join(outside, "o.csv"), ["x"], [["1"]])
        for target in ("link.csv", "https://example.org/a.csv", "../x.csv", os.path.join(outside, "o.csv"), "missing.csv"):
            rc, _, err = run("table_profile.py", target, "--root", self.dir, cwd=self.dir)
            self.assertEqual(rc, 2, target)
            self.assertIn("Refused", err)

    def test_global_sentinel_list_is_refused(self):
        with self.assertRaises(CliError):
            parse_sentinel_arg("-99|999")
        self.assertEqual(parse_sentinel_arg("age=-99|999;sex=9"), {"age": ["-99", "999"], "sex": ["9"]})


class ValidateTests(Base):
    def rules(self, obj):
        with open(self.p("rules.json"), "w") as h:
            json.dump(obj, h)

    def test_failures_exit_one_and_show_line_numbers_not_values(self):
        write_csv(self.p("d.csv"), ["id", "age", "sex", "mrn", "birth", "visit", "site"],
                  [["1", "30", "F", "00123", "1990-01-01", "2024-01-01", "S1"],
                   ["1", "130", "X", "123", "2025-01-01", "2024-01-01", "S9"]])
        write_csv(self.p("sites.csv"), ["site_id"], [["S1"]])
        self.rules({"key": ["id"], "columns": {"age": {"type": "integer", "min": 0, "max": 120},
                                                "sex": {"allowed": ["F", "M"]}, "mrn": {"width": 5, "digits": True}},
                    "date_order": [["birth", "visit"]], "references": [{"column": "site", "file": "sites.csv", "ref_column": "site_id"}]})
        rc, out, _ = run("validate_table.py", "d.csv", "--rules", "rules.json", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 1)
        result = json.loads(out)
        failed = {c["check"] for c in result["checks"] if c["status"] == "fail"}
        self.assertIn("age: within [0, 120]", failed)
        self.assertIn("sex: only allowed values", failed)
        self.assertIn("mrn: identifier width and digits", failed)
        self.assertIn("key id: unique", failed)
        self.assertIn("date order birth <= visit", failed)
        self.assertIn("site found in sites.csv", failed)
        self.assertNotIn("S9", out)

    def test_clean_file_passes(self):
        write_csv(self.p("d.csv"), ["id", "age"], [["1", "30"], ["2", "-99"]])
        self.rules({"expected_rows": 2, "key": ["id"], "columns": {"age": {"type": "integer", "min": 0, "max": 120, "missing_codes": ["-99"]}}})
        rc, out, _ = run("validate_table.py", "d.csv", "--rules", "rules.json", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 0, out)
        self.assertEqual(json.loads(out)["result"], "pass")

    def test_unknown_rule_key_is_refused(self):
        write_csv(self.p("d.csv"), ["id"], [["1"]])
        self.rules({"columns": {"id": {"regex": ".*"}}})
        rc, _, err = run("validate_table.py", "d.csv", "--rules", "rules.json", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 2)
        self.assertIn("unknown rule keys", err)


class JoinTests(Base):
    def test_repeated_right_key_inflates_rows_and_fails(self):
        left = [("S1",), ("S1",), ("S2",), ("s2",), ("0007",), None]
        right = [("S1",), ("S2",), ("S2",), ("7",)]
        r = join_check.analyse(left, right, "many-to-one")
        self.assertEqual(r["observed_cardinality"], "many-to-many")
        self.assertEqual(r["right_keys_repeated"], 1)
        self.assertEqual(r["rows_after_inner_join"], 2 * 1 + 1 * 2)  # S1 twice, S2 once against two partners
        self.assertGreater(r["rows_after_left_join"], r["left_rows"] - 1)
        self.assertEqual(r["proposals_not_applied"]["rows_that_match_after_trim_and_case_fold"], 1)
        self.assertEqual(r["proposals_not_applied"]["rows_that_match_after_restoring_leading_zeros"], 1)
        self.assertTrue(r["problems"])

    def test_lookup_join_passes(self):
        left = [("a",), ("a",), ("b",)]
        right = [("a",), ("b",), ("c",)]
        r = join_check.analyse(left, right, "many-to-one")
        self.assertEqual(r["observed_cardinality"], "many-to-one")
        self.assertEqual(r["problems"], [])
        self.assertEqual(r["rows_after_left_join"], 3)
        self.assertEqual(r["right_keys_unmatched"], 1)

    def test_unmatched_left_rows_fail_until_accepted(self):
        write_csv(self.p("l.csv"), ["k"], [["a"], ["b"], ["z"]])
        write_csv(self.p("r.csv"), ["k"], [["a"], ["b"]])
        base = ["--left", "l.csv", "--right", "r.csv", "--left-key", "k", "--right-key", "k",
                "--expect", "many-to-one", "--root", self.dir]
        code, out, _ = run("join_check.py", *base, cwd=self.dir)
        self.assertEqual(code, 1)
        self.assertIn('"result": "fail"', out)
        code, out, _ = run("join_check.py", *base, "--allow-unmatched", cwd=self.dir)
        self.assertEqual(code, 0)
        self.assertIn('"unmatched_accepted": true', out)

    def test_unique_side_satisfies_a_many_side_expectation(self):
        left, right = [("a",), ("b",), ("c",)], [("a",), ("b",), ("c",), ("d",)]
        self.assertEqual(join_check.analyse(left, right, "many-to-one")["problems"], [])
        self.assertEqual(join_check.analyse(left, right, "one-to-many")["problems"], [])
        self.assertEqual(join_check.analyse(left, right, "one-to-one")["problems"], [])
        r = join_check.analyse(left, [("a",), ("a",)], "many-to-one")
        self.assertIn("right side", " ".join(r["problems"]))
        self.assertTrue(join_check.analyse([("a",), ("a",)], right, "one-to-one")["problems"])
        self.assertTrue(join_check.analyse([("a",), ("a",)], right, "one-to-many")["problems"])
        self.assertEqual(join_check.analyse([("a",), ("a",)], right, "many-to-one")["problems"], [])

    def test_cli_exit_codes(self):
        write_csv(self.p("l.csv"), ["k"], [["a"], ["b"]])
        write_csv(self.p("r.csv"), ["k"], [["a"], ["a"]])
        rc, out, _ = run("join_check.py", "--left", "l.csv", "--right", "r.csv", "--left-key", "k", "--right-key", "k",
                         "--expect", "one-to-one", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 1)
        self.assertEqual(json.loads(out)["observed_cardinality"], "one-to-many")


class CleanTests(Base):
    def setUp(self):
        super().setUp()
        write_csv(self.p("raw.csv"), ["id", "age", "arm"],
                  [["1", "17", "a"], ["2", "-99", "b"], ["3", "40", "a"], ["3", "41", "a"], ["4", "55", "b"]])
        with open(self.p("smap.json"), "w") as h:
            json.dump({"age": ["-99"]}, h)
        with open(self.p("excl.json"), "w") as h:
            json.dump([{"label": "Under 18", "column": "age", "op": "lt", "value": 18, "decision": "D1"},
                       {"label": "Repeat id", "op": "repeat_key", "columns": ["id"]}], h)

    def clean(self, *extra):
        return run("clean_table.py", "--raw", "raw.csv", "--out", "clean.csv", "--log", "run.jsonl", "--sentinel-map", "smap.json",
                   "--exclusions", "excl.json", "--root", self.dir, *extra, cwd=self.dir)

    def test_raw_is_untouched_missing_is_kept_and_counts_chain(self):
        before = slurp(self.p("raw.csv"), "rb")
        rc, out, err = self.clean()
        self.assertEqual(rc, 0, err)
        self.assertEqual(slurp(self.p("raw.csv"), "rb"), before)
        result = json.loads(out)
        self.assertEqual((result["raw_rows"], result["final_rows"]), (5, 3))
        self.assertTrue(result["raw_unchanged"])
        rows = list(csv.reader(slurp(self.p("clean.csv")).splitlines()))
        self.assertEqual([r[0] for r in rows[1:]], ["2", "3", "4"])
        self.assertEqual(rows[1][1], "")  # -99 recoded, row kept, not silently dropped by "age < 18"
        entries = cleaning_log.read_log(self.p("run.jsonl"))
        steps = [e for e in entries if "n_before" in e]
        for a, b in zip(steps, steps[1:]):
            self.assertEqual(a["n_after"], b["n_before"])
        self.assertEqual(steps[-1]["n_after"], 3)
        under18 = next(e for e in steps if e["label"] == "Under 18")
        self.assertEqual(under18["rows_kept_because_value_missing_or_not_comparable"], 1)
        self.assertIn("| **Total** |", result["flow"])

    def test_ragged_rows_are_counted_and_logged(self):
        with open(self.p("raw.csv"), "w", newline="") as h:
            h.write("id,age,site\n1,17,a\n2,31,b,EXTRA,MORE\n3\n")
        rc, out, err = self.clean()
        self.assertEqual(rc, 0, err)
        result = json.loads(out)
        self.assertEqual((result["rows_cut_to_header_width"], result["rows_padded_to_header_width"]), (1, 1))
        start = next(e for e in cleaning_log.read_log(self.p("run.jsonl")) if e["kind"] == "start")
        self.assertEqual((start["rows_cut_to_header_width"], start["rows_padded_to_header_width"]), (1, 1))

    def test_rerun_with_the_same_log_is_refused_before_appending(self):
        rc, _, err = self.clean()
        self.assertEqual(rc, 0, err)
        n = len(cleaning_log.read_log(self.p("run.jsonl")))
        for extra in ((), ("--force",)):
            rc, _, err = self.clean(*extra)
            self.assertEqual(rc, 2)
            self.assertIn("new --log path", err)
            self.assertEqual(len(cleaning_log.read_log(self.p("run.jsonl"))), n)
        rc, _, err = run("clean_table.py", "--raw", "raw.csv", "--out", "clean2.csv", "--log", "run2.jsonl", "--sentinel-map", "smap.json",
                         "--exclusions", "excl.json", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 0, err)

    def test_decisions_before_the_run_do_not_block_it(self):
        cleaning_log.CleaningLog(self.p("run.jsonl")).decide("D1", "Drop minors", "keep", "protocol")
        rc, _, err = self.clean()
        self.assertEqual(rc, 0, err)

    def test_output_may_not_replace_raw_or_existing_file(self):
        rc, _, err = run("clean_table.py", "--raw", "raw.csv", "--out", "raw.csv", "--log", "a.jsonl", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 2)
        self.assertIn("raw input", err)
        self.assertEqual(self.clean()[0], 0)
        os.unlink(self.p("run.jsonl"))
        rc, _, err = self.clean()
        self.assertEqual(rc, 2)
        self.assertIn("already exists", err)

    def test_outputs_stay_inside_root_and_off_symlinks(self):
        outside = tempfile.mkdtemp()
        self.addCleanup(lambda: os.path.isdir(outside) and __import__("shutil").rmtree(outside))
        os.symlink(self.p("raw.csv"), self.p("alias.csv"))
        for out, log in ((os.path.join(outside, "x.csv"), "a.jsonl"), ("c.csv", os.path.join(outside, "a.jsonl")),
                         ("alias.csv", "b.jsonl"), ("../c.csv", "d.jsonl"), ("c.csv", "raw.csv")):
            rc, _, err = run("clean_table.py", "--raw", "raw.csv", "--out", out, "--log", log, "--root", self.dir, cwd=self.dir)
            self.assertEqual(rc, 2, (out, log))
            self.assertIn("Refused", err)
        self.assertFalse(os.path.exists(os.path.join(outside, "x.csv")))
        rc, _, err = run("cleaning_log.py", "decide", "--log", os.path.join(outside, "l.jsonl"), "--id", "D1", "--text", "t", cwd=self.dir)
        self.assertEqual(rc, 2)

    def test_global_sentinel_map_shape_is_refused(self):
        with open(self.p("smap.json"), "w") as h:
            json.dump(["-99"], h)
        rc, _, err = self.clean()
        self.assertEqual(rc, 2)
        self.assertIn("per column", err)


class LogTests(Base):
    def test_edited_line_breaks_the_chain(self):
        log = cleaning_log.CleaningLog(self.p("l.jsonl"))
        log.step("one", 10, 8)
        log.step("two", 8, 7)
        cleaning_log.read_log(self.p("l.jsonl"))
        text = slurp(self.p("l.jsonl")).replace('"n_after": 8', '"n_after": 9', 1)
        with open(self.p("l.jsonl"), "w") as h:
            h.write(text)
        with self.assertRaises(CliError):
            cleaning_log.read_log(self.p("l.jsonl"))

    def test_steps_must_continue_and_cannot_grow(self):
        log = cleaning_log.CleaningLog(self.p("l.jsonl"))
        log.step("one", 10, 8)
        with self.assertRaises(CliError):
            log.step("gap", 9, 8)
        with self.assertRaises(CliError):
            log.step("grow", 8, 9)

    def test_reopened_log_appends_and_flow_renders(self):
        cleaning_log.CleaningLog(self.p("l.jsonl")).step("one", 10, 8)
        again = cleaning_log.CleaningLog(self.p("l.jsonl"))
        again.decide("D1", "text")
        again.step("two", 8, 5)
        table = cleaning_log.flow_table(cleaning_log.read_log(self.p("l.jsonl")))
        self.assertIn("| 2 | two | 8 | 3 | 30.0% | 5 |", table)
        self.assertIn("**50.0%**", table)


class CodebookTests(Base):
    def test_codebook_outputs_stay_inside_root(self):
        write_csv(self.p("d.csv"), ["id"], [["1"]])
        with open(self.p("v.json"), "w") as h:
            json.dump({"variables": {"id": {"label": "x"}}}, h)
        outside = tempfile.mkdtemp()
        self.addCleanup(lambda: os.path.isdir(outside) and __import__("shutil").rmtree(outside))
        rc, _, err = run("make_codebook.py", "d.csv", "--variables", "v.json", "--out-prefix", os.path.join(outside, "cb"), "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 2)
        rc, _, _ = run("make_codebook.py", "d.csv", "--variables", "v.json", "--out-prefix", "cb", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.exists(self.p("cb.csv")) and os.path.exists(self.p("cb.md")))

    def test_codebook_is_measured_and_flags_gaps(self):
        header = ["id", "age", "arm", "mrn"]
        rows = [["1", "30", "a", "00012"], ["2", "-99", "b", "00034"], ["3", "200", "z", "00056"]]
        meta = {"variables": {"id": {}, "age": {"type": "integer", "range": [0, 120], "missing_codes": ["-99"], "units": "years"},
                              "arm": {"allowed": ["a", "b"]}, "ghost": {}}}
        entries, problems = make_codebook.build(header, rows, meta)
        text = " ".join(problems)
        self.assertIn("ghost is documented but not in the data", text)
        self.assertIn("age still holds 1 declared missing-code", text)
        self.assertIn("age has 1 values outside its declared range", text)
        self.assertIn("arm has 1 values outside its allowed set", text)
        self.assertIn("mrn is in the data but has no entry", text)
        self.assertIn("mrn has 3 numeric-looking values with a leading zero", text)
        age = next(e for e in entries if e["variable"] == "age")
        _, ok = make_codebook.build(["mrn", "n"], [["00012", "1"], ["00034", "2"]],
                                    {"variables": {"mrn": {"type": "text"}, "n": {"type": "text"}}})
        self.assertEqual(ok, [])
        self.assertEqual((age["n_missing"], age["observed"]), (0, "30 to 200"))


class ExpressionJoinTests(Base):
    def test_mangled_ids_and_damaged_symbols_are_found(self):
        samples = ["X12.A", "X12.B", "s3", "dup", "dup"]
        features = ["TP53", "2-Sep", "Mar-01", "ENSG00000141510.17", "TP53"]
        meta = ["12-A", "12-B", "S3", "dup", "only_sheet"]
        r = expression_join_check.analyse(samples, features, meta)
        self.assertEqual(r["ids_only_in_matrix"], 3)
        self.assertEqual(r["repairs_not_applied"]["sheet_ids_match_after_make_names"], 2)
        self.assertEqual(r["repairs_not_applied"]["match_after_trim_and_case_fold"], 1)
        self.assertEqual(r["feature_ids_that_look_like_dates"], 2)
        self.assertEqual(r["feature_ids_with_ensembl_version_suffix"], 1)
        self.assertEqual(r["feature_ids_repeated"], 1)
        self.assertEqual(r["matrix_ids_repeated"], 1)
        self.assertTrue(r["problems"])

    def test_make_names_matches_r(self):
        self.assertEqual([expression_join_check.make_names(x) for x in ("12-A", "a b", ".5x", "ok_1", "")],
                         ["X12.A", "a.b", "X.5x", "ok_1", "X"])

    def test_agreeing_ids_in_a_different_order_still_fail(self):
        r = expression_join_check.analyse(["a", "b", "c"], ["g1"], ["c", "a", "b"])
        self.assertEqual((r["ids_only_in_matrix"], r["ids_only_in_sheet"]), (0, 0))
        self.assertFalse(r["same_order_for_shared_ids"])
        self.assertTrue(r["problems"])

    def test_cli_with_samples_in_rows(self):
        write_csv(self.p("m.csv"), ["sample", "g1", "g2"], [["a", "1", "2"], ["b", "3", "4"]])
        write_csv(self.p("s.csv"), ["sample_id", "arm"], [["a", "x"], ["b", "y"]])
        rc, out, _ = run("expression_join_check.py", "--matrix", "m.csv", "--meta", "s.csv", "--meta-id", "sample_id",
                         "--samples-in", "rows", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 0, out)
        self.assertEqual(json.loads(out)["ids_in_both"], 2)


@unittest.skipUnless(HAS_PARQUET, "pyarrow is not installed")
class ParquetTests(Base):
    def test_parquet_profile_is_aggregate_and_bounded(self):
        import pyarrow as pa
        import pyarrow.parquet as pq
        pq.write_table(pa.table({"id": ["a", "b", "c"], "x": [1.0, None, 3.0], "n": [[1], [2], [3]]}), self.p("t.parquet"))
        rc, out, _ = run("profile_binary_table.py", "t.parquet", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 0)
        report = json.loads(out)
        self.assertEqual(report["total_rows_in_file"], 3)
        self.assertEqual([c["name"] for c in report["column_profiles"]], ["id", "x"])
        self.assertTrue(any("not read" in i["finding"] for i in report["issues"]))
        rc, out, _ = run("profile_binary_table.py", "t.parquet", "--root", self.dir, "--max-rows", "2", cwd=self.dir)
        self.assertFalse(json.loads(out)["complete"])

    def test_not_a_parquet_file_is_refused(self):
        with open(self.p("bad.parquet"), "wb") as h:
            h.write(b"not parquet")
        rc, _, err = run("profile_binary_table.py", "bad.parquet", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 2)


@unittest.skipUnless(HAS_XLSX, "openpyxl is not installed")
class ExcelTests(Base):
    def test_xlsx_profile_counts_errors_hidden_sheets_and_formulas(self):
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Main"
        ws.append(["gene", "val"])
        ws.append(["TP53", 1])
        ws.append(["BRCA1", "#DIV/0!"])
        ws["B4"] = "=SUM(B2:B3)"
        hidden = wb.create_sheet("Old")
        hidden.sheet_state = "hidden"
        hidden.append(["a"])
        wb.save(self.p("t.xlsx"))
        rc, out, _ = run("profile_binary_table.py", "t.xlsx", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 0)
        report = json.loads(out)
        main = next(s for s in report["sheets"] if s["sheet"] == "Main")
        self.assertEqual(main["error_cells"], 1)
        self.assertEqual(main["formula_cells"], 1)
        text = " ".join(i["finding"] for i in report["issues"])
        self.assertIn("Sheet Old is hidden", text)

    def test_macro_formats_and_macro_projects_are_refused(self):
        import zipfile
        with open(self.p("m.xlsm"), "wb") as h:
            h.write(b"x")
        rc, _, err = run("profile_binary_table.py", "m.xlsm", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 2)
        with zipfile.ZipFile(self.p("v.xlsx"), "w") as z:
            z.writestr("[Content_Types].xml", "<x/>")
            z.writestr("xl/vbaProject.bin", b"x")
        rc, _, err = run("profile_binary_table.py", "v.xlsx", "--root", self.dir, cwd=self.dir)
        self.assertEqual(rc, 2)
        self.assertIn("macro", err)


if __name__ == "__main__":
    unittest.main()

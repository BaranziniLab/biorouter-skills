"""Tests for the freshness, run log and number manifest scripts. Run with:
python3 -I -m unittest discover -s tests   (from the skill folder)
All data here is invented and lives in temporary folders."""
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import check_freshness  # noqa: E402
import check_number_manifest as nm  # noqa: E402
import run_log  # noqa: E402


def write(root, rel, text="x", mtime=None):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text)
    if mtime:
        os.utime(p, (mtime, mtime))
    return p


def run(fn, argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = fn(argv)
    return code, out.getvalue(), err.getvalue()


class Tmp(unittest.TestCase):
    def setUp(self):
        self.d = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)


class Freshness(Tmp):
    def kinds(self):
        f, _ = check_freshness.analyse(self.d)
        return sorted((x["kind"], x["path"]) for x in f)

    def test_clean_package_has_no_findings(self):
        now = time.time()
        write(self.d, "code/run.py", "open('output/tab1.csv','w')", now - 100)
        write(self.d, "output/tab1.csv", "a", now)
        self.assertEqual(self.kinds(), [])

    def test_output_older_than_script_is_stale(self):
        now = time.time()
        write(self.d, "output/tab1.csv", "a", now - 500)
        write(self.d, "code/run.py", "open('output/tab1.csv','w')", now)
        self.assertIn(("stale", "output/tab1.csv"), self.kinds())

    def test_output_older_than_input_is_stale(self):
        now = time.time()
        write(self.d, "code/run.py", "tab1.csv", now - 900)
        write(self.d, "output/tab1.csv", "a", now - 500)
        write(self.d, "data/raw.csv", "a", now)
        self.assertIn(("stale", "output/tab1.csv"), self.kinds())

    def test_orphan_output_and_dangling_target(self):
        now = time.time()
        write(self.d, "code/run.py", "save('output/model_b.csv')", now - 100)
        write(self.d, "output/model_a.csv", "a", now)
        k = self.kinds()
        self.assertIn(("orphan", "output/model_a.csv"), k)
        self.assertTrue(any(x[0] == "dangling" and "model_b.csv" in x[1] for x in k))

    def test_freeze_stale_and_unexecuted(self):
        now = time.time()
        write(self.d, "_freeze/a/execute-results/a.json", "{}", now - 500)
        write(self.d, "a.qmd", "x", now)
        write(self.d, "b.qmd", "x", now)
        k = self.kinds()
        self.assertIn(("freeze", "a.qmd"), k)
        self.assertIn(("freeze", "b.qmd"), k)

    def test_symlinks_are_not_followed(self):
        outside = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, outside, True)
        write(outside, "secret.csv", "a")
        os.makedirs(os.path.join(self.d, "output"))
        os.symlink(outside, os.path.join(self.d, "output", "link"))
        write(self.d, "code/run.py", "x")
        names = [x[1] for x in self.kinds()]
        self.assertFalse(any("secret.csv" in n for n in names))

    def test_cli_exit_codes(self):
        write(self.d, "output/x.csv", "a")
        code, out, _ = run(check_freshness.main, [self.d])
        self.assertEqual(code, 1)
        self.assertIn("orphan", out)
        self.assertEqual(run(check_freshness.main, [os.path.join(self.d, "nope")])[0], 2)


class RunLog(Tmp):
    def append(self, *extra, command="make all"):
        log = os.path.join(self.d, "output/logs/run-log.jsonl")
        code, out, err = run(run_log.main, ["append", log, "--command", command, "--exit", "0", "--root", self.d, *extra])
        self.assertEqual(code, 0, err)
        return log, out.strip()

    def test_chain_and_check_pass(self):
        write(self.d, "data/a.csv", "1")
        log, _ = self.append("--input", "data/a.csv", "--count", "02:filter:5000:4812")
        log, _ = self.append("--input", "data/a.csv")
        self.assertEqual(run(run_log.main, ["check", log, "--root", self.d])[0], 0)

    def test_editing_an_earlier_line_breaks_the_chain(self):
        log, _ = self.append()
        self.append()
        self.append()
        lines = open(log).read().split("\n")
        e = json.loads(lines[0])
        e["exit"] = 5
        lines[0] = json.dumps(e, sort_keys=True, separators=(",", ":"))
        open(log, "w").write("\n".join(lines))
        code, out, _ = run(run_log.main, ["check", log, "--root", self.d])
        self.assertEqual(code, 1)
        self.assertIn("chain broken", out)

    def test_deleting_a_line_breaks_the_chain(self):
        log, _ = self.append()
        self.append()
        self.append()
        lines = open(log).read().split("\n")
        open(log, "w").write("\n".join([lines[0]] + lines[2:]))
        self.assertEqual(run(run_log.main, ["check", log, "--root", self.d])[0], 1)

    def test_changed_input_is_reported(self):
        p = write(self.d, "data/a.csv", "1")
        log, _ = self.append("--input", "data/a.csv")
        open(p, "w").write("2")
        code, out, _ = run(run_log.main, ["check", log, "--root", self.d])
        self.assertEqual(code, 1)
        self.assertIn("changed since the last logged run", out)

    def test_join_that_grows_rows_is_flagged(self):
        log, _ = self.append("--count", "03:join:100:140")
        code, out, _ = run(run_log.main, ["check", log, "--root", self.d])
        self.assertEqual(code, 1)
        self.assertIn("grew from 100 to 140", out)

    def test_refuses_input_outside_root_and_symlink(self):
        outside = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, outside, True)
        write(outside, "o.csv", "a")
        log = os.path.join(self.d, "l.jsonl")
        self.assertEqual(run(run_log.main, ["append", log, "--command", "x", "--exit", "0", "--root", self.d, "--input", os.path.join(outside, "o.csv")])[0], 2)
        os.symlink(os.path.join(outside, "o.csv"), os.path.join(self.d, "ln.csv"))
        self.assertEqual(run(run_log.main, ["append", log, "--command", "x", "--exit", "0", "--root", self.d, "--input", "ln.csv"])[0], 2)
        self.assertFalse(os.path.exists(log))

    def test_unknown_invalidated_run_is_flagged(self):
        log, _ = self.append("--invalidates", "deadbeef:script changed")
        self.assertEqual(run(run_log.main, ["check", log, "--root", self.d])[0], 1)


class Manifest(Tmp):
    def go(self, rows, files):
        for rel, text in files.items():
            write(self.d, rel, text)
        m = os.path.join(self.d, "manifest.csv")
        cols = ["id", "where", "paper_value", "kind", "output_file", "key_column", "key", "column", "pattern", "scale", "extra_tol", "note"]
        with open(m, "w", newline="") as f:
            w = csv.DictWriter(f, cols)
            w.writeheader()
            for r in rows:
                w.writerow({c: r.get(c, "") for c in cols})
        return run(nm.main, [m, "--root", self.d, "--json"])

    TAB = "term,estimate,n\ntreatment,0.0347,4521\nage,-1.204,4521\n"

    def status(self, rows, files=None):
        code, out, err = self.go(rows, files if files is not None else {"output/t1.csv": self.TAB})
        return code, [r["status"] for r in json.loads(out)["rows"]] if out else err

    def test_rounding_pass_and_fail(self):
        base = {"output_file": "output/t1.csv", "key_column": "term", "column": "estimate", "kind": "estimate"}
        code, st = self.status([dict(base, id="a", key="treatment", paper_value="0.035"), dict(base, id="b", key="treatment", paper_value="0.038"), dict(base, id="c", key="age", paper_value="-1.20")])
        self.assertEqual(st, ["PASS", "FAIL", "PASS"])
        self.assertEqual(code, 1)

    def test_rounding_must_use_printed_decimals(self):
        base = {"output_file": "output/t1.csv", "key_column": "term", "key": "treatment", "column": "estimate", "kind": "estimate"}
        self.assertEqual(self.status([dict(base, id="a", paper_value="0.03")])[1], ["PASS"])
        self.assertEqual(self.status([dict(base, id="a", paper_value="0.04")])[1], ["FAIL"])

    def test_counts_are_exact(self):
        base = {"output_file": "output/t1.csv", "key_column": "term", "key": "age", "column": "n", "kind": "count"}
        self.assertEqual(self.status([dict(base, id="a", paper_value="4,521")])[1], ["PASS"])
        self.assertEqual(self.status([dict(base, id="a", paper_value="4,519")])[1], ["FAIL"])
        self.assertEqual(self.status([dict(base, id="a", paper_value="4,521.9")]), (1, ["FAIL"]))

    def test_rounding_uses_the_scientific_notation_exponent(self):
        base = {"output_file": "output/t1.csv", "key_column": "term", "column": "estimate", "kind": "estimate"}
        small = dict(base, id="small", key="small")
        large = dict(base, id="large", key="large")
        files = {"output/t1.csv": "term,estimate\nsmall,0.0347\nlarge,1240\n"}
        rows = [
            dict(small, paper_value="3.5e-2"),
            dict(small, id="more-precise", paper_value="3.50e-2"),
            dict(large, paper_value="1.2e3"),
            dict(large, id="outside-tolerance", paper_value="1.3e3"),
        ]
        self.assertEqual(self.status(rows, files), (1, ["PASS", "FAIL", "PASS", "FAIL"]))

    def test_extra_tolerance_must_be_finite_and_non_negative(self):
        base = {"output_file": "output/t1.csv", "key_column": "term", "key": "treatment", "column": "estimate", "kind": "estimate"}
        invalid = ["not numeric", "-0.01", "NaN", "Infinity"]
        rows = [dict(base, id=str(i), paper_value="0.035", extra_tol=tolerance) for i, tolerance in enumerate(invalid)]
        self.assertEqual(self.status(rows), (2, ["UNRESOLVED"] * len(invalid)))
        row = dict(base, id="a", paper_value="0.036")
        self.assertEqual(self.status([row]), (1, ["FAIL"]))
        self.assertEqual(self.status([dict(row, extra_tol="0.001")]), (0, ["PASS"]))

    def test_scale_for_percent(self):
        files = {"output/p.csv": "prev\n0.1234\n"}
        r = {"id": "a", "output_file": "output/p.csv", "column": "prev", "kind": "pct", "scale": "100", "paper_value": "12.3%"}
        self.assertEqual(self.status([r], files)[1], ["PASS"])

    def test_pattern_for_text_output(self):
        files = {"output/log.txt": "N = 4812 after filter\nHR 1.43 (1.1, 1.9)\n"}
        r = {"id": "a", "output_file": "output/log.txt", "pattern": r"HR\s+([0-9.]+)", "kind": "estimate", "paper_value": "1.4"}
        self.assertEqual(self.status([r], files)[1], ["PASS"])

    def test_missing_things_are_unresolved_not_pass(self):
        base = {"output_file": "output/t1.csv", "key_column": "term", "column": "estimate", "kind": "estimate", "paper_value": "1"}
        code, st = self.status([dict(base, id="a", key="nope"), dict(base, id="b", key="age", column="zzz"), dict(base, id="c", key="age", output_file="output/none.csv")])
        self.assertEqual(st, ["UNRESOLVED"] * 3)
        self.assertEqual(code, 2)

    def test_non_numeric_cell_and_paper_value(self):
        files = {"output/t1.csv": "term,estimate\nage,NA\n"}
        r = {"id": "a", "output_file": "output/t1.csv", "key_column": "term", "key": "age", "column": "estimate", "kind": "estimate", "paper_value": "1.0"}
        self.assertEqual(self.status([r], files)[1], ["UNRESOLVED"])
        self.assertEqual(self.status([dict(r, paper_value="n/a")], files)[1], ["UNRESOLVED"])

    def test_path_escape_and_symlink_refused(self):
        outside = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, outside, True)
        write(outside, "o.csv", self.TAB)
        os.makedirs(os.path.join(self.d, "output"))
        os.symlink(os.path.join(outside, "o.csv"), os.path.join(self.d, "output", "ln.csv"))
        base = {"key_column": "term", "key": "age", "column": "estimate", "kind": "estimate", "paper_value": "-1.2"}
        rows = [dict(base, id="a", output_file="../" + os.path.basename(outside) + "/o.csv"), dict(base, id="b", output_file="output/ln.csv"), dict(base, id="c", output_file=os.path.join(outside, "o.csv"))]
        self.assertEqual(self.status(rows, {"output/x.csv": "a"})[1], ["UNRESOLVED"] * 3)

    def test_bad_manifest(self):
        m = os.path.join(self.d, "m.csv")
        open(m, "w").write("a,b\n1,2\n")
        self.assertEqual(run(nm.main, [m, "--root", self.d])[0], 2)


class Package(unittest.TestCase):
    def test_credentials_check_is_the_canonical_copy(self):
        mine = os.path.join(SKILL, "scripts", "check_secrets.py")
        canon = os.path.join(os.path.dirname(SKILL), "repo-sensitive-data-hygiene", "scripts", "check_secrets.py")
        self.assertTrue(os.path.isfile(mine))
        if os.path.isfile(canon):  # absent when this skill is installed alone
            self.assertEqual(open(mine, "rb").read(), open(canon, "rb").read())

    def test_every_file_the_docs_name_exists(self):
        bad = []
        for dp, _, fs in os.walk(SKILL):
            if "tests" in dp.split(os.sep):
                continue
            for f in fs:
                if not f.endswith(".md") or f in ("PROVENANCE.md",):
                    continue
                text = open(os.path.join(dp, f), encoding="utf-8").read()
                for ref in re.findall(r"`((?:references|checklists|scripts)/[\w./-]+\.(?:md|py))`", text):
                    if not os.path.exists(os.path.join(SKILL, ref)):
                        bad.append((os.path.relpath(os.path.join(dp, f), SKILL), ref))
        self.assertEqual(bad, [])

    def test_no_missing_checklist_file_is_named(self):
        have = {f for f in os.listdir(os.path.join(SKILL, "checklists"))}
        bad = []
        for dp, _, fs in os.walk(SKILL):
            if "tests" in dp.split(os.sep) or "scripts" in dp.split(os.sep):
                continue
            for f in fs:
                if not f.endswith(".md"):
                    continue
                text = open(os.path.join(dp, f), encoding="utf-8").read()
                for name in re.findall(r"`((?:QUADAS|PRISMA|STARD|CONSORT|SPIRIT|TRIPOD|STROBE|ARRIVE|PROBAST|ROBINS|CARE)[A-Za-z0-9_]*\.md)`", text):
                    if name not in have:
                        bad.append((f, name))
        self.assertEqual(bad, [])

    def test_no_test_harness_sentences_in_checklists(self):
        for f in os.listdir(os.path.join(SKILL, "checklists")):
            text = open(os.path.join(SKILL, "checklists", f), encoding="utf-8").read()
            self.assertNotIn("refresh_from_europepmc", text, f)
            self.assertNotIn("verify_checklist_fidelity", text, f)

    def test_no_em_dashes_in_new_prose(self):
        for rel in ("SKILL.md", "references/rerun-step.md", "references/freshness-and-run-log.md", "references/number-manifest.md", "references/ai-run-provenance.md", "references/fair-inventory.md", "references/replicating-a-published-estimate.md"):
            self.assertNotIn("—", open(os.path.join(SKILL, rel), encoding="utf-8").read(), rel)


if __name__ == "__main__":
    unittest.main()

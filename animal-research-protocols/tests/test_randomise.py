"""Run: python3 -I tests/test_randomise.py. Invented data only."""
import csv
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "randomise.py")


def run(*args):
    return subprocess.run([sys.executable, "-I", SCRIPT, *args], capture_output=True, text=True)


class RandomiseTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.units = os.path.join(self.d, "units.csv")
        with open(self.units, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["unit_id", "sex"])
            for i in range(1, 19):
                w.writerow(["cage%02d" % i, "F" if i % 2 else "M"])
        self.sheet = os.path.join(self.d, "sheet.csv")
        self.key = os.path.join(self.d, "key.csv")

    def alloc(self, seed="7", extra=()):
        return run("allocate", "--units", self.units, "--groups", "vehicle,treated", "--block-size", "4",
                   "--seed", seed, "--strata", "sex", "--out-sheet", self.sheet, "--out-key", self.key, *extra)

    def test_allocate_and_check(self):
        r = self.alloc()
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run("check", "--sheet", self.sheet, "--key", self.key)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ok: 18 units", r.stdout)

    def test_sheet_conceals_group_and_seed(self):
        self.alloc()
        text = open(self.sheet).read()
        self.assertNotIn("vehicle", text)
        self.assertNotIn("treated", text)
        self.assertNotIn("seed", text.lower())

    def test_balance_within_stratum(self):
        self.alloc()
        with open(self.sheet, newline="") as fh:
            rows = list(csv.DictReader(fh))
        for sex in "FM":
            codes = [r["code"] for r in rows if r["sex"] == sex]
            counts = [codes.count(c) for c in set(r["code"] for r in rows)]
            self.assertLessEqual(max(counts) - min(counts), 2)

    def test_same_seed_same_result_and_different_seed_differs(self):
        self.alloc("11")
        a = open(self.sheet).read() + open(self.key).read()
        self.alloc("11")
        self.assertEqual(a, open(self.sheet).read() + open(self.key).read())
        self.alloc("12")
        self.assertNotEqual(a, open(self.sheet).read() + open(self.key).read())

    def test_bad_block_size_refused(self):
        r = run("allocate", "--units", self.units, "--groups", "a,b,c", "--block-size", "4", "--seed", "1",
                "--out-sheet", self.sheet, "--out-key", self.key)
        self.assertEqual(r.returncode, 2)
        self.assertIn("multiple", r.stderr)

    def test_duplicate_unit_refused(self):
        with open(self.units, "a") as fh:
            fh.write("cage01,F\n")
        r = self.alloc()
        self.assertEqual(r.returncode, 2)
        self.assertIn("not unique", r.stderr)

    def test_check_catches_tampered_sheet(self):
        self.alloc()
        with open(self.sheet) as fh:
            lines = fh.read().splitlines()
        parts = lines[1].split(",")
        parts[-1] = "A" if parts[-1] == "B" else "B"
        lines[1] = ",".join(parts)
        with open(self.sheet, "w") as fh:
            fh.write("\n".join(lines) + "\n")
        r = run("check", "--sheet", self.sheet, "--key", self.key)
        self.assertEqual(r.returncode, 1)
        self.assertIn("problem", r.stderr)

    def test_same_file_for_sheet_and_key_refused(self):
        r = run("allocate", "--units", self.units, "--groups", "a,b", "--block-size", "2", "--seed", "1",
                "--out-sheet", self.sheet, "--out-key", self.sheet)
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()

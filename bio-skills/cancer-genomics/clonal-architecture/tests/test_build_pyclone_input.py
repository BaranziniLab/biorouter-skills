"""Tests for build_pyclone_input.py on invented tables. Run: python3 -I tests/test_build_pyclone_input.py"""
import csv
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples"))
import build_pyclone_input as b  # noqa: E402

MUTS = (
    "sample_id\tmutation_id\tchrom\tpos\tref_counts\talt_counts\n"
    "T1\tm1\tchr1\t150\t50\t50\n"      # diploid, purity 1.0 -> VAF 0.5 -> CCF 1
    "T1\tm2\tchr1\t250\t80\t20\n"      # gained segment (major 2, minor 1)
    "T1\tm3\tchr1\t9000\t10\t10\n"     # no segment
    "T1\tm4\tchrX\t150\t10\t10\n"      # skipped chromosome
    "T2\tm1\tchr1\t150\t90\t10\n"      # second sample, purity 0.4
    "T3\tm1\tchr1\t150\t1\t1\n"        # no purity listed
)
SEGS = (
    "sample_id\tchrom\tstart\tend\tmajor_cn\tminor_cn\n"
    "T1\t1\t100\t200\t1\t1\n"
    "T1\t1\t201\t300\t2\t1\n"
    "T2\t1\t100\t300\t1\t1\n"
)
PUR = "sample_id\tpurity\nT1\t1.0\nT2\t0.4\n"


def write(path, text):
    with open(path, "w") as handle:
        handle.write(text)


def table(path):
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.paths = {n: os.path.join(self.d, n) for n in ("muts", "segs", "pur", "out", "ccf")}
        write(self.paths["muts"], MUTS)
        write(self.paths["segs"], SEGS)
        write(self.paths["pur"], PUR)

    def run_main(self):
        b.main(["--mutations", self.paths["muts"], "--segments", self.paths["segs"], "--purity", self.paths["pur"],
                "--out", self.paths["out"], "--ccf", self.paths["ccf"]])

    def test_rows_and_skips(self):
        self.run_main()
        rows = table(self.paths["out"])
        self.assertEqual([(r["mutation_id"], r["sample_id"]) for r in rows],
                         [("m1", "T1"), ("m2", "T1"), ("m1", "T2")])
        self.assertEqual(rows[1]["major_cn"], "2")
        self.assertEqual(rows[2]["tumour_content"], "0.4")
        self.assertTrue(all(r["normal_cn"] == "2" for r in rows))

    def test_first_pass_ccf(self):
        self.run_main()
        by = {(r["mutation_id"], r["sample_id"]): r for r in table(self.paths["ccf"])}
        self.assertAlmostEqual(float(by[("m1", "T1")]["ccf"]), 1.0, places=2)
        # T2: VAF 0.1 at purity 0.4 in a diploid segment gives implied multiplicity 1 and CCF 0.5
        self.assertEqual(by[("m1", "T2")]["multiplicity"], "1")
        self.assertAlmostEqual(float(by[("m1", "T2")]["ccf"]), 0.5, places=2)
        # gained segment, VAF 0.2, purity 1: scale 3, implied multiplicity round(0.6)=1 -> CCF 0.6
        self.assertAlmostEqual(float(by[("m2", "T1")]["ccf"]), 0.6, places=2)

    def test_multiplicity_capped_by_major_cn(self):
        vaf, mult, ccf = b.first_pass_ccf(alt=90, ref=10, major=1, minor=1, purity=1.0)
        self.assertEqual(mult, 1)
        self.assertGreater(ccf, 1.25)

    def test_refuses_overwrite_and_missing_columns(self):
        write(self.paths["out"], "x")
        with self.assertRaises(SystemExit):
            self.run_main()
        write(self.paths["pur"], "sample_id\nT1\n")
        os.remove(self.paths["out"])
        with self.assertRaises(SystemExit):
            self.run_main()


if __name__ == "__main__":
    unittest.main()

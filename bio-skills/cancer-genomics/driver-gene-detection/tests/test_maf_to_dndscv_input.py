"""Tests for maf_to_dndscv_input.py on an invented MAF. Run: python3 -I tests/test_maf_to_dndscv_input.py"""
import csv
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples"))
import maf_to_dndscv_input as m  # noqa: E402

HEADER = "Tumor_Sample_Barcode\tChromosome\tStart_Position\tReference_Allele\tTumor_Seq_Allele2\tVariant_Type\n"


def write(path, text):
    with open(path, "w") as handle:
        handle.write(text)


def table(path):
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


class ConvertTest(unittest.TestCase):
    def run_convert(self, body, cap=3000):
        d = tempfile.mkdtemp()
        maf, out, counts = (os.path.join(d, n) for n in ("m.tsv", "o.tsv", "c.tsv"))
        write(maf, "# invented\n" + HEADER + body)
        m.main(["--maf", maf, "--out", out, "--counts", counts, "--max-per-sample", str(cap)])
        return table(out), table(counts)

    def test_basic_conversion_strips_chr_and_dedups(self):
        out, counts = self.run_convert(
            "S1\tchr1\t100\tA\tT\tSNP\nS1\tchr1\t100\tA\tT\tSNP\nS1\t2\t5\tC\t-\tDEL\nS2\tX\t9\tG\tA\tSNP\n")
        self.assertEqual([(r["sampleID"], r["chr"], r["pos"]) for r in out],
                         [("S1", "1", "100"), ("S1", "2", "5"), ("S2", "X", "9")])
        self.assertEqual({r["sample"]: r["mutations"] for r in counts}, {"S1": "2", "S2": "1"})

    def test_hypermutated_sample_is_excluded_but_listed(self):
        body = "".join(f"HYPER\t1\t{i}\tA\tC\tSNP\n" for i in range(1, 6)) + "OK\t1\t1\tA\tC\tSNP\n"
        out, counts = self.run_convert(body, cap=3)
        self.assertEqual({r["sampleID"] for r in out}, {"OK"})
        flagged = {r["sample"]: r["excluded_as_hypermutated"] for r in counts}
        self.assertEqual(flagged, {"HYPER": "yes", "OK": "no"})

    def test_bad_alleles_dropped(self):
        out, _ = self.run_convert("S1\t1\t1\tA\tN\tSNP\nS1\t1\t2\tA\tA\tSNP\nS1\t1\t3\tA\tG\tSNP\n")
        self.assertEqual([r["pos"] for r in out], ["3"])

    def test_missing_column_and_overwrite_refused(self):
        d = tempfile.mkdtemp()
        maf = os.path.join(d, "m.tsv")
        write(maf, "Tumor_Sample_Barcode\tChromosome\nS1\t1\n")
        with self.assertRaises(SystemExit):
            m.main(["--maf", maf, "--out", os.path.join(d, "o"), "--counts", os.path.join(d, "c")])
        write(maf, HEADER + "S1\t1\t1\tA\tC\tSNP\n")
        out = os.path.join(d, "o.tsv")
        write(out, "x")
        with self.assertRaises(SystemExit):
            m.main(["--maf", maf, "--out", out, "--counts", os.path.join(d, "c2.tsv")])


if __name__ == "__main__":
    unittest.main()

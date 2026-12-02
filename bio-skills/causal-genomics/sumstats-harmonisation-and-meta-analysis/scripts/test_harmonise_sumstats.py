import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_support import load, Args

m = load("harmonise_sumstats.py", __file__)


class AlignTests(unittest.TestCase):
    def test_same_orientation_swap_and_strand_flip(self):
        entries = [("A", "G", 0.3)]
        self.assertEqual(m.align("G", "A", 0.2, 0.3, entries)[0], ("G", "A", 0.2, 0.3, "as_is"))
        r = m.align("A", "G", 0.2, 0.7, entries)[0]
        self.assertEqual((r[0], r[1], r[2], round(r[3], 3), r[4]), ("G", "A", -0.2, 0.3, "swapped"))
        self.assertEqual(m.align("C", "T", 0.2, 0.3, entries)[0][4], "strand_flipped")
        r = m.align("T", "C", 0.2, 0.7, entries)[0]
        self.assertEqual((r[2], r[4]), (-0.2, "swapped_strand_flipped"))
        self.assertEqual(m.align("A", "C", 0.2, 0.3, entries)[1], "alleles do not match the panel")

    def test_palindromic_variants_use_frequency_and_refuse_the_middle(self):
        entries = [("A", "T", 0.2)]
        # study EA T at 0.2 matches panel ALT T at 0.2: same strand, no flip of sign
        r, why = m.align("T", "A", 0.1, 0.2, entries)
        self.assertEqual((r[4], r[2]), ("as_is", 0.1))
        # study EA T at 0.8: its frequency is the panel's REF-side value on the other strand, so EA is really A: swap and flip the sign
        r, why = m.align("T", "A", 0.1, 0.8, entries)
        self.assertEqual(r[4], "swapped_strand_flipped")
        self.assertEqual(r[2], -0.1)
        self.assertIn("near 0.5", m.align("T", "A", 0.1, 0.5, entries)[1])
        self.assertIn("near 0.5", m.align("T", "A", 0.1, 0.2, [("A", "T", 0.47)])[1])
        self.assertIn("without both frequencies", m.align("T", "A", 0.1, None, entries)[1])


class RunTests(unittest.TestCase):
    def test_end_to_end_counts_every_drop_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            panel = os.path.join(d, "panel.tsv")
            stats = os.path.join(d, "stats.tsv")
            out = os.path.join(d, "out.tsv")
            with open(panel, "w") as h:
                h.write("CHR\tBP\tREF\tALT\tAF\n1\t100\tA\tG\t0.3\n1\t200\tC\tT\t0.1\n2\t300\tA\tT\t0.2\n")
            with open(stats, "w") as h:
                h.write("CHR\tBP\tEA\tNEA\tEAF\tBETA\tSE\tP\n"
                        "chr1\t100\tA\tG\t0.7\t0.5\t0.1\t1e-6\n"      # swapped
                        "1\t200\tA\tC\t0.1\t0.1\t0.1\t0.5\n"          # allele mismatch
                        "1\t999\tA\tG\t0.1\t0.1\t0.1\t0.5\n"          # not in panel
                        "2\t300\tT\tA\t0.2\t0.4\t0.1\t0.01\n"         # palindromic, as is
                        "2\t300\tT\tA\t0.2\t0.3\t0.1\t0.001\n"        # duplicate, smaller P wins
                        "1\t100\tA\tG\t0.7\tNA\t0.1\t0.5\n")          # unreadable
            args = Args(sumstats=stats, panel=panel, out=out, build="GRCh38", eaf="EAF", **{"chr": "CHR", "pos": "BP", "ea": "EA", "nea": "NEA", "beta": "BETA", "se": "SE", "p": "P"})
            report = m.run(args)
            self.assertEqual(report["counts"]["kept"], 2)
            self.assertEqual(report["counts"]["swapped"], 1)
            self.assertEqual(report["counts"]["as_is"], 1)
            self.assertEqual(sum(report["dropped_by_reason"].values()), 4)
            with open(out) as handle:
                rows = handle.read().splitlines()
            self.assertEqual(len(rows), 3)
            self.assertIn("-0.5", rows[1])
            with self.assertRaises(FileExistsError):
                m.run(args)

    def test_build_is_required(self):
        with self.assertRaises(m.Refused):
            m.run(Args(build=""))


if __name__ == "__main__":
    unittest.main()

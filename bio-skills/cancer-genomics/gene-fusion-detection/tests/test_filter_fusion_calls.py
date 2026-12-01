"""Tests for filter_fusion_calls.py on invented tables. Run: python3 -I tests/test_filter_fusion_calls.py"""
import csv
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples"))
import filter_fusion_calls as ff  # noqa: E402

ARRIBA = (
    "#gene1\tgene2\tstrand1(gene/fusion)\tstrand2(gene/fusion)\tbreakpoint1\tbreakpoint2\ttype\tsplit_reads1\t"
    "split_reads2\tdiscordant_mates\tconfidence\treading_frame\n"
    "GENEA\tGENEB\t+/+\t+/+\tchr1:1000000\tchr5:2000000\ttranslocation\t6\t4\t5\thigh\tin-frame\n"
    "GENEC\tGENED\t+/+\t+/+\tchr2:500000\tchr2:560000\tdeletion/read-through\t8\t8\t9\thigh\tin-frame\n"
    "GENEE\tGENEF\t-/-\t+/+\tchr3:100\tchr7:900\ttranslocation\t1\t0\t0\tlow\t.\n"
)
STAR = (
    "#FusionName\tJunctionReadCount\tSpanningFragCount\tLeftGene\tLeftBreakpoint\tRightGene\tRightBreakpoint\n"
    "GENEA--GENEB\t7\t3\tGENEA^ENSG1\tchr1:1000000:+\tGENEB^ENSG2\tchr5:2000000:+\n"
    "GENEG--GENEH\t2\t0\tGENEG^ENSG3\tchr9:10:+\tGENEH^ENSG4\tchr12:20:-\n"
    "GENEI--GENEJ\t5\t2\tGENEI^ENSG5\tchr4:300:+\tGENEJ^ENSG6\tchr6:400:+\n"
)


def write(path, text):
    with open(path, "w") as handle:
        handle.write(text)


class FilterTest(unittest.TestCase):
    def run_filter(self, blocklist=None):
        with tempfile.TemporaryDirectory() as d:
            a, s, out = (os.path.join(d, n) for n in ("a.tsv", "s.tsv", "out.tsv"))
            write(a, ARRIBA)
            write(s, STAR)
            argv = ["--sample", "S1", "--arriba", a, "--star-fusion", s, "--out", out]
            if blocklist:
                b = os.path.join(d, "b.txt")
                write(b, blocklist)
                argv += ["--blocklist", b]
            ff.main(argv)
            with open(out, newline="") as handle:
                return {f"{r['gene5']}--{r['gene3']}": r for r in csv.DictReader(handle, delimiter="\t")}

    def test_both_callers_kept(self):
        rows = self.run_filter()
        self.assertEqual(rows["GENEA--GENEB"]["keep"], "yes")
        self.assertEqual(rows["GENEA--GENEB"]["callers"], "arriba+star-fusion")
        self.assertEqual(rows["GENEA--GENEB"]["split_reads"], "10")

    def test_readthrough_dropped(self):
        rows = self.run_filter()
        self.assertEqual(rows["GENEC--GENED"]["keep"], "no")
        self.assertIn("read-through", rows["GENEC--GENED"]["reason"])

    def test_weak_single_caller_dropped(self):
        rows = self.run_filter()
        self.assertEqual(rows["GENEE--GENEF"]["keep"], "no")
        self.assertEqual(rows["GENEG--GENEH"]["keep"], "no")

    def test_single_caller_above_floor_kept(self):
        rows = self.run_filter()
        self.assertEqual(rows["GENEI--GENEJ"]["keep"], "yes")

    def test_blocklist_wins(self):
        rows = self.run_filter("GENEA--GENEB  # seen in normals\n")
        self.assertEqual(rows["GENEA--GENEB"]["keep"], "no")
        self.assertIn("blocklist", rows["GENEA--GENEB"]["reason"])

    def test_refuses_to_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            a, out = os.path.join(d, "a.tsv"), os.path.join(d, "out.tsv")
            write(a, ARRIBA)
            write(out, "x")
            with self.assertRaises(SystemExit):
                ff.main(["--sample", "S1", "--arriba", a, "--out", out])


if __name__ == "__main__":
    unittest.main()

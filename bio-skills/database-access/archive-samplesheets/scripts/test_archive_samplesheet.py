import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_support import load, Args, never_open

m = load("archive_samplesheet.py", __file__)

PAIRED = {"run_accession": "ERR000001", "sample_alias": "donor 1", "sample_accession": "SAMEA1", "library_layout": "PAIRED",
          "fastq_ftp": "ftp.sra.ebi.ac.uk/vol1/fastq/ERR000/ERR000001/ERR000001_1.fastq.gz;ftp.sra.ebi.ac.uk/vol1/fastq/ERR000/ERR000001/ERR000001_2.fastq.gz",
          "fastq_md5": "a" * 32 + ";" + "b" * 32, "fastq_bytes": "100;200"}


class ArchiveTests(unittest.TestCase):
    def test_accession_check_and_dry_run(self):
        m._OPEN = never_open
        try:
            for bad in ("PRJEB1787; rm", "../x", "GSE12345", ""):
                with self.assertRaises(m.Refused):
                    m.plan(Args(accession=bad, limit=10))
            report = m.run_plan(m.plan(Args(accession="PRJEB1787", limit=10)), Args(), m.HOSTS)
            self.assertFalse(report["sent"])
        finally:
            m._OPEN = None

    def test_paired_run_becomes_one_row_with_https_urls_and_clean_name(self):
        sheet, problems = m.build_samplesheet([PAIRED])
        self.assertEqual(problems, [])
        self.assertEqual(sheet[0]["sample"], "donor_1")
        self.assertTrue(sheet[0]["fastq_1"].startswith("https://ftp.sra.ebi.ac.uk/"))
        self.assertTrue(sheet[0]["fastq_2"].endswith("_2.fastq.gz"))

    def test_md5s_follow_their_files_when_an_unpaired_file_is_listed_first(self):
        base = "ftp.sra.ebi.ac.uk/vol1/fastq/ERR000/ERR000009/ERR000009"
        row = dict(PAIRED, run_accession="ERR000009", fastq_ftp=";".join([base + ".fastq.gz", base + "_1.fastq.gz", base + "_2.fastq.gz"]),
                   fastq_md5=";".join(["a" * 32, "b" * 32, "c" * 32]))
        sheet, problems = m.build_samplesheet([row])
        self.assertEqual(problems, [])
        self.assertTrue(sheet[0]["fastq_1"].endswith("_1.fastq.gz"))
        self.assertEqual((sheet[0]["md5_1"], sheet[0]["md5_2"]), ("b" * 32, "c" * 32))
        reordered = dict(row, fastq_ftp=";".join([base + "_2.fastq.gz", base + ".fastq.gz", base + "_1.fastq.gz"]))
        sheet, _ = m.build_samplesheet([reordered])
        self.assertEqual((sheet[0]["md5_1"], sheet[0]["md5_2"]), ("c" * 32, "a" * 32))

    def test_bad_runs_are_reported_not_guessed(self):
        no_files = dict(PAIRED, run_accession="ERR000002", fastq_ftp="", fastq_md5="")
        bad_md5 = dict(PAIRED, run_accession="ERR000003", fastq_md5="zz;yy")
        one_file = dict(PAIRED, run_accession="ERR000004", fastq_ftp=PAIRED["fastq_ftp"].split(";")[0], fastq_md5="a" * 32)
        evil_host = dict(PAIRED, run_accession="ERR000005", fastq_ftp="evil.example.org/x_1.fastq.gz;evil.example.org/x_2.fastq.gz")
        odd_layout = dict(PAIRED, run_accession="ERR000006", library_layout="")
        sheet, problems = m.build_samplesheet([PAIRED, no_files, bad_md5, one_file, evil_host, odd_layout, dict(PAIRED)])
        self.assertEqual(len(sheet), 1)
        self.assertEqual(len(problems), 6)
        self.assertTrue(any("listed twice" in p for p in problems))

    def test_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "s.csv")
            m.write_csv(path, [{"a": 1}], ["a"])
            with self.assertRaises(FileExistsError):
                m.write_csv(path, [{"a": 1}], ["a"])

    def test_ledger_flags_small_groups_missing_labels_and_confounded_batches(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "s.csv")
            with open(path, "w") as h:
                h.write("sample,group,batch\ns1,case,b1\ns2,case,b1\ns3,case,b1\ns4,ctrl,b2\ns5,ctrl,b2\ns6,,b2\n")
            report = m.ledger(path)
            self.assertFalse(report["usable"])
            text = " ".join(report["problems"])
            self.assertIn("no group label", text)
            self.assertIn("ctrl has 2", text)
            self.assertIn("batch and group cannot be separated", text)
            with open(path, "w") as h:
                h.write("sample,group,batch\n" + "".join("s%d,%s,b%d\n" % (i, "case" if i % 2 else "ctrl", i % 3) for i in range(12)))
            self.assertTrue(m.ledger(path)["usable"])


if __name__ == "__main__":
    unittest.main()

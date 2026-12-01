"""Run with: python3 -I -m unittest discover research-code-hardening/tests"""
import csv, io, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import contract_check as cc  # noqa: E402

CONTRACT = {"columns": {"sample_id": {"type": "string"}, "count": {"type": "int"}}}


def run(text):
    r = csv.DictReader(io.StringIO(text))
    header = list(r.fieldnames or [])
    return cc.check(list(r), header, CONTRACT)


class ContractCheck(unittest.TestCase):
    def test_clean_table_passes(self):
        self.assertEqual(run("sample_id,count\na,1\nb,2\n"), [])

    def test_extra_cells_are_reported_with_line(self):
        out = run("sample_id,count\na,1,99,7\nb,2\n")
        self.assertEqual(len(out), 1)
        self.assertIn("more cells than the header (line 2)", out[0])

    def test_extra_cells_and_short_row_both_reported(self):
        out = run("sample_id,count\na,1,99,7\nb\n")
        self.assertEqual(len(out), 2)


if __name__ == "__main__":
    unittest.main()

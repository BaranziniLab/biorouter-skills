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


def check(text, columns, **extra):
    r = csv.DictReader(io.StringIO(text))
    header = list(r.fieldnames or [])
    return cc.check(list(r), header, {"columns": columns, **extra})


class Rules(unittest.TestCase):
    def test_types(self):
        out = check("x\n1.5\n", {"x": {"type": "int"}})
        self.assertIn("is not int", out[0])
        self.assertEqual(check("x\n12.0\n", {"x": {"type": "int"}}), [])
        self.assertIn("is not float", check("x\ninf\n", {"x": {"type": "float"}})[0])
        self.assertIn("is not bool", check("x\nyes\n", {"x": {"type": "bool"}})[0])

    def test_range(self):
        out = check("x\n-1\n2\n", {"x": {"type": "float", "min": 0, "max": 1}})
        self.assertEqual(len(out), 2)

    def test_unique(self):
        out = check("x\na\na\n", {"x": {"unique": True}})
        self.assertIn("repeats the value on line 2", out[0])

    def test_allowed(self):
        self.assertIn("is not one of", check("x\nz\n", {"x": {"allowed": ["a", "b"]}})[0])

    def test_missing_value_and_allow_missing(self):
        self.assertIn("is missing", check("x,y\n,1\n", {"x": {}, "y": {}})[0])
        self.assertEqual(check("x,y\n,1\n", {"x": {"allow_missing": True}, "y": {}}), [])

    def test_missing_and_unexpected_column(self):
        out = check("y\n1\n", {"x": {}})
        self.assertTrue(any("'x' is missing" in p for p in out))
        self.assertTrue(any("unexpected column" in p for p in out))

    def test_min_rows(self):
        self.assertIn("at least 1", check("x\n", {"x": {}})[0])


class Cli(unittest.TestCase):
    def run_cli(self, table_bytes, contract):
        import json, tempfile, contextlib
        with tempfile.TemporaryDirectory() as d:
            t, c = Path(d, "t.csv"), Path(d, "c.json")
            t.write_bytes(table_bytes)
            c.write_text(json.dumps(contract))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return cc.main([str(t), str(c)])

    def test_bom_is_ignored(self):
        self.assertEqual(self.run_cli(b"\xef\xbb\xbfid\n1\n", {"columns": {"id": {"type": "int"}}}), 0)

    def test_malformed_rule_exits_2(self):
        self.assertEqual(self.run_cli(b"id\n1\n", {"columns": {"id": "int"}}), 2)


if __name__ == "__main__":
    unittest.main()

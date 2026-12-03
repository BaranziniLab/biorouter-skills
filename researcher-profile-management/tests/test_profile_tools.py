import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import profile_tools as pt  # noqa: E402


def rec(source, title, authors, doi=None, **kw):
    r = {"source": source, "title": title, "authors": authors}
    if doi:
        r["doi"] = doi
    r.update(kw)
    return r


class OrcidCheck(unittest.TestCase):
    def test_documented_example_ids_pass(self):
        self.assertTrue(pt.orcid_check("0000-0002-1825-0097")[0])
        self.assertTrue(pt.orcid_check("0000-0002-1694-233X")[0])

    def test_url_form_is_normalised(self):
        ok, norm, _ = pt.orcid_check("https://orcid.org/0000-0002-1825-0097")
        self.assertTrue(ok)
        self.assertEqual(norm, "0000-0002-1825-0097")

    def test_wrong_check_digit_fails(self):
        self.assertFalse(pt.orcid_check("0000-0002-1825-0098")[0])

    def test_lowercase_x_and_bad_shapes_fail(self):
        for bad in ("0000-0002-1694-233x", "0000-0002-1825-009", "00000002-1825-0097", "../../0000-0002-1825-0097", "0000-0002-1825-0097/person", ""):
            self.assertFalse(pt.orcid_check(bad)[0], bad)


class Dedup(unittest.TestCase):
    def groups(self, records):
        return pt.group_records(records)

    def test_same_doi_in_any_form_merges(self):
        g = self.groups([
            rec("orcid", "Alpha beta", ["Doe, A"], "https://doi.org/10.1234/ABC.1"),
            rec("openalex", "Alpha beta", ["Doe, A"], "10.1234/abc.1"),
        ])
        self.assertEqual(len(g), 1)
        self.assertIn("same DOI", g[0]["reasons"])

    def test_missing_doi_merges_on_surname_and_title(self):
        g = self.groups([
            rec("orcid", "Gene expression in invented cells of the liver", ["Roe, B"]),
            rec("s2", "Gene expression in invented cells of liver", ["Roe, B", "Poe, C"], "10.1234/x"),
        ])
        self.assertEqual(len(g), 1)

    def test_different_dois_are_never_merged_by_title(self):
        g = self.groups([
            rec("a", "Gene expression in invented cells", ["Roe, B"], "10.1234/preprint", type="preprint"),
            rec("b", "Gene expression in invented cells", ["Roe, B"], "10.1234/article"),
        ])
        self.assertEqual(len(g), 2)

    def test_doi_less_record_does_not_bridge_two_dois(self):
        import itertools
        base = [
            rec("orcid", "Gene expression in invented cells", ["Roe, B"]),
            rec("a", "Gene expression in invented cells", ["Roe, B"], "10.1101/preprint", type="preprint"),
            rec("b", "Gene expression in invented cells", ["Roe, B"], "10.1234/article"),
        ]
        for order in itertools.permutations(base):
            g = self.groups(list(order))
            for grp in g:
                found = {pt.normalise_doi(order[k].get("doi")) for k in grp["members"]} - {None}
                self.assertLessEqual(len(found), 1)
            self.assertEqual(len(g), 2)

    def test_different_surname_blocks_the_title_rule(self):
        g = self.groups([
            rec("a", "Gene expression in invented cells", ["Roe, B"]),
            rec("b", "Gene expression in invented cells", ["Poe, C"]),
        ])
        self.assertEqual(len(g), 2)

    def test_low_overlap_blocks_the_title_rule(self):
        g = self.groups([
            rec("a", "Gene expression in invented cells of the liver and kidney", ["Roe, B"]),
            rec("b", "Gene expression in liver", ["Roe, B"]),
        ])
        self.assertEqual(len(g), 2)

    def test_surname_from_plain_name_order(self):
        self.assertEqual(pt.surname({"authors": ["Ada Lovelace"]}), "lovelace")
        self.assertEqual(pt.surname({"authors": ["Lovelace, Ada"]}), "lovelace")
        self.assertEqual(pt.surname({"authors": []}), "")

    def test_no_surname_never_merges_on_title(self):
        g = self.groups([rec("a", "Same title here", []), rec("b", "Same title here", [])])
        self.assertEqual(len(g), 2)

    def test_keep_prefers_complete_then_publisher_then_citations(self):
        records = [
            rec("a", "T one", ["Roe, B"], "10.1/x", type="preprint", citation_count=50),
            rec("b", "T one", ["Roe, B"], "10.1/x", volume="3", pages="1-9", citation_count=2),
            rec("c", "T one", ["Roe, B"], "10.1/x", volume="3", pages="1-9", citation_count=9),
        ]
        g = self.groups(records)
        self.assertEqual(g[0]["keep"], 2)

    def test_garbage_doi_text_is_not_a_doi(self):
        self.assertIsNone(pt.normalise_doi("not a doi"))
        self.assertIsNone(pt.normalise_doi(None))
        self.assertEqual(pt.normalise_doi("doi:10.1234/Ab.c)"), "10.1234/ab.c")


class Cli(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = pt.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_dedup_file_report(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "w.json")
            with open(p, "w") as fh:
                json.dump([rec("a", "T", ["Roe, B"], "10.1/x"), rec("b", "T", ["Roe, B"], "10.1/X")], fh)
            code, out, _ = self.run_cli(["dedup", p])
        self.assertEqual(code, 0)
        self.assertIn("1 distinct works", out)

    def test_bad_file_is_not_read(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "w.json")
            with open(p, "w") as fh:
                fh.write("{not json")
            code, _, err = self.run_cli(["dedup", p])
            self.assertEqual(code, 2)
            self.assertIn("not read", err)
            with open(p, "w") as fh:
                fh.write('"a string"')
            self.assertEqual(self.run_cli(["dedup", p])[0], 2)
            self.assertEqual(self.run_cli(["dedup", os.path.join(d, "missing.json")])[0], 2)

    def test_orcid_check_exit_codes(self):
        self.assertEqual(self.run_cli(["orcid-check", "0000-0002-1825-0097"])[0], 0)
        self.assertEqual(self.run_cli(["orcid-check", "0000-0002-1825-0098"])[0], 1)

    def test_script_makes_no_network_calls(self):
        with open(os.path.join(HERE, "..", "scripts", "profile_tools.py")) as fh:
            src = fh.read()
        for word in ("socket", "urllib", "http.client", "requests", "subprocess"):
            self.assertNotIn("import " + word, src)


if __name__ == "__main__":
    unittest.main()

import unittest
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_support import load, FakeResponse, Args, never_open

m = load("quickgo_query.py", __file__)


class QuickGoTests(unittest.TestCase):
    def tearDown(self):
        m._OPEN = None

    def test_unbounded_search_is_refused_and_ids_are_checked(self):
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="annotations", gene_product=None, go_id=None, aspect=None, taxon_id=None, limit=10, pages=1))
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="terms", ids="GO:0006915,GO:12"))
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="annotations", gene_product="P04637", go_id=None, aspect=None, taxon_id=None, limit=1000, pages=1))
        urls = m.plan(Args(cmd="annotations", gene_product="P04637", go_id="GO:0006915", aspect="biological_process", taxon_id=9606, limit=50, pages=2))
        self.assertEqual(len(urls), 2)
        self.assertIn("goUsage=descendants", urls[0])

    def test_negated_rows_are_marked_and_iea_drops_are_counted(self):
        rows = {"numberOfHits": 3, "results": [{"goId": "GO:1", "goEvidence": "IEA", "qualifier": "enables"}, {"goId": "GO:2", "goEvidence": "IDA", "qualifier": "NOT|enables"}, {"goId": "GO:3", "goEvidence": "IDA", "qualifier": "involved_in"}]}
        m._OPEN = lambda r, t: FakeResponse(rows)
        old = m.time.sleep
        m.time.sleep = lambda s: None
        try:
            args = Args(cmd="annotations", gene_product="P04637", go_id=None, aspect=None, taxon_id=None, limit=10, pages=1, exclude_iea=True, send=True, confirm_public_query=True)
            report = m.tidy(args, m.run_plan(m.plan(args), args, m.HOSTS))
        finally:
            m.time.sleep = old
        data = report["results"][0]["data"]
        self.assertEqual(data["iea_dropped"], 1)
        self.assertEqual([r["negated"] for r in data["results"]], [True, False])

    def test_dry_run_sends_nothing(self):
        m._OPEN = never_open
        self.assertFalse(m.run_plan(m.plan(Args(cmd="terms", ids="GO:0006915")), Args(), m.HOSTS)["sent"])


if __name__ == "__main__":
    unittest.main()

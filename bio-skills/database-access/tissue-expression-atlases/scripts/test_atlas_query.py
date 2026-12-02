import unittest
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_support import load, FakeResponse, Args, never_open

m = load("atlas_query.py", __file__)


class AtlasTests(unittest.TestCase):
    def setUp(self):
        m._OPEN = never_open

    def tearDown(self):
        m._OPEN = None

    def test_urls_and_validation(self):
        urls = m.plan(Args(cmd="gtex-eqtl", gencode_id="ENSG00000141510.16", tissue="Liver", dataset="gtex_v8", items=50, pages=2))
        self.assertEqual(len(urls), 2)
        self.assertIn("page=1", urls[1])
        for bad in ("ENSG00000141510", "ENSG1.1", "x; y"):
            with self.assertRaises(m.Refused):
                m.plan(Args(cmd="gtex-median", gencode_id=bad, dataset="gtex_v8", items=10))
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="hpa-gene", ensembl_id="ENSG00000141510.16", dataset="gtex_v8", items=10))
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="gtex-median", gencode_id="ENSG00000141510.16", dataset="other", items=10))
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="gtex-median", gencode_id="ENSG00000141510.16", dataset="gtex_v8", items=999))

    def test_gene_search_keeps_only_the_exact_symbol(self):
        hits = {"data": [{"geneSymbolUpper": "TP53BP2", "gencodeId": "ENSG00000143514.16"}, {"geneSymbolUpper": "TP53", "gencodeId": "ENSG00000141510.16"}]}
        m._OPEN = lambda r, t: FakeResponse(hits)
        old = m.time.sleep
        m.time.sleep = lambda s: None
        try:
            args = Args(cmd="gtex-gene", symbol="TP53", dataset="gtex_v8", items=10, send=True, confirm_public_query=True)
            report = m.trim(args, m.run_plan(m.plan(args), args, m.HOSTS))
        finally:
            m.time.sleep = old
        data = report["results"][0]["data"]
        self.assertEqual([h["gencodeId"] for h in data["exact_symbol_matches"]], ["ENSG00000141510.16"])
        self.assertEqual(data["other_hits_ignored"], 1)

    def test_hpa_fields_are_trimmed(self):
        m._OPEN = lambda r, t: FakeResponse({"Gene": "TP53", "Secret": "x", "RNA tissue specificity": "Low"})
        old = m.time.sleep
        m.time.sleep = lambda s: None
        try:
            args = Args(cmd="hpa-gene", ensembl_id="ENSG00000141510", fields="Gene|RNA tissue specificity", dataset="gtex_v8", items=10, send=True, confirm_public_query=True)
            report = m.trim(args, m.run_plan(m.plan(args), args, m.HOSTS))
        finally:
            m.time.sleep = old
        self.assertEqual(sorted(report["results"][0]["data"]), ["Gene", "RNA tissue specificity"])

    def test_request_cap(self):
        args = Args(cmd="gtex-eqtl", gencode_id="ENSG00000141510.16", tissue="Liver", dataset="gtex_v8", items=50, pages=10, max_requests=3)
        with self.assertRaises(m.Refused):
            m.run_plan(m.plan(args), args, m.HOSTS)


if __name__ == "__main__":
    unittest.main()

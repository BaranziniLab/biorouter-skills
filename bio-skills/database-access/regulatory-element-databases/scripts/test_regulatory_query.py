import unittest
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_support import load, Args, never_open

m = load("regulatory_query.py", __file__)


class RegulatoryTests(unittest.TestCase):
    def tearDown(self):
        m._OPEN = None

    def test_jaspar_unibind_and_encode_urls(self):
        u = m.plan(Args(cmd="jaspar-search", name="TP53", collection="CORE", latest=True, limit=5))[0]
        self.assertIn("jaspar.elixir.no/api/v1/matrix/", u)
        self.assertIn("version=latest", u)
        self.assertIn("unibind.uio.no", m.plan(Args(cmd="unibind-datasets", tf_name="CTCF", limit=5))[0])
        e = m.plan(Args(cmd="encode-search", type="Experiment", param=["assay_title=TF ChIP-seq", "target.label=CTCF"], limit=5))[0]
        self.assertIn("status=released", e)
        self.assertEqual(e.count("field="), 8)

    def test_unknown_keys_values_and_hosts_are_refused(self):
        for bad in (["status=archived"], ["target.label=CTCF&type=File"], ["target.label=x;y"], ["nokey"]):
            with self.assertRaises(m.Refused):
                m.plan(Args(cmd="encode-search", type="Experiment", param=bad, limit=5))
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="jaspar-matrix", matrix_id="MA0106"))
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="jaspar-search", name="TP53; ls", collection="CORE", latest=False, limit=5))
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="jaspar-search", name="TP53", collection="ALL", latest=False, limit=5))
        with self.assertRaises(m.Refused):
            m.check_url("https://screen.api.example.org/graphql", m.HOSTS)

    def test_dry_run_sends_nothing(self):
        m._OPEN = never_open
        urls = m.plan(Args(cmd="jaspar-matrix", matrix_id="MA0106.2"))
        self.assertFalse(m.run_plan(urls, Args(), m.HOSTS)["sent"])


if __name__ == "__main__":
    unittest.main()

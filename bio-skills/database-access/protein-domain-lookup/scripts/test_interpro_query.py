import unittest
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_support import load, FakeResponse, Args, never_open

m = load("interpro_query.py", __file__)


class InterproTests(unittest.TestCase):
    def setUp(self):
        m._OPEN = never_open

    def tearDown(self):
        m._OPEN = None

    def test_dry_run_sends_nothing_and_names_the_url(self):
        url = m.plan(Args(cmd="protein-entries", accession="P04637", entry_db="interpro", page_size=5))
        self.assertTrue(url.startswith("https://www.ebi.ac.uk/interpro/api/entry/interpro/protein/uniprot/P04637"))
        report = m.run_plan([url], Args(), m.HOSTS)
        self.assertFalse(report["sent"])

    def test_send_needs_the_public_query_confirmation(self):
        with self.assertRaises(m.Refused):
            m.run_plan(["https://www.ebi.ac.uk/interpro/api/entry"], Args(send=True), m.HOSTS)

    def test_bad_accessions_and_hosts_are_refused(self):
        for acc in ("P04637; rm -rf", "../etc/passwd", "p04637x", ""):
            with self.assertRaises(m.Refused):
                m.plan(Args(cmd="protein-entries", accession=acc, entry_db="interpro", page_size=5))
        with self.assertRaises(m.Refused):
            m.check_url("https://evil.example.org/interpro", m.HOSTS)
        with self.assertRaises(m.Refused):
            m.check_url("http://www.ebi.ac.uk/interpro", m.HOSTS)
        with self.assertRaises(m.Refused):
            m.check_url("https://user:pw@www.ebi.ac.uk/", m.HOSTS)

    def test_page_size_is_capped(self):
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="protein-entries", accession="P04637", entry_db="interpro", page_size=5000))

    def test_follow_stops_at_the_request_cap_and_says_truncated(self):
        pages = [{"next": "https://www.ebi.ac.uk/interpro/api/p2", "results": [{"metadata": {"accession": "IPR000001", "name": "a", "source_database": "interpro", "type": "domain"}}]},
                 {"next": "https://www.ebi.ac.uk/interpro/api/p3", "results": []}, {"next": None, "results": []}]
        calls = []

        def fake(request, timeout):
            calls.append(request.full_url)
            return FakeResponse(pages[len(calls) - 1])

        m._OPEN = fake
        old = m.time.sleep
        m.time.sleep = lambda s: None
        try:
            report = m.follow("https://www.ebi.ac.uk/interpro/api/p1", Args(max_requests=2))
        finally:
            m.time.sleep = old
        self.assertEqual(len(calls), 2)
        self.assertTrue(report["truncated"])
        self.assertEqual(m.summarise(report)[0]["accession"], "IPR000001")

    def test_a_next_link_to_another_host_is_refused(self):
        m._OPEN = lambda r, t: FakeResponse({"next": "https://evil.example.org/x", "results": []})
        old = m.time.sleep
        m.time.sleep = lambda s: None
        try:
            with self.assertRaises(m.Refused):
                m.follow("https://www.ebi.ac.uk/interpro/api/p1", Args(max_requests=5))
        finally:
            m.time.sleep = old


if __name__ == "__main__":
    unittest.main()

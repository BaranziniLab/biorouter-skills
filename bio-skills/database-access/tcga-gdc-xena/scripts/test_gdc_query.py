import json
import unittest
import urllib.parse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_support import load, FakeResponse, Args, never_open

m = load("gdc_query.py", __file__)


def args(**kw):
    base = dict(cmd="files", project="TCGA-LUAD", data_category="Transcriptome Profiling", data_type=None, workflow=None, strategy=None, offset=0, size=10)
    base.update(kw)
    return Args(**base)


class GdcTests(unittest.TestCase):
    def tearDown(self):
        m._OPEN = None

    def test_files_are_always_open_access(self):
        url = m.plan(args())[0]
        filters = json.loads(urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["filters"][0])
        fields = {c["content"]["field"]: c["content"]["value"] for c in filters["content"]}
        self.assertEqual(fields["access"], "open")
        self.assertEqual(fields["cases.project.project_id"], "TCGA-LUAD")

    def test_bad_inputs_are_refused(self):
        for kw in ({"project": "tcga luad"}, {"data_category": "Anything"}, {"data_type": "x\"}]"}, {"size": 1000}, {"offset": -1}):
            with self.assertRaises(m.Refused):
                m.plan(args(**kw))

    def test_paging_note_says_a_partial_page_is_a_lower_bound(self):
        m._OPEN = lambda r, t: FakeResponse({"data": {"hits": [], "pagination": {"count": 10, "total": 601}}})
        old = m.time.sleep
        m.time.sleep = lambda s: None
        try:
            a = args(send=True, confirm_public_query=True)
            report = m.total_note(m.run_plan(m.plan(a), a, m.HOSTS))
        finally:
            m.time.sleep = old
        self.assertEqual(report["results"][0]["paging"], {"returned": 10, "total": 601, "complete": False})

    def test_dry_run_sends_nothing(self):
        m._OPEN = never_open
        self.assertFalse(m.run_plan(m.plan(args()), Args(), m.HOSTS)["sent"])


if __name__ == "__main__":
    unittest.main()

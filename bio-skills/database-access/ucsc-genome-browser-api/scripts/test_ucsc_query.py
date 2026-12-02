import unittest
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_support import load, Args, never_open

m = load("ucsc_query.py", __file__)


class UcscTests(unittest.TestCase):
    def tearDown(self):
        m._OPEN = None

    def test_region_is_converted_to_zero_based_half_open(self):
        url = m.plan(Args(cmd="track", genome="hg38", track="phyloP100way", region="chr17:7,676,001-7,676,005", max_items=100))[0]
        self.assertIn("start=7676000", url)
        self.assertIn("end=7676005", url)

    def test_large_regions_odd_tracks_and_genomes_are_refused(self):
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="track", genome="hg38", track="phyloP100way", region="chr1:1-1000000", max_items=100))
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="track", genome="hg38", track="a/b", region="chr1:1-10", max_items=100))
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="track", genome="notagenome", track="phyloP100way", region="chr1:1-10", max_items=100))
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="track", genome="hg38", track="phyloP100way", region="chr1:10-1", max_items=100))
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="track", genome="hg38", track="phyloP100way", region="1:1-10", max_items=100))

    def test_dry_run_sends_nothing(self):
        m._OPEN = never_open
        self.assertFalse(m.run_plan(m.plan(Args(cmd="list-tracks", genome="hg38", search="jaspar")), Args(), m.HOSTS, pause=1.0)["sent"])


if __name__ == "__main__":
    unittest.main()

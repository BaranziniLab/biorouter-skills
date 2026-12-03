import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_support import load, Args

m = load("variant_gate.py", __file__)


class GateTests(unittest.TestCase):
    def setUp(self):
        self.saved = os.environ.get("ALPHAGENOME_API_KEY")
        os.environ["ALPHAGENOME_API_KEY"] = "invented-key-value"

    def tearDown(self):
        if self.saved is None:
            os.environ.pop("ALPHAGENOME_API_KEY", None)
        else:
            os.environ["ALPHAGENOME_API_KEY"] = self.saved

    def args(self, **kw):
        base = dict(variant=["chr22:36201698:A>C"], length="1MB", public_variants=True, public_tier_chat=True)
        base.update(kw)
        return Args(**base)

    def test_a_clean_public_plan_passes_and_does_not_echo_the_key(self):
        plan = m.plan(self.args())
        self.assertEqual(plan["assembly"], "hg38")
        self.assertNotIn("invented-key-value", str(plan))

    def test_both_confirmations_are_required(self):
        for kw in ({"public_variants": False}, {"public_tier_chat": False}):
            with self.assertRaises(m.Refused):
                m.plan(self.args(**kw))

    def test_missing_key_and_bad_variants_are_refused(self):
        os.environ.pop("ALPHAGENOME_API_KEY")
        with self.assertRaises(m.Refused):
            m.plan(self.args())
        os.environ["ALPHAGENOME_API_KEY"] = "x"
        for bad in ("chr22:0:A>C", "22:100:A>C", "chr22:100:A>A", "chr22:100:A>C;x", "chrZ:100:A>C", "chr22:100:" + "A" * 60 + ">C"):
            with self.assertRaises(m.Refused):
                m.plan(self.args(variant=[bad]))
        with self.assertRaises(m.Refused):
            m.plan(self.args(variant=["chr1:%d:A>C" % i for i in range(1, 40)]))
        with self.assertRaises(m.Refused):
            m.plan(self.args(variant=["chr1:5:A>C", "chr1:5:A>C"]))
        with self.assertRaises(m.Refused):
            m.plan(self.args(length="3MB"))


if __name__ == "__main__":
    unittest.main()

"""Tests for spec_contract.py, including a full run of the invented-data example."""
import copy
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import spec_contract as sc  # noqa: E402

EXAMPLE = os.path.join(HERE, "..", "examples", "specs-example.json")


def example():
    with open(EXAMPLE) as fh:
        return json.load(fh)


class ValidateTests(unittest.TestCase):
    def test_example_is_valid(self):
        self.assertEqual(sc.validate_specs(example()), [])

    def test_count_bounds(self):
        d = example()
        d["specifications"] = d["specifications"][:1]
        self.assertTrue(any("2 to 16" in p for p in sc.validate_specs(d)))
        d = example()
        base = d["specifications"][1]
        d["specifications"] = [d["specifications"][0]] + [dict(base, key="s%d" % i) for i in range(16)]
        self.assertTrue(any("2 to 16" in p for p in sc.validate_specs(d)))
        d["specifications"] = d["specifications"][:16]
        self.assertEqual(sc.validate_specs(d), [])

    def test_primary_must_be_exactly_one(self):
        d = example()
        d["specifications"][0]["primary"] = False
        self.assertTrue(any("primary" in p for p in sc.validate_specs(d)))
        d = example()
        d["specifications"][1]["primary"] = True
        self.assertTrue(any("primary" in p for p in sc.validate_specs(d)))

    def test_every_spec_needs_a_risk_and_rationale(self):
        d = example()
        del d["specifications"][1]["risk"]
        d["specifications"][2]["rationale"] = " "
        probs = sc.validate_specs(d)
        self.assertTrue(any("risk" in p for p in probs) and any("rationale" in p for p in probs))

    def test_keys_seeds_params(self):
        d = example()
        d["specifications"][1]["key"] = "Bad Key"
        d["specifications"][2]["key"] = "primary"
        d["specifications"][3]["seed"] = -1
        d["specifications"][3]["parameters"] = "not an object"
        self.assertGreaterEqual(len(sc.validate_specs(d)), 4)


class ResultTests(unittest.TestCase):
    def setUp(self):
        self.doc = example()
        self.spec = self.doc["specifications"][0]

    def ok(self, **kw):
        r = {"schemaVersion": 1, "metric": self.doc["metric"], "unit": self.doc["unit"], "qc": "pass", "estimate": 0.2}
        r.update(kw)
        return r

    def test_good_result(self):
        self.assertEqual(sc.check_result(self.doc, self.spec, self.ok())[0], "pass")

    def test_bad_results(self):
        self.assertEqual(sc.check_result(self.doc, self.spec, self.ok(unit="other"))[0], "mismatch")
        self.assertEqual(sc.check_result(self.doc, self.spec, self.ok(estimate=float("nan")))[0], "malformed")
        self.assertEqual(sc.check_result(self.doc, self.spec, self.ok(qc="great"))[0], "malformed")
        self.assertEqual(sc.check_result(self.doc, self.spec,
                                         self.ok(interval={"low": 2, "high": 1}))[0], "malformed")
        self.assertEqual(sc.check_result(self.doc, self.spec, self.ok(estimate=True))[0], "malformed")

    def test_fail_may_omit_estimate(self):
        r = self.ok(qc="fail")
        del r["estimate"]
        self.assertEqual(sc.check_result(self.doc, self.spec, r)[0], "fail")


class EndToEndTests(unittest.TestCase):
    def test_run_example_reports_every_specification(self):
        doc = example()
        with tempfile.TemporaryDirectory() as tmp:
            sc.run_all(doc, EXAMPLE, tmp, timeout=120)
            out = sc.summarize(doc, os.path.join(tmp, "results"))
        self.assertTrue(out["all_specifications_reported"])
        self.assertEqual([r["key"] for r in out["specifications"]],
                         ["primary", "unadjusted", "trimmed", "forced-failure"])
        self.assertEqual(out["status_counts"], {"pass": 3, "fail": 1})
        qc = out["qc_pass"]
        self.assertEqual(qc["n"], 3)
        self.assertLessEqual(qc["min"], qc["median"])
        self.assertLessEqual(qc["median"], qc["max"])
        # The adjusted estimates sit near the true 0.30 and the unadjusted one is pulled up by the confounder.
        by_key = {r["key"]: r for r in out["specifications"]}
        self.assertGreater(by_key["unadjusted"]["estimate"], by_key["primary"]["estimate"])
        self.assertNotIn("most_favourable", out)

    def test_missing_result_stays_in_table(self):
        doc = example()
        with tempfile.TemporaryDirectory() as tmp:
            out = sc.summarize(doc, tmp)
        self.assertEqual(out["status_counts"], {"missing": 4})
        self.assertIsNone(out["qc_pass"])
        self.assertIn("warning", out)

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "bad.json")
            d = example()
            d["specifications"] = d["specifications"][:1]
            json.dump(d, open(bad, "w"))
            self.assertEqual(sc.main(["validate", bad]), 1)
            self.assertEqual(sc.main(["validate", os.path.join(tmp, "nope.json")]), 2)
            self.assertEqual(sc.main(["validate", EXAMPLE]), 0)


if __name__ == "__main__":
    unittest.main()

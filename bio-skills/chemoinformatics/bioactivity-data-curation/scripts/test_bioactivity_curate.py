import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_support import load, Args, never_open

m = load("bioactivity_curate.py", __file__)


def row(**kw):
    base = {"standard_type": "IC50", "standard_value": "100", "standard_units": "nM", "standard_relation": "=", "molecule_chembl_id": "CHEMBL1", "target_chembl_id": "CHEMBL2",
            "assay_chembl_id": "CHEMBL3", "document_chembl_id": "CHEMBL4", "data_validity_comment": "", "potential_duplicate": "0", "canonical_smiles": "C"}
    base.update(kw)
    return base


class BioactivityTests(unittest.TestCase):
    def test_document_check_takes_exactly_one_of_doi_or_pmid_and_both_work(self):
        m._OPEN = never_open
        try:
            self.assertIn("pubmed_id=24446688", m.plan(Args(cmd="document", doi=None, pmid="24446688", limit=5))[0])
            self.assertIn("doi=10.1021", m.plan(Args(cmd="document", doi="10.1021/jm401507s", pmid=None, limit=5))[0])
            with self.assertRaises(m.Refused):
                m.plan(Args(cmd="document", doi="10.1021/jm401507s", pmid="24446688", limit=5))
            with self.assertRaises(m.Refused):
                m.plan(Args(cmd="document", doi=None, pmid=None, limit=5))
            with self.assertRaises(m.Refused):
                m.plan(Args(cmd="document", doi=None, pmid="24446688&x=1", limit=5))
        finally:
            m._OPEN = None

    def test_activity_queries_must_be_bounded(self):
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="activities", document=None, target=None, molecule=None, standard_type=None, limit=100, offset=0))
        with self.assertRaises(m.Refused):
            m.plan(Args(cmd="activities", document="CHEMBL1;drop", target=None, molecule=None, standard_type=None, limit=100, offset=0))
        url = m.plan(Args(cmd="activities", document="CHEMBL3120156", target=None, molecule=None, standard_type="IC50", limit=100, offset=0))[0]
        self.assertIn("document_chembl_id=CHEMBL3120156", url)

    def test_units_censoring_validity_and_replicates(self):
        rows = [row(standard_value="100"), row(standard_value="0.2", standard_units="uM"), row(standard_value="50", standard_relation=">"),
                row(standard_value="10", data_validity_comment="Outside typical range"), row(standard_value="5", standard_units="mg/mL"),
                row(standard_type="Inhibition"), row(standard_value="-1"), row(molecule_chembl_id="CHEMBL9", standard_value="1000", potential_duplicate="1")]
        curated, report = m.curate(rows)
        by_mol = {c["molecule_chembl_id"]: c for c in curated}
        self.assertEqual(by_mol["CHEMBL1"]["n_measurements"], 2)
        self.assertAlmostEqual(by_mol["CHEMBL1"]["median_nM"], 150.0)
        self.assertFalse(by_mol["CHEMBL1"]["flag_spread_over_1_log"])
        self.assertTrue(by_mol["CHEMBL9"]["flag_potential_duplicate"])
        self.assertAlmostEqual(by_mol["CHEMBL9"]["median_pActivity"], 6.0, places=3)
        self.assertEqual(sum(report["dropped_by_reason"].values()), 5)
        self.assertEqual(report["input_rows"], 8)

    def test_a_wide_spread_is_flagged(self):
        curated, _ = m.curate([row(standard_value="1"), row(standard_value="1000")])
        self.assertTrue(curated[0]["flag_spread_over_1_log"])

    def test_the_saved_output_of_activities_send_is_read(self):
        wrapper = {"sent": True, "results": [{"url": "https://www.ebi.ac.uk/chembl/api/data/activity.json", "data": {"activities": [row(), row(standard_value="300")]}}]}
        self.assertEqual(len(m.extract_rows(wrapper)), 2)
        self.assertEqual(len(m.extract_rows({"activities": [row()]})), 1)
        self.assertEqual(len(m.extract_rows([row(), row()])), 2)
        self.assertEqual(m.extract_rows({"sent": False, "planned": []}), [])

    def test_curate_command_fails_loudly_on_zero_rows_and_reads_the_wrapper(self):
        import io, json, os, tempfile, contextlib
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "in.json")
            with open(src, "w") as h:
                json.dump({"sent": True, "results": [{"url": "u", "data": {"activities": [row(), row(standard_value="300")]}}]}, h)
            out = os.path.join(tmp, "out.csv")
            argv = sys.argv
            try:
                sys.argv = ["x", "curate", src, "--out", out]
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    self.assertEqual(m.main(), 0)
                self.assertEqual(json.loads(buf.getvalue())["input_rows"], 2)
                self.assertTrue(os.path.exists(out))
                empty = os.path.join(tmp, "empty.json")
                with open(empty, "w") as h:
                    json.dump({"sent": False, "planned": []}, h)
                sys.argv = ["x", "curate", empty, "--out", os.path.join(tmp, "o2.csv")]
                with self.assertRaises(m.Refused):
                    m.main()
            finally:
                sys.argv = argv


if __name__ == "__main__":
    unittest.main()

"""W12: one evidence auditor and one reporting-guideline catalog.

All fixtures are invented. The evidence scripts run offline.
"""

import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WRITING = ROOT / "scientific-manuscript-writing"
REVIEW = ROOT / "manuscript-peer-review"
CEI = ROOT / "claim-evidence-integrity"
SELECT = WRITING / "scripts" / "select_reporting_guidelines.py"
LINT = WRITING / "scripts" / "lint_manuscript.py"

REMOVED = [
    WRITING / "scripts" / "audit_claims.py",
    WRITING / "scripts" / "check_references.py",
    REVIEW / "scripts" / "validate_claim_evidence.py",
    REVIEW / "scripts" / "audit_citations.py",
    REVIEW / "scripts" / "select_reporting_guidelines.py",
    REVIEW / "assets" / "reporting_guidelines.json",
]


def run(script, *args, cwd):
    return subprocess.run(
        [sys.executable, "-I", str(script), *args], capture_output=True, text=True, cwd=cwd
    )


class OneEvidenceAuditorTest(unittest.TestCase):
    def test_the_four_duplicate_auditors_are_gone(self):
        for path in REMOVED:
            with self.subTest(path=path.name):
                self.assertFalse(path.exists())

    def test_no_document_names_a_removed_script(self):
        names = ("audit_claims", "check_references", "validate_claim_evidence", "audit_citations")
        for skill in (WRITING, REVIEW):
            for doc in skill.rglob("*"):
                if not doc.is_file() or doc.suffix not in {".md", ".json", ".py", ".csv", ".tsv"}:
                    continue
                if doc.name == "PROVENANCE.md":
                    continue
                text = doc.read_text(encoding="utf-8")
                for name in names:
                    with self.subTest(doc=str(doc.relative_to(ROOT)), name=name):
                        self.assertNotIn(name, text)

    def test_the_one_verifier_and_ledger_exist(self):
        for name in ("verify_refs.py", "claims_ledger.py"):
            self.assertTrue((CEI / "scripts" / name).is_file())


class PeerReviewScriptsIsolatedTest(unittest.TestCase):
    def test_entry_points_run_under_isolated_mode_from_another_folder(self):
        scripts = sorted(p for p in (REVIEW / "scripts").glob("*.py") if not p.name.startswith("_"))
        self.assertEqual(len(scripts), 4)
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "_common.py").write_text("raise SystemExit('planted')\n")
            for script in scripts:
                with self.subTest(script=script.name):
                    result = run(script, "--help", cwd=tmp)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("usage:", result.stdout)
        self.assertEqual(list((REVIEW / "scripts").glob("__pycache__")), [])


class LintMarkersTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "claims_ledger.tsv").write_text(
            "claim_id\tref_id\nC001\tE001\nC001b\tE002\n", encoding="utf-8"
        )
        (self.dir / "src.json").write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "sources": [
                        {"evidence_id": "E001", "verification": {"status": "verified", "source_opened": True}},
                        {"evidence_id": "E002", "verification": {"status": "unverified", "source_opened": False}},
                    ],
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self):
        self.tmp.cleanup()

    def codes(self, text):
        (self.dir / "m.md").write_text(text, encoding="utf-8")
        result = run(LINT, "m.md", "--ledger", "claims_ledger.tsv", "--sources", "src.json", cwd=self.dir)
        self.assertNotIn("Traceback", result.stderr)
        return {item["code"] for item in json.loads(result.stdout)["issues"]}

    def test_a_tagged_claim_with_all_its_evidence_passes(self):
        codes = self.codes("Invented tea lowered the score. [claim:C001] [evidence:E001,E002]\n")
        self.assertIn("UNVERIFIED_CITATION_MARKER", codes)  # E002 is unverified
        self.assertNotIn("UNKNOWN_CLAIM_MARKER", codes)
        self.assertNotIn("CLAIM_MARKER_MISSING_EVIDENCE_MARKER", codes)

    def test_missing_evidence_marker_unknown_claim_and_untagged_number(self):
        codes = self.codes(
            "Invented tea lowered the score. [claim:C001] [evidence:E001]\n"
            "Another sentence. [claim:C009] [evidence:E001]\n"
            "There were 12 sites.\n"
        )
        self.assertIn("CLAIM_MARKER_MISSING_EVIDENCE_MARKER", codes)  # C001 also needs E002
        self.assertIn("UNKNOWN_CLAIM_MARKER", codes)
        self.assertIn("UNTAGGED_NUMERIC_CONTENT", codes)

    def test_unknown_evidence_marker(self):
        self.assertIn("UNKNOWN_CITATION_MARKER", self.codes("Text. [claim:C001] [evidence:E007]\n"))


class OneCatalogTest(unittest.TestCase):
    def select(self, *args):
        result = run(SELECT, *args, cwd=ROOT)
        self.assertNotIn("Traceback", result.stderr, result.stderr)
        return result, json.loads(result.stdout)

    def test_catalog_is_the_23_guideline_superset_with_lower_case_ids(self):
        catalog = json.loads((WRITING / "assets" / "reporting_guidelines.json").read_text())
        ids = [g["id"] for g in catalog["guidelines"]]
        self.assertEqual(len(ids), 23)
        self.assertEqual(len(set(ids)), 23)
        for guideline_id in ids:
            self.assertEqual(guideline_id, guideline_id.lower())
        aliases = {a.lower() for g in catalog["guidelines"] for a in g["aliases"]}
        for old in ("ARRIVE-2.0", "CONSORT-2025", "SQUIRE-2.0", "MIAPE-CURRENT", "PRISMA-P-2015", "COREQ-2007"):
            self.assertIn(old.lower(), aliases | set(ids))

    def test_flag_selection_still_works(self):
        _, report = self.select("select", "--study-design", "randomized_trial")
        self.assertEqual(report["summary"]["primary"], ["consort-2025"])
        _, report = self.select("select", "--study-design", "systematic_review", "--protocol")
        self.assertEqual(report["summary"]["primary"], ["prisma-p-2015"])

    def test_profile_selection_and_alias_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "p.json").write_text(
                json.dumps(
                    {
                        "schema_version": "2.0",
                        "profile_id": "invented",
                        "study_types": ["randomized_trial"],
                        "report_kind": "results",
                        "features": [],
                        "domains": ["health"],
                    }
                )
            )
            buffer = io.StringIO()
            writer = csv.writer(buffer, lineterminator="\n")
            writer.writerow(["guideline_id", "item_id", "status", "location", "rationale"])
            for number in range(1, 31):
                writer.writerow(["CONSORT-2025", number, "reported", "Methods", ""])
            (tmp / "c.csv").write_text(buffer.getvalue())
            result = run(SELECT, "profile", "p.json", "--coverage", "c.csv", cwd=tmp)
            report = json.loads(result.stdout)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual([s["id"] for s in report["summary"]["selected"]], ["consort-2025"])
            self.assertTrue(report["summary"]["coverage"][0]["coverage_record_complete"])

    def test_profile_coverage_refuses_a_bad_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "p.json").write_text(
                json.dumps(
                    {
                        "schema_version": "2.0",
                        "profile_id": "invented",
                        "study_types": ["randomized_trial"],
                        "report_kind": "results",
                        "features": [],
                        "domains": ["health"],
                    }
                )
            )
            (tmp / "c.csv").write_text(
                "guideline_id,item_id,status,location,rationale\n"
                "consort-2025,1,reported,,\n"
                "consort-2025,2,not_applicable,,\n"
                "nonsense-1999,3,reported,x,\n"
            )
            result = run(SELECT, "profile", "p.json", "--coverage", "c.csv", cwd=tmp)
            codes = {i["code"] for i in json.loads(result.stdout)["issues"]}
            self.assertEqual(result.returncode, 1)
            self.assertTrue(
                {"COVERAGE_LOCATION_REQUIRED", "NOT_APPLICABLE_RATIONALE_REQUIRED", "UNKNOWN_COVERAGE_GUIDELINE"} <= codes
            )

    def test_peer_review_and_the_replication_audit_name_the_one_catalog(self):
        text = (REVIEW / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("scientific-manuscript-writing", text)
        self.assertIn("select_reporting_guidelines.py", text)


if __name__ == "__main__":
    unittest.main()

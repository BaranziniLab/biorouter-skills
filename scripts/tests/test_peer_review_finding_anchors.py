"""check_finding_anchors.py: the panel finding contract and the quote grading.

All manuscripts and findings here are invented. The script is run as
`python3 -I <skill>/scripts/check_finding_anchors.py`, the form the skill documents.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "manuscript-peer-review" / "scripts" / "check_finding_anchors.py"
MATCHER_DIR = ROOT / "claim-evidence-integrity" / "scripts"

MANUSCRIPT = (
    "Methods. We enrolled 120 invented participants at three sites. The effect was\n"
    "consistent across all sites in the primary analysis (Table 2). Results use 95 percent intervals.\n"
)


def finding(fid="R1-F1", **over):
    base = {
        "id": fid,
        "reviewer": "R1",
        "kind": "evidence",
        "severity": "major",
        "severity_basis": "decision_impact",
        "decision_impact": "limits_central_claim",
        "anchors": [
            {"type": "quote", "location": "Methods", "quote": "The effect was consistent across all sites"}
        ],
    }
    base.update(over)
    return base


def doc(*findings, **over):
    base = {
        "schema": "panel-findings/1",
        "simulated": True,
        "manuscript_version": "v2",
        "findings": list(findings),
    }
    base.update(over)
    return base


class FindingAnchorTest(unittest.TestCase):
    def run_script(self, payload, manuscript=MANUSCRIPT, matcher=None, raw=None):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            f = tmp / "findings.json"
            f.write_text(raw if raw is not None else json.dumps(payload), encoding="utf-8")
            m = tmp / "manuscript.txt"
            m.write_text(manuscript, encoding="utf-8")
            proc = subprocess.run(
                [
                    sys.executable, "-I", str(SCRIPT), str(f), str(m),
                    "--quote-match-dir", str(matcher or MATCHER_DIR),
                ],
                capture_output=True, text=True, timeout=60, cwd=tmp,
            )
        return proc

    def report(self, proc):
        return json.loads(proc.stdout)

    def rules(self, proc):
        return {i["rule"] for i in self.report(proc)["contract_issues"]}

    def test_exact_quote_passes_and_report_has_no_text(self):
        proc = self.run_script(doc(finding()))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self.report(proc)["status"], "ALL_CHECKS_PASSED")
        self.assertNotIn("consistent across", proc.stdout)
        self.assertNotIn("invented participants", proc.stdout)

    def test_absent_quote_needs_attention(self):
        f = finding(anchors=[{"type": "quote", "location": "Methods",
                              "quote": "We enrolled four hundred participants at nine sites"}])
        proc = self.run_script(doc(f))
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(self.report(proc)["rows"][0]["status"], "quote_absent")

    def test_extraction_noise_is_interleaved_and_passes(self):
        noisy = MANUSCRIPT.replace("consistent across", "consistent 86 across")
        proc = self.run_script(doc(finding()), manuscript=noisy)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self.report(proc)["quote_grades"]["INTERLEAVED"], 1)

    def test_must_be_labelled_simulated(self):
        proc = self.run_script(doc(finding(), simulated=False))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("NOT_LABELLED_SIMULATED", self.rules(proc))

    def test_severity_follows_decision_impact(self):
        proc = self.run_script(doc(finding(severity="critical")))
        self.assertIn("SEVERITY_DOES_NOT_FOLLOW_DECISION_IMPACT", self.rules(proc))

    def test_non_string_decision_impact_is_reported_as_contract_issue(self):
        for impact in ([], {}):
            with self.subTest(impact=type(impact).__name__):
                proc = self.run_script(doc(finding(decision_impact=impact)))
                self.assertEqual(proc.returncode, 1, proc.stderr)
                self.assertIn("SEVERITY_DOES_NOT_FOLLOW_DECISION_IMPACT", self.rules(proc))

    def test_field_norm_needs_a_source(self):
        proc = self.run_script(doc(finding(severity_basis="field_norm")))
        self.assertIn("FIELD_NORM_WITHOUT_SOURCE_DOWNGRADE", self.rules(proc))
        ok = self.run_script(doc(finding(severity_basis="field_norm", field_norm_source="venue policy, section 4")))
        self.assertEqual(ok.returncode, 0, ok.stdout)

    def test_missing_reference_is_dated_to_the_version(self):
        mr = finding(kind="missing_reference", severity="minor", decision_impact="local_fix")
        self.assertIn("MISSING_REFERENCE_NOT_DATED_TO_VERSION", self.rules(self.run_script(doc(mr))))
        stale = dict(mr, reference_check={"manuscript_version": "v1", "checked_on": "2026-12-01"})
        self.assertIn("MISSING_REFERENCE_NOT_DATED_TO_VERSION", self.rules(self.run_script(doc(stale))))
        good = dict(mr, reference_check={"manuscript_version": "v2", "checked_on": "2026-12-01"})
        self.assertEqual(self.run_script(doc(good)).returncode, 0)

    def test_duplicate_ids_and_empty_anchor_lists(self):
        proc = self.run_script(doc(finding(), finding()))
        self.assertIn("ID_DUPLICATE", self.rules(proc))
        proc = self.run_script(doc(finding(anchors=[])))
        self.assertIn("ANCHORS_MISSING_OR_TOO_MANY", self.rules(proc))

    def test_no_findings_is_allowed(self):
        proc = self.run_script(doc())
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_duplicate_json_keys_are_refused(self):
        raw = '{"schema": "panel-findings/1", "schema": "x", "simulated": true, "findings": []}'
        proc = self.run_script(None, raw=raw)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("duplicate key", proc.stderr)

    def test_missing_or_relative_matcher_folder_fails_closed(self):
        with tempfile.TemporaryDirectory() as empty:
            proc = self.run_script(doc(finding()), matcher=empty)
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("consistent across", proc.stdout + proc.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, "-I", str(SCRIPT), "a.json", "b.txt", "--quote-match-dir", "relative/dir"],
                capture_output=True, text=True, timeout=60, cwd=tmp,
            )
        self.assertEqual(proc.returncode, 2)

    def test_it_writes_no_bytecode_into_the_matcher_folder(self):
        before = set(MATCHER_DIR.glob("__pycache__"))
        self.run_script(doc(finding()))
        self.assertEqual(set(MATCHER_DIR.glob("__pycache__")), before)


if __name__ == "__main__":
    unittest.main()

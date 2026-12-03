"""CLI regression tests for claim text binding, using invented text."""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LINT = Path(__file__).resolve().parents[1] / "scripts" / "lint_manuscript.py"


class ClaimTextBinding(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.manuscript = root / "manuscript.md"
        self.ledger = root / "claims_ledger.tsv"
        self.claim = "The parcel weighed 12 grams."
        self.digest = hashlib.sha256(self.claim.encode("utf-8")).hexdigest()
        self.manuscript.write_text(
            f"{self.claim} [claim:C001] [evidence:E001,E002]\n", encoding="utf-8"
        )

    def write_ledger(self, first_digest, second_digest):
        self.ledger.write_text(
            "claim_id\tref_id\tclaim_text_sha256\n"
            f"C001\tE001\t{first_digest}\nC001b\tE002\t{second_digest}\n",
            encoding="utf-8",
        )

    def run_lint(self, *args):
        return subprocess.run(
            [sys.executable, "-I", str(LINT), str(self.manuscript), *args],
            capture_output=True,
            text=True,
        )

    def assert_requires_reverification(self):
        result = self.run_lint("--ledger", str(self.ledger))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            [issue for issue in json.loads(result.stdout)["issues"] if issue["severity"] == "error"],
            [
                {
                    "severity": "error",
                    "code": "CLAIM_TEXT_REVERIFICATION_REQUIRED",
                    "location": "line:1",
                    "item_id": "C001",
                }
            ],
        )
        self.assertNotIn("parcel weighed", result.stdout + result.stderr)
        self.assertNotIn(self.digest, result.stdout + result.stderr)

    def test_matching_digest_accepts_whitespace_and_marker_changes(self):
        self.write_ledger(self.digest, self.digest)
        self.manuscript.write_text(
            "The parcel  weighed 12 grams. [claim:C001] [@E002] [@E001]\n",
            encoding="utf-8",
        )
        result = self.run_lint("--ledger", str(self.ledger))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_edited_claim_is_rejected_until_all_rows_are_reverified(self):
        self.write_ledger(self.digest, self.digest)
        edited = self.claim.replace("12", "21")
        self.manuscript.write_text(
            f"{edited} [claim:C001] [evidence:E001,E002]\n", encoding="utf-8"
        )
        self.assert_requires_reverification()
        new_digest = hashlib.sha256(edited.encode("utf-8")).hexdigest()
        self.write_ledger(new_digest, self.digest)
        self.assert_requires_reverification()
        self.write_ledger(new_digest, new_digest)
        result = self.run_lint("--ledger", str(self.ledger))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_legacy_ledger_requires_reverification(self):
        self.ledger.write_text(
            "claim_id\tref_id\nC001\tE001\nC001b\tE002\n", encoding="utf-8"
        )
        self.assert_requires_reverification()

    def test_digest_command_prints_only_the_digest(self):
        result = self.run_lint("--claim-text-sha256", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, self.digest + "\n")
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()

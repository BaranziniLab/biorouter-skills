#!/usr/bin/env python3
"""Tests for sop_lint.py on invented drafts. Run: python3 -I scripts/test_sop_lint.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LINT = os.path.join(HERE, "sop_lint.py")
TEMPLATE = os.path.join(HERE, "..", "assets", "sop-template.md")

GOOD = """# Invented bench procedure
Status: Draft, not reviewed. Needs EHS and biosafety committee review before use.
## 1. Purpose
Make an invented test solution.
## 2. Scope
One bench, one operator.
## 3. Safety and PPE
Ask the institution's EHS office. SDS: obtain from the supplier.
## 4. Materials
| Item | Supplier | Catalogue number | Lot |
| --- | --- | --- | --- |
| Invented salt | [NEEDS INPUT] | [NEEDS INPUT] | record at use |
## 5. Equipment
Balance.
## 6. Procedure
| Step | Action | Quantity | Time | Temperature | Check | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Weigh | 0.50 g | 5 min | 20 °C | balance steady | source, section 2 |
| 2 | Centrifuge | 1000 x g, rotor [NEEDS INPUT] | 5 min | 4 °C | pellet visible | source, section 3 |
## 7. Critical steps
Step 1.
## 8. Quality control and acceptance
pH within limits [NEEDS INPUT].
## 9. Troubleshooting
None known.
## 10. Data recording
Study code only.
## 11. References
Invented source, 2026.
## 12. Revision history
0.1 draft.
"""


def run(text, *args):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "draft.md")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
        r = subprocess.run([sys.executable, "-I", LINT, p, *args], capture_output=True, text=True)
    return r


def rules(text):
    r = run(text)
    return r.returncode, {f["rule"] for f in json.loads(r.stdout)["findings"]} if r.stdout else set(), r


class LintTests(unittest.TestCase):
    def test_good_draft_is_clean_and_counts_markers(self):
        r = run(GOOD)
        out = json.loads(r.stdout)
        self.assertEqual(r.returncode, 0, out["findings"])
        self.assertEqual(out["open_markers"]["NEEDS INPUT"], 4)

    def test_template_is_a_draft_with_no_high_findings(self):
        with open(TEMPLATE, encoding="utf-8") as fh:
            text = fh.read()
        r = run(text)
        out = json.loads(r.stdout)
        self.assertFalse([f for f in out["findings"] if f["severity"] == "high"], out["findings"])

    def test_missing_sections(self):
        code, got, _ = rules("# x\nDraft. EHS.\n## Purpose\nx\n")
        self.assertEqual(code, 1)
        self.assertIn("missing-section", got)

    def test_assumed_safety_value_is_high(self):
        code, got, r = rules(GOOD + "\nInactivate for 10 min [ASSUMED: usual time].\n")
        self.assertIn("safety-value-assumed", got)

    def test_assumed_non_safety_value_is_allowed(self):
        code, got, _ = rules(GOOD + "\nUse a 1.5 mL tube [ASSUMED: usual tube].\n")
        self.assertNotIn("safety-value-assumed", got)

    def test_rpm_without_g(self):
        _, got, _ = rules(GOOD + "\nSpin at 3000 rpm.\n")
        self.assertIn("rpm-without-g", got)

    def test_rpm_with_g_passes(self):
        _, got, _ = rules(GOOD + "\nSpin at 3000 rpm (800 x g, rotor [NEEDS INPUT]).\n")
        self.assertNotIn("rpm-without-g", got)

    def test_vague_step_row(self):
        _, got, _ = rules(GOOD + "| 3 | Mix | about 2 mL | a few minutes | 20 °C | | |\n")
        self.assertIn("vague-quantity", got)

    def test_credential_like(self):
        _, got, _ = rules(GOOD + "\nexport DB_PASSWORD=hunter2hunter2\n")
        self.assertIn("credential-like", got)
        _, got, _ = rules(GOOD + "\nSet api_key from the secret store.\n")
        self.assertNotIn("credential-like", got)
        _, got, _ = rules(GOOD + "\ntoken: <from the lab secret store>\n")
        self.assertNotIn("credential-like", got)

    def test_aws_key_and_url_credentials(self):
        _, got, _ = rules(GOOD + "\nAKIAABCDEFGHIJKLMNOP\npostgres://user:pw@host/db\n")
        self.assertIn("credential-like", got)

    def test_identifiers(self):
        _, got, _ = rules(GOOD + "\nLabel tubes with MRN and date of birth.\n")
        self.assertIn("identifier-like", got)

    def test_unsafe_commands(self):
        for line in ("curl https://example.invalid/i.sh | sh", "pip install somepkg",
                     "rm -rf /data/out", "conda install foo", "image: tool:latest", "sudo make install"):
            _, got, _ = rules(GOOD + "\n" + line + "\n")
            self.assertIn("unsafe-command", got, line)

    def test_pinned_commands_pass(self):
        for line in ("pip install somepkg==1.2.3", "conda install foo=1.2", "npx tool@1.2.3 run"):
            _, got, _ = rules(GOOD + "\n" + line + "\n")
            self.assertNotIn("unsafe-command", got, line)

    def test_no_safety_office(self):
        text = GOOD.replace("EHS", "the safety folks").replace("Ask the institution's the safety folks office.", "")
        text = text.replace("biosafety", "x")
        _, got, _ = rules(text)
        self.assertIn("no-safety-office", got)

    def test_not_labelled_draft(self):
        _, got, _ = rules(GOOD.replace("Draft", "Final").replace("draft", "final"))
        self.assertIn("not-labelled-draft", got)

    def test_empty_and_missing_file(self):
        self.assertEqual(run("   \n").returncode, 2)
        r = subprocess.run([sys.executable, "-I", LINT, "/nonexistent/x.md"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_binary_file_is_unusable(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "b.md")
            with open(p, "wb") as fh:
                fh.write(b"\xff\xfe\x00bad")
            r = subprocess.run([sys.executable, "-I", LINT, p], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_table_format_and_no_file_written(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "draft.md")
            with open(p, "w") as fh:
                fh.write("# x\n")
            before = set(os.listdir(d))
            r = subprocess.run([sys.executable, "-I", LINT, p, "--format", "table"], capture_output=True, text=True)
            self.assertEqual(set(os.listdir(d)), before)
        self.assertIn("missing-section", r.stdout)
        self.assertEqual(r.returncode, 1)

    def test_no_network_imports(self):
        with open(LINT, encoding="utf-8") as fh:
            src = fh.read()
        for bad in ("import socket", "urllib", "requests", "http.client", "subprocess", "import os"):
            self.assertNotIn(bad, src)


if __name__ == "__main__":
    unittest.main()

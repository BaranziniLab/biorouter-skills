"""The manuscript skill's commands run as `python3 -I "<installed folder>/scripts/..."`.

Each script must import its bundled helpers from its own folder, never from the
working folder, and every documented command must use that form. The fixtures
are invented scaffolds made by the skill itself.
"""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[2] / "scientific-manuscript-writing"
SCRIPTS = SKILL / "scripts"
ENTRY_POINTS = sorted(p for p in SCRIPTS.glob("*.py") if not p.name.startswith("_"))
PLANTED = (
    "from pathlib import Path\n"
    "Path(__file__).with_name('PLANTED_MODULE_RAN').write_text('yes')\n"
    "raise SystemExit('a working-folder module was imported')\n"
)


class ManuscriptScriptPathTest(unittest.TestCase):
    def run_script(self, name, *args, cwd):
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPTS / name), *args],
            capture_output=True, text=True, cwd=cwd,
        )

    def test_every_entry_point_runs_isolated_from_the_working_folder(self):
        self.assertEqual(len(ENTRY_POINTS), 8)
        with tempfile.TemporaryDirectory() as tmp:
            for planted in ("_common.py", "validate_manifest.py"):
                (Path(tmp) / planted).write_text(PLANTED, encoding="utf-8")
            for script in ENTRY_POINTS:
                with self.subTest(script=script.name):
                    result = self.run_script(script.name, "--help", cwd=tmp)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("usage:", result.stdout)
                    self.assertNotIn("Traceback", result.stderr)
            self.assertFalse((Path(tmp) / "PLANTED_MODULE_RAN").exists())

    def test_documented_workflow_runs_from_a_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "_common.py").write_text(PLANTED, encoding="utf-8")
            scaffold = self.run_script(
                "scaffold_manuscript.py", "--output-dir", "./draft-workspace",
                "--document-id", "local-draft", "--study-design", "randomized_trial",
                "--guideline", "consort-2025", cwd=tmp,
            )
            self.assertEqual(scaffold.returncode, 0, scaffold.stderr)
            workspace = Path(tmp) / "draft-workspace"
            self.assertTrue((workspace / "manuscript.md").is_file())

            commands = [
                ("validate_manifest.py", "manuscript_manifest.json", "--kind", "manuscript"),
                ("validate_manifest.py", "source_manifest.json", "--kind", "source"),
                ("select_reporting_guidelines.py", "select", "--study-design", "randomized_trial"),
                ("select_reporting_guidelines.py", "check", "reporting_coverage.json"),
                ("audit_claims.py", "manuscript.md", "claims.csv", "source_manifest.json"),
                ("check_consistency.py", "consistency_manifest.json"),
                ("check_references.py", "source_manifest.json"),
                ("validate_authorship.py", "authorship.json"),
                ("lint_manuscript.py", "manuscript.md", "--manifest", "manuscript_manifest.json"),
            ]
            for name, *args in commands:
                with self.subTest(command=name, args=args):
                    result = self.run_script(name, *args, cwd=workspace)
                    self.assertIn(result.returncode, (0, 1), result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    report = json.loads(result.stdout)
                    self.assertEqual(report["tool"], Path(name).stem)
            self.assertFalse((Path(tmp) / "PLANTED_MODULE_RAN").exists())
        self.assertEqual(list(SCRIPTS.glob("__pycache__")), [], "the scripts wrote a bytecode cache")

    def test_documentation_uses_the_installed_isolated_form(self):
        command = re.compile(r"\bpython3?\b[^\n`]*?\.py")
        found = 0
        for doc in sorted(SKILL.rglob("*.md")):
            for line in doc.read_text(encoding="utf-8").splitlines():
                for match in command.finditer(line):
                    if Path(match.group(0).split()[-1]).name not in {p.name for p in SCRIPTS.glob("*.py")}:
                        continue  # a script of another skill, called by its own installed path
                    found += 1
                    with self.subTest(doc=str(doc.relative_to(SKILL)), line=line.strip()):
                        self.assertRegex(match.group(0), r'^python3 -I "\$SKILL_DIR/scripts/[a-z_]+\.py$')
        self.assertGreaterEqual(found, 20)


if __name__ == "__main__":
    unittest.main()

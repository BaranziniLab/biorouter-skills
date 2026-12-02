"""Tests for scripts/precommit_screen.py on invented repositories in temporary folders.

    python3 -I -m unittest discover -s tests          (from the skill folder)
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SCREEN = str(HERE / "scripts" / "precommit_screen.py")
CHECK = str(HERE.parent / "repo-sensitive-data-hygiene" / "scripts" / "check_secrets.py")
HAVE_CHECK = Path(CHECK).is_file()
KEY = "sk-" + "proj-" + "Ab3dE6gH9jK2mN5pQ8sT1vW4yZ7cF0hJ"


def git(cwd, *args):
    env = {"PATH": os.environ.get("PATH", ""), "HOME": str(cwd), "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_CONFIG_SYSTEM": os.devnull, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
    subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=cwd, env=env, check=True, capture_output=True, timeout=60)


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class Screen(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ps-test-")).resolve()
        self.repo = self.tmp / "home" / "repo"
        self.repo.mkdir(parents=True)
        git(self.repo, "init", "-q", "-b", "main")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def stage(self, rel, content=b"x\n"):
        p = self.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content if isinstance(content, bytes) else content.encode())
        git(self.repo, "add", "-f", rel)

    def screen(self, *args, scan=False):
        flags = ["--secrets-script", CHECK] if scan else ["--no-secret-scan"]
        env = {"PATH": os.environ.get("PATH", ""), "HOME": str(self.tmp / "home")}
        return subprocess.run([sys.executable, "-I", SCREEN, *flags, *args], cwd=self.repo,
                              capture_output=True, text=True, env=env, timeout=120)

    def test_each_category_stops_the_commit(self):
        nb = {"cells": [{"cell_type": "code", "source": ["1"], "outputs": [{"output_type": "stream", "name": "stdout", "text": ["row"]}]}], "nbformat": 4}
        cases = {
            "big.bin": (b"0" * 2000, ["--max-bytes", "1000"], "large-file"),
            "data/cohort.xlsx": (b"x", [], "data-extension"),
            "reads/sample.fastq": (b"x", [], "data-extension"),
            "archive.tar.gz": (b"x", [], "data-extension"),
            "tables/all.csv": (b"a,b\n" * 100, ["--table-bytes", "100"], "large-table"),
            "data/raw/notes.md": (b"x", [], "data-path"),
            "study/patients/readme.md": (b"x", [], "data-path"),
            "n.ipynb": (json.dumps(nb).encode(), [], "notebook-outputs"),
            ".env": (b"A=1\n", [], "credential-file"),
            "deploy/id_ed25519": (b"x", [], "credential-file"),
        }
        for rel, (content, args, category) in cases.items():
            with self.subTest(file=rel):
                self.stage(rel, content)
                p = self.screen(*args)
                self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
                self.assertIn(f"STOP {category}: {rel}", p.stdout)
                git(self.repo, "rm", "-q", "--cached", "-f", rel)

    def test_clean_stage_passes_and_prints_no_contents(self):
        self.stage("src/analysis.py", "print('hello')\n")
        self.stage("README.md", "# readme\n")
        self.stage("small.csv", "a,b\n1,2\n")
        clean = {"cells": [{"cell_type": "code", "source": ["1"], "outputs": []}], "nbformat": 4}
        self.stage("clean.ipynb", json.dumps(clean))
        self.stage(".env.example", "API_KEY=changeme\n")
        p = self.screen()
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertNotIn("hello", p.stdout)

    def test_allow_waives_one_exact_path_only(self):
        self.stage("a/data.xlsx")
        self.stage("b/other.xlsx")
        p = self.screen("--allow", "a/data.xlsx")
        self.assertEqual(p.returncode, 1)
        self.assertNotIn("a/data.xlsx", p.stdout)
        self.assertIn("b/other.xlsx", p.stdout)

    def test_unstaged_files_are_not_screened(self):
        (self.repo / "data").mkdir()
        (self.repo / "data" / "x.xlsx").write_bytes(b"x")
        self.stage("ok.txt")
        self.assertEqual(self.screen().returncode, 0)

    def test_secret_scan_not_run_is_incomplete_not_clean(self):
        self.stage("ok.txt")
        env = {"PATH": os.environ.get("PATH", ""), "HOME": str(self.tmp / "home")}
        p = subprocess.run([sys.executable, "-I", SCREEN], cwd=self.repo, capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(p.returncode, 3)
        self.assertIn("secret scan: not run", p.stdout)

    def test_not_a_repository_exits_two(self):
        plain = self.tmp / "plain"
        plain.mkdir()
        env = {"PATH": os.environ.get("PATH", ""), "HOME": str(self.tmp)}
        p = subprocess.run([sys.executable, "-I", SCREEN, "--no-secret-scan"], cwd=plain, capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(p.returncode, 2)

    @unittest.skipUnless(HAVE_CHECK, "the hygiene skill is not beside this one")
    def test_secret_scan_hit_stops_and_prints_no_value(self):
        self.stage("config.txt", "ok\n")
        self.stage("settings/app.env", f"OPENAI_API_KEY={KEY}\n")
        p = self.screen(scan=True)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("STOP secret-scan", p.stdout)
        self.assertNotIn(KEY, p.stdout + p.stderr)

    @unittest.skipUnless(HAVE_CHECK, "the hygiene skill is not beside this one")
    def test_secret_scan_clean(self):
        self.stage("config.txt", "ok\n")
        p = self.screen(scan=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("secret scan: clean", p.stdout)

    @unittest.skipUnless(HAVE_CHECK, "the hygiene skill is not beside this one")
    def test_a_token_in_ordinary_source_stops_the_commit(self):
        self.stage("app.py", f'KEY = "{KEY}"\n')
        p = self.screen(scan=True)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("STOP secret-scan", p.stdout)
        self.assertNotIn(KEY, p.stdout + p.stderr)

    @unittest.skipUnless(HAVE_CHECK, "the hygiene skill is not beside this one")
    def test_clean_output_reports_coverage_and_its_limit(self):
        self.stage("app.py", "print(1)\n")
        p = self.screen(scan=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("1 staged file(s) read", p.stdout)
        self.assertIn("known token shapes only", p.stdout)

    def test_repository_configuration_runs_nothing(self):
        self.stage("a.txt")
        canary = self.tmp / "canary"
        with open(self.repo / ".git" / "config", "a") as fh:
            fh.write(f"[core]\n\tfsmonitor = touch {canary}\n\tpager = touch {canary}\n[diff]\n\texternal = touch {canary}\n")
        self.screen()
        self.assertFalse(canary.exists())


if __name__ == "__main__":
    unittest.main()

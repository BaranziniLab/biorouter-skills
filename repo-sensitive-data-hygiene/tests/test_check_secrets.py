"""Tests for scripts/check_secrets.py, run on invented data in temporary folders.

    python3 -I -m unittest discover -s tests          (from the skill folder)

Every secret below is invented and built from pieces, so no whole credential
string sits in this file. A fixture that the script misses fails the test by
name: a scanner that quietly finds nothing is the failure this suite exists
to catch.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = str(Path(__file__).resolve().parent.parent / "scripts" / "check_secrets.py")
HAVE_GIT = shutil.which("git") is not None

# Invented values, assembled so the source holds no complete token.
OPENAI = "sk-" + "proj-" + "Ab3dE6gH9jK2mN5pQ8sT1vW4yZ7cF0hJ"
ANTHROPIC = "sk-" + "ant-" + "api03-Qw8Er5Ty2Ui9Op1As4Df7Gh0Jk3Lz6Xc"
GITHUB = "gh" + "p_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
AWS_ID = "AK" + "IA" + "QWERTYUIOP12345X"
AWS_SECRET = "wJalrXUtnFEMI" + "/K7MDENG/bPxRfiCY" + "QwertyUiop9"
SLACK = "xo" + "xb-" + "123456789012-AbCdEfGhIjKlMn"
PYPI = "py" + "pi-" + "AgEIcHlwaS5vcmcCJGExYjJjM2Q0LWU1ZjYtNzg5MC1hYmNkLWVmMDEyMzQ1Njc4OQ"
PEM_HEAD = "-----BEGIN " + "RSA PRIVATE KEY-----"
URL_PW = "postgres://analyst:" + "Zx9vB3nM7qL2pK5t" + "@db.internal.example/research"
JWT = "ey" + "Jhbc2dvcml0aG0xMjM" + "." + "eyJzdWIiOiJ0ZXN0LXVzZXItMDAxIn0" + "." + "dGhpc2lzbm90YXJlYWxzaWduYXR1cmU"
BEARER = "Bearer " + "Tq7Lm2Xv9Rb4Ns8Kc1Wd5Ye3Zf6Hg0Jp"

ALL_VALUES = [OPENAI, ANTHROPIC, GITHUB, AWS_ID, AWS_SECRET, SLACK, PYPI, URL_PW, JWT, BEARER.split()[1]]


def run(args, cwd=None, home=None, extra_env=None):
    env = {"PATH": os.environ.get("PATH", ""), "HOME": home or tempfile.gettempdir()}
    env.update(extra_env or {})
    p = subprocess.run([sys.executable, "-I", SCRIPT, *args], capture_output=True, text=True, env=env, cwd=cwd, timeout=120)
    return p


def git(cwd, *args):
    env = {"PATH": os.environ.get("PATH", ""), "HOME": str(cwd), "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_CONFIG_SYSTEM": os.devnull, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
    subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=cwd, env=env, check=True,
                   capture_output=True, timeout=60)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cs-test-")).resolve()
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.root = self.home / "project"
        self.root.mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel, text, mode="w"):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, mode) as fh:
            fh.write(text)
        return p

    def scan(self, *args, root=None):
        return run(["--json", *args, str(root or self.root)], home=str(self.home))

    def findings(self, *args, root=None):
        p = self.scan(*args, root=root)
        self.assertIn(p.returncode, (0, 1), p.stderr)
        return json.loads(p.stdout)


class FixturesMustBeFound(Base):
    def test_every_inspected_kind_gives_a_finding(self):
        nb = {"cells": [
            {"cell_type": "code", "source": ["x = 1\n"], "outputs": []},
            {"cell_type": "code", "source": ["print('hi')\n"], "outputs": [
                {"output_type": "stream", "name": "stdout", "text": ["GITHUB_TOKEN=" + GITHUB + "\n"]}]},
        ], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
        fixtures = {
            ".env": f"OPENAI_API_KEY={OPENAI}\n",
            ".env.production": f"AWS_ACCESS_KEY_ID={AWS_ID}\nAWS_SECRET_ACCESS_KEY={AWS_SECRET}\n",
            "app/.envrc": f"export ANTHROPIC_API_KEY={ANTHROPIC}\n",
            ".Renviron": f"GITHUB_PAT={GITHUB}\n",
            ".netrc": f"machine example.invalid login me password {OPENAI}\n",
            ".npmrc": "//registry.example.invalid/:_authToken=" + "npm_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8\n",
            ".pypirc": f"[pypi]\nusername = __token__\npassword = {PYPI}\n",
            ".git-credentials": f"https://me:{GITHUB}@github.example.invalid\n",
            "config/credentials.json": json.dumps({"slack_token": SLACK}),
            "keys/service-account.json": json.dumps({"type": "service_account", "private_key": PEM_HEAD + "\nMIIEvQ\n-----END " + "RSA PRIVATE KEY-----\n"}),
            "deploy/id_rsa": PEM_HEAD + "\nMIIEvQIBADANBg\n-----END RSA PRIVATE KEY-----\n",
            "certs/server.pem": PEM_HEAD + "\nMIIEvQIBADANBg\n-----END RSA PRIVATE KEY-----\n",
            "analysis/notebook.ipynb": json.dumps(nb),
            ".bash_history": f"curl -H 'Authorization: {BEARER}' https://api.example.invalid/v1\n",
            ".Rhistory": f'Sys.setenv(DB_URL = "{URL_PW}")\n',
            "secrets.yaml": f"db:\n  password: {AWS_SECRET}\n",
            "store/keys.p12": "binary-ish",
        }
        for rel, text in fixtures.items():
            self.write(rel, text)
        report = self.findings()
        where = {f["where"] for f in report["findings"]}
        for rel in fixtures:
            with self.subTest(file=rel):
                self.assertIn(rel, where, f"the scanner missed {rel}")

    def test_notebook_findings_name_the_cell_and_part(self):
        nb = {"cells": [{"cell_type": "code", "source": [], "outputs": []},
                        {"cell_type": "code", "source": [], "outputs": [
                            {"output_type": "stream", "name": "stdout", "text": [f"TOKEN={GITHUB}\n"]}]}]}
        self.write("n.ipynb", json.dumps(nb))
        f = [x for x in self.findings()["findings"] if x["where"] == "n.ipynb"]
        self.assertTrue(f)
        self.assertEqual((f[0]["cell"], f[0]["part"], f[0]["severity"]), (2, "output", "high"))

    def test_clean_project_exits_zero(self):
        self.write("README.md", "Nothing here.\n")
        self.write(".env", "PATH=/usr/bin\nLANG=C\n")
        p = self.scan()
        self.assertEqual(p.returncode, 0, p.stdout)


class FormatSpecificCredentials(Base):
    def kinds(self, rel, text):
        self.write(rel, text)
        return [f for f in self.findings()["findings"] if f["where"] == rel]

    def test_netrc_one_line_and_many_lines(self):
        pw = "Zx9vB3nM7qL2pK5t"
        self.assertTrue(self.kinds(".netrc", f"default login bob password {pw}\n"))
        self.assertTrue(self.kinds("a/.netrc", f"machine h login u password {pw}\n"))
        multi = f"machine h\n  login u\n  password {pw}\n"
        self.assertTrue(self.kinds("_netrc", multi))
        self.assertFalse(self.kinds("b/.netrc", "machine h login u password changeme\n"))

    def test_npmrc_auth_token(self):
        tok = "q7Lm2Xv9Rb4Ns8Kc1Wd5Ye3Zf6Hg0Jp1"
        self.assertTrue(self.kinds(".npmrc", f"//registry.npmjs.org/:_authToken={tok}\n"))
        self.assertTrue(self.kinds("a/.npmrc", f"_authToken={tok}\n"))
        self.assertFalse(self.kinds("b/.npmrc", "//registry.npmjs.org/:_authToken=${NPM_TOKEN}\n"))

    def test_pgpass_and_pgpassword(self):
        self.assertTrue(self.kinds(".pgpass", "db.example:5432:research:analyst:Zx9vB3nM7qL2pK5t\n"))
        self.assertTrue(self.kinds("a/.pgpass", "*:*:*:analyst:short1\n"))
        self.assertFalse(self.kinds("b/.pgpass", "# a comment\n\n"))
        self.assertTrue(self.kinds(".env", "PGPASSWORD=Zx9vB3nM7qL2pK5t\n"))

    def test_values_are_not_printed(self):
        self.write(".netrc", "machine h login u password Zx9vB3nM7qL2pK5t\n")
        p = self.scan()
        self.assertNotIn("Zx9vB3nM7qL2pK5t", p.stdout + p.stderr)


class CommentedOutSecrets(Base):
    def test_a_commented_out_token_is_still_found_but_a_plain_comment_is_not(self):
        self.write(".env", f"# OPENAI_API_KEY={OPENAI}\n# the password is set in the vault, token rotation monthly\n")
        report = self.findings()
        self.assertEqual([f["line"] for f in report["findings"]], [1])


class BinaryFilesAreListed(Base):
    def test_binary_env_is_listed_not_clean(self):
        self.write(".env", ("TOKEN=" + OPENAI).encode("utf-16"), mode="wb")
        report = json.loads(self.scan().stdout)
        self.assertIn("binary or non-UTF-8 file (not read as text)", report["not_inspected"])

    def test_der_key_is_flagged_by_name(self):
        self.write("server.key", b"\x30\x82\x04\xa4\x02\x01\x00\x02\x82" + bytes(64), mode="wb")
        report = json.loads(self.scan().stdout)
        self.assertEqual([f["label"] for f in report["findings"]], ["binary key file by name"])


class NoFalsePositivesOnReferences(Base):
    def test_examples_placeholders_and_references_are_quiet(self):
        self.write(".env.example", f"OPENAI_API_KEY={OPENAI}\n")
        self.write(".env.sample", f"AWS_SECRET_ACCESS_KEY={AWS_SECRET}\n")
        self.write("config/secrets.template", f"TOKEN={GITHUB}\n")
        self.write(".env", "API_KEY=changeme\nTOKEN=${TOKEN}\nSECRET=<your-secret>\nDB_PASSWORD=ENC[AES256_GCM,data:abcdef,tag:ghijkl]\n"
                           "GH=op://vault/item/field\nOTHER=vault:secret/data/app#key\nAPI_TOKEN=xxxxxxxxxxxx\n")
        self.write("README.md", f"key {OPENAI} in prose is not an inspected kind\n")
        report = self.findings()
        self.assertEqual(report["findings"], [], report["findings"])


class NeverPrintsAValue(Base):
    def test_no_value_in_any_output_form(self):
        self.write(".env", "".join(f"K{i}={v}\n" for i, v in enumerate([OPENAI, ANTHROPIC, GITHUB, AWS_ID, SLACK, PYPI])))
        self.write(".netrc", f"machine h login u password {AWS_SECRET}\n")
        self.write(".bash_history", f"curl -H 'Authorization: {BEARER}' https://api.example.invalid\n"
                                    f"psql {URL_PW}\nexport J={JWT}\n")
        for extra in ([], ["--json"], ["--min-severity", "high"]):
            p = run([*extra, str(self.root)], home=str(self.home))
            blob = p.stdout + p.stderr
            for v in ALL_VALUES:
                for piece in (v, v[len(v) // 4: len(v) // 4 + 14]):
                    self.assertNotIn(piece, blob, f"a value leaked with {extra}")
            self.assertIn(p.returncode, (0, 1))

    def test_a_secret_in_the_name_position_is_withheld(self):
        self.write("secrets.json", json.dumps({ANTHROPIC: AWS_ID, "DB_PASSWORD": OPENAI}))
        self.write(".env", f"{GITHUB}={AWS_SECRET}\n")
        for extra in ([], ["--json"]):
            p = run([*extra, str(self.root)], home=str(self.home))
            blob = p.stdout + p.stderr
            for v in (ANTHROPIC, GITHUB):
                for piece in (v[:10], v[:20], v[8:22]):
                    self.assertNotIn(piece, blob, f"a token in a name leaked with {extra}")
            self.assertIn("(name withheld)", blob)
            self.assertIn(p.returncode, (0, 1))

    def test_control_characters_in_names_are_not_echoed(self):
        self.write(".env.\x07beep", f"OPENAI_API_KEY={OPENAI}\n")
        p = run([str(self.root)], home=str(self.home))
        self.assertNotIn("\x07", p.stdout)


class RootRefusals(Base):
    def refused(self, path):
        p = run([str(path)], home=str(self.home))
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertEqual(p.stdout, "")
        return p.stderr

    def test_home_its_parent_and_filesystem_root(self):
        self.write(".env", f"K={OPENAI}\n")
        self.assertIn("home", self.refused(self.home))
        self.assertIn("home", self.refused(self.tmp))
        self.refused("/")

    def test_credential_folders(self):
        for name in (".aws", ".ssh", ".config", ".gnupg"):
            d = self.home / name / "sub"
            d.mkdir(parents=True)
            (d / ".env").write_text(f"K={OPENAI}\n")
            with self.subTest(folder=name):
                self.refused(self.home / name)
                self.refused(d)

    def test_symlink_root_and_missing_root(self):
        link = self.tmp / "link"
        link.symlink_to(self.root)
        self.assertIn("symlink", self.refused(link))
        self.refused(self.tmp / "nope")


class NoSymlinksAndCaps(Base):
    def test_symlinks_are_not_followed_and_are_listed(self):
        outside = self.tmp / "outside"
        outside.mkdir()
        (outside / ".env").write_text(f"K={OPENAI}\n")
        (self.root / ".env").symlink_to(outside / ".env")
        (self.root / "linked").symlink_to(outside)
        report = self.findings()
        self.assertEqual(report["findings"], [])
        self.assertIn("symlink (not followed)", report["not_inspected"])
        self.assertGreaterEqual(report["not_inspected"]["symlink (not followed)"]["count"], 2)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "needs mkfifo")
    def test_a_fifo_named_like_a_secret_does_not_hang(self):
        os.mkfifo(self.root / ".env")
        t0 = time.time()
        report = self.findings()
        self.assertLess(time.time() - t0, 20)
        self.assertEqual(report["findings"], [])

    def test_size_cap_is_reported_and_strict_coverage_fails(self):
        self.write(".env", "A=1\n" + "# pad\n" * 1000)
        p = run(["--json", "--max-file-bytes", "100", "--strict-coverage", str(self.root)], home=str(self.home))
        self.assertEqual(p.returncode, 3)
        self.assertIn("over the size cap", json.loads(p.stdout)["not_inspected"])

    def test_file_count_cap(self):
        for i in range(4):
            self.write(f"d{i}/.env", "PATH=/bin\n")
        p = run(["--json", "--max-files", "2", str(self.root)], home=str(self.home))
        self.assertIn("file count cap reached", json.loads(p.stdout)["not_inspected"])

    def test_fail_on_threshold(self):
        self.write(".env", "DB_PASSWORD=hunter22\n")
        self.assertEqual(run([str(self.root)], home=str(self.home)).returncode, 1)
        self.assertEqual(run(["--fail-on", "high", str(self.root)], home=str(self.home)).returncode, 0)

    def test_long_lines_finish_quickly(self):
        self.write(".env", "A=" + "a" * 300000 + "\n" + "B=" + "sk-" * 50000 + "\n" + "://" * 40000 + "\n")
        t0 = time.time()
        p = run([str(self.root)], home=str(self.home))
        self.assertIn(p.returncode, (0, 1))
        self.assertLess(time.time() - t0, 20)

    def test_isolated_mode_does_not_import_project_code(self):
        canary = self.tmp / "canary"
        (self.root / "json.py").write_text(f"open({str(canary)!r}, 'w').write('x')\n")
        (self.root / ".env").write_text(f"K={OPENAI}\n")
        p = run([str(self.root)], cwd=str(self.root), home=str(self.home))
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertFalse(canary.exists())


@unittest.skipUnless(HAVE_GIT, "git is not installed")
class History(Base):
    def init_repo(self):
        git(self.root, "init", "-q", "-b", "main")

    def test_a_removed_secret_is_found_only_with_history(self):
        self.init_repo()
        self.write(".env", f"OPENAI_API_KEY={OPENAI}\n")
        git(self.root, "add", ".env")
        git(self.root, "commit", "-q", "-m", "oops")
        git(self.root, "rm", "-q", ".env")
        git(self.root, "commit", "-q", "-m", "remove it")
        self.assertEqual(self.findings()["findings"], [])
        report = self.findings("--history")
        hits = [f for f in report["findings"] if f["source"].startswith("history")]
        self.assertTrue(hits, "a secret removed from the tree must still be found in history")
        self.assertIn("not in the current tree", hits[0]["source"])
        p = run(["--history", str(self.root)], home=str(self.home))
        self.assertEqual(p.returncode, 1)
        self.assertNotIn(OPENAI, p.stdout + p.stderr)

    def test_history_without_commits_and_without_a_repo(self):
        self.init_repo()
        self.assertEqual(self.scan("--history").returncode, 0)
        other = self.home / "plain"
        other.mkdir()
        p = run(["--history", str(other)], home=str(self.home))
        self.assertEqual(p.returncode, 2)

    def test_staged_reads_the_index_not_the_working_tree(self):
        self.init_repo()
        self.write("seed.txt", "x\n")
        git(self.root, "add", "seed.txt")
        git(self.root, "commit", "-q", "-m", "seed")
        self.write(".env", f"K={ANTHROPIC}\n")
        git(self.root, "add", ".env")
        self.write(".env", "K=changeme\n")  # the working copy is clean, the index is not
        report = self.findings("--staged")
        self.assertEqual([f["where"] for f in report["findings"]], [".env"])
        self.assertEqual(report["findings"][0]["source"], "staged")
        self.assertEqual(self.findings()["findings"], [])

    def test_include_source_reads_ordinary_source_for_token_shapes(self):
        self.init_repo()
        self.write("app.py", f'KEY = "{ANTHROPIC}"\n')
        self.write("plain.py", 'password = "hunter2hunter2"\nprint(1)\n')
        self.write("img.bin", "a\x00b")
        git(self.root, "add", "app.py", "plain.py", "img.bin")
        self.assertEqual(self.findings("--staged")["findings"], [])
        report = self.findings("--staged", "--include-source")
        self.assertEqual([f["where"] for f in report["findings"]], ["app.py"])
        self.assertIn("binary or non-UTF-8 file (not read as text)", report["not_inspected"])

    def test_history_include_source_finds_a_token_in_ordinary_source(self):
        self.init_repo()
        self.write("app.py", f'KEY = "{ANTHROPIC}"\n')
        git(self.root, "add", "app.py")
        git(self.root, "commit", "-q", "-m", "oops")
        git(self.root, "rm", "-q", "app.py")
        git(self.root, "commit", "-q", "-m", "remove it")
        self.assertEqual(self.findings("--history")["findings"], [])
        report = self.findings("--history", "--include-source")
        hits = [f for f in report["findings"] if f["where"] == "app.py"]
        self.assertTrue(hits)
        self.assertIn("not in the current tree", hits[0]["source"])
        p = run(["--history", "--include-source", str(self.root)], home=str(self.home))
        self.assertNotIn(ANTHROPIC, p.stdout + p.stderr)

    def test_staged_works_in_a_linked_worktree(self):
        self.init_repo()
        self.write("seed.txt", "x\n")
        git(self.root, "add", "seed.txt")
        git(self.root, "commit", "-q", "-m", "seed")
        wt = self.home / "wt"
        git(self.root, "worktree", "add", "-q", "-b", "side", str(wt))
        (wt / ".env").write_text(f"K={GITHUB}\n")
        git(wt, "add", ".env")
        report = self.findings("--staged", root=wt)
        self.assertEqual([f["where"] for f in report["findings"]], [".env"])

    def test_a_hostile_repository_configuration_runs_nothing(self):
        self.init_repo()
        self.write(".env", f"K={OPENAI}\n")
        self.write(".gitattributes", "* diff=evil\n")
        git(self.root, "add", ".")
        git(self.root, "commit", "-q", "-m", "c")
        git(self.root, "rm", "-q", "--cached", ".env")
        self.write("two.txt", "y\n")
        git(self.root, "add", "two.txt")
        canary = self.tmp / "canary"
        touch = f"touch {canary}"
        cfg = (f"[core]\n\tfsmonitor = {touch}\n\tpager = {touch}\n\thooksPath = {self.root}\n\tsshCommand = {touch}\n"
               f"\talternateRefsCommand = {touch}\n[diff]\n\texternal = {touch}\n[diff \"evil\"]\n\ttextconv = {touch}\n"
               f"[filter \"x\"]\n\tclean = {touch}\n[protocol]\n\tallow = always\n"
               f"[extensions]\n\tpartialClone = origin\n[remote \"origin\"]\n\turl = https://example.invalid/x.git\n"
               f"\tpromisor = true\n")
        with open(self.root / ".git" / "config", "a") as fh:
            fh.write(cfg)
        os.makedirs(self.root / ".git" / "hooks", exist_ok=True)
        hook = self.root / ".git" / "hooks" / "post-checkout"
        hook.write_text(f"#!/bin/sh\n{touch}\n")
        hook.chmod(0o755)
        for args in (["--history"], ["--staged"]):
            p = run([*args, str(self.root)], home=str(self.home))
            self.assertIn(p.returncode, (0, 1, 2), p.stderr)
            self.assertFalse(canary.exists(), f"repository configuration ran a command with {args}")

    def test_the_callers_git_environment_and_global_config_are_not_used(self):
        self.init_repo()
        self.write("a.txt", "x\n")
        git(self.root, "add", ".")
        git(self.root, "commit", "-q", "-m", "c")
        canary = self.tmp / "canary"
        hostile = self.tmp / "hostile-gitconfig"
        hostile.write_text(f"[core]\n\tfsmonitor = touch {canary}\n\tpager = touch {canary}\n[alias]\n\trev-list = !touch {canary}\n")
        env = {"GIT_CONFIG_GLOBAL": str(hostile), "GIT_EXTERNAL_DIFF": f"touch {canary}", "GIT_PAGER": f"touch {canary}",
               "GIT_SSH_COMMAND": f"touch {canary}", "GIT_DIR": str(self.tmp / "elsewhere"), "GIT_WORK_TREE": str(self.tmp)}
        for args in (["--history"], ["--staged"]):
            run([*args, str(self.root)], home=str(self.home), extra_env=env)
            self.assertFalse(canary.exists(), f"the caller's git environment was used with {args}")


if __name__ == "__main__":
    unittest.main()

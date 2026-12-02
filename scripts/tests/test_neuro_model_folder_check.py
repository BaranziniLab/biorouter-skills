"""The neurophysiology model folder manifest: record once, then load only a checked private copy.

Every model file here is invented bytes; nothing is loaded or deserialized.
"""

import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[2] / "neurophysiology-analysis"
SCRIPT = SKILL / "references" / "neuropixels-analysis" / "scripts" / "model_folder_check.py"
COMMIT = "0123456789abcdef0123456789abcdef01234567"
GUIDES = [
    SKILL / "references" / "neuropixels-analysis.md",
    SKILL / "references" / "neuropixels-analysis" / "references" / "AUTOMATED_CURATION.md",
    SKILL / "references" / "neuropixels-analysis" / "references" / "standard_workflow.md",
    SKILL / "references" / "neuropixels-analysis" / "references" / "api_reference.md",
]
PYTHON_BLOCK = re.compile(r"```python\n(.*?)```", re.S)
HELPER = re.compile(r"^def staged_model\(.*?(?=^\S)", re.S | re.M)


def helper_source(guide):
    """The staged_model function a guide tells the reader to run, as written there."""

    found = []
    for block in PYTHON_BLOCK.findall(guide.read_text(encoding="utf-8")):
        found += HELPER.findall(block + "\n#end\n")
    return found


class ModelFolderCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.folder = self.root / "models" / "noise_neural"
        self.folder.mkdir(parents=True)
        (self.folder / "invented_classifier.skops").write_bytes(b"PK\x03\x04invented model bytes")
        (self.folder / "model_info.json").write_text('{"label_conversion": {"0": "noise", "1": "neural"}}\n')
        self.manifest = self.root / "curation" / "noise_neural.manifest.json"
        self.manifest.parent.mkdir()
        # Private copies go here, so a test can see that a refusal leaves none behind.
        self.private_parent = self.root / "private-tmp"
        self.private_parent.mkdir()
        self.env = dict(os.environ, TMPDIR=str(self.private_parent))
        self.digest = None

    def tearDown(self):
        self.tmp.cleanup()

    def tool(self, *args):
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(SCRIPT), *args],
            capture_output=True, text=True, cwd=self.root, env=self.env,
        )
        report = json.loads(result.stdout) if result.stdout.strip() else None
        return result.returncode, report, result.stderr

    def record(self, *extra, folder=None, manifest=None):
        code, report, err = self.tool("record", str(folder or self.folder), "--manifest", str(manifest or self.manifest), *extra)
        if code == 0:
            self.digest = report["manifest_sha256"]
        return code, report, err

    def verify(self, command, folder=None, manifest=None, digest=None):
        return self.tool(command, str(folder or self.folder), "--manifest", str(manifest or self.manifest),
                         "--manifest-sha256", digest or self.digest)

    def check(self, **kwargs):
        return self.verify("check", **kwargs)

    def stage(self, **kwargs):
        return self.verify("stage", **kwargs)

    def test_record_then_check_matches_and_returns_the_approved_types(self):
        code, report, _ = self.record("--source", "SpikeInterface/UnitRefine_noise_neural_classifier",
                                      "--revision", COMMIT, "--trusted", "numpy.dtype",
                                      "--trusted", "sklearn.pipeline.Pipeline")
        self.assertEqual((code, report["status"], report["files"]), (0, "recorded", 2))
        self.assertEqual(report["manifest_sha256"], hashlib.sha256(self.manifest.read_bytes()).hexdigest())
        saved = json.loads(self.manifest.read_text())
        self.assertEqual(saved["revision"], COMMIT)
        self.assertEqual(saved["trusted_types"], ["numpy.dtype", "sklearn.pipeline.Pipeline"])
        self.assertEqual([f["name"] for f in saved["files"]], ["invented_classifier.skops", "model_info.json"])
        self.assertTrue(all(len(f["sha256"]) == 64 for f in saved["files"]))

        code, report, _ = self.check()
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "match")
        self.assertEqual(report["model_folder"], str(self.folder))
        self.assertEqual(report["skops_files"], ["invented_classifier.skops"])
        self.assertEqual(report["trusted_types"], ["numpy.dtype", "sklearn.pipeline.Pipeline"])

    def test_check_refuses_any_change(self):
        self.assertEqual(self.record("--source", "local")[0], 0)
        model = self.folder / "invented_classifier.skops"
        original = model.read_bytes()

        model.write_bytes(original[:-1] + b"X")
        code, report, _ = self.check()
        self.assertEqual((code, report["status"]), (1, "refused"))
        self.assertIn('"invented_classifier.skops" changed', report["reason"])
        model.write_bytes(original)

        (self.folder / "extra.skops").write_bytes(b"another model")
        code, report, _ = self.check()
        self.assertEqual(code, 1)
        self.assertIn('"extra.skops" was not recorded', report["reason"])
        (self.folder / "extra.skops").unlink()

        (self.folder / "model_info.json").unlink()
        code, report, _ = self.check()
        self.assertEqual(code, 1)
        self.assertIn("no model_info.json", report["reason"])

    def test_an_edited_manifest_is_refused_by_its_pinned_digest(self):
        self.assertEqual(self.record("--source", "local", "--trusted", "numpy.dtype")[0], 0)
        # Swap the model and rewrite the manifest consistently: new hash, one more approved type.
        model = self.folder / "invented_classifier.skops"
        model.write_bytes(b"PK\x03\x04swapped model bytes")
        saved = json.loads(self.manifest.read_text())
        saved["trusted_types"] = ["builtins.eval", "numpy.dtype"]
        for entry in saved["files"]:
            if entry["name"] == model.name:
                entry["bytes"] = model.stat().st_size
                entry["sha256"] = hashlib.sha256(model.read_bytes()).hexdigest()
        self.manifest.write_text(json.dumps(saved, indent=2) + "\n")

        for command in ("check", "stage"):
            with self.subTest(command=command):
                code, report, _ = self.verify(command)
                self.assertEqual((code, report["status"]), (1, "refused"))
                self.assertIn("SHA-256 is not the one recorded", report["reason"])
                self.assertNotIn("trusted_types", report)
        self.assertEqual(list(self.private_parent.iterdir()), [])

    def test_the_manifest_digest_is_required_and_well_formed(self):
        self.assertEqual(self.record("--source", "local")[0], 0)
        for command in ("check", "stage"):
            with self.subTest(command=command):
                code, report, err = self.tool(command, str(self.folder), "--manifest", str(self.manifest))
                self.assertEqual(code, 2)
                self.assertIsNone(report)
                self.assertIn("--manifest-sha256", err)
                code, report, _ = self.verify(command, digest=self.digest.upper())
                self.assertEqual(code, 1)
                self.assertIn("64-character lowercase hex", report["reason"])

    def test_stage_loads_from_a_private_copy_of_exactly_the_checked_bytes(self):
        self.assertEqual(self.record("--source", "local", "--trusted", "numpy.dtype")[0], 0)
        code, report, _ = self.stage()
        self.assertEqual((code, report["status"]), (0, "match"))
        private = Path(report["model_folder"])
        self.assertEqual(private.parent, self.private_parent)
        self.assertNotEqual(private, self.folder)
        self.assertEqual(report["checked_folder"], str(self.folder))
        self.assertEqual(report["trusted_types"], ["numpy.dtype"])
        self.assertEqual(report["skops_files"], ["invented_classifier.skops"])
        self.assertEqual(stat.S_IMODE(private.stat().st_mode) & 0o077, 0)
        self.assertEqual(sorted(p.name for p in private.iterdir()), ["invented_classifier.skops", "model_info.json"])
        for name in ("invented_classifier.skops", "model_info.json"):
            self.assertEqual((private / name).read_bytes(), (self.folder / name).read_bytes())

        # A change to the reviewed folder after staging never reaches the copy a loader reads.
        original = (self.folder / "invented_classifier.skops").read_bytes()
        (self.folder / "invented_classifier.skops").write_bytes(b"PK\x03\x04changed after the check")
        self.assertEqual((private / "invented_classifier.skops").read_bytes(), original)

    def test_stage_refuses_a_changed_folder_and_leaves_no_copy(self):
        (self.folder / ".cache").mkdir()
        (self.folder / ".cache" / "download-metadata").write_text("ignored")
        self.assertEqual(self.record("--source", "local")[0], 0)
        code, report, _ = self.stage()
        self.assertEqual(code, 0)
        self.assertFalse((Path(report["model_folder"]) / ".cache").exists())

        (self.folder / "invented_classifier.skops").write_bytes(b"PK\x03\x04changed")
        before = set(self.private_parent.iterdir())
        code, report, _ = self.stage()
        self.assertEqual(code, 1)
        self.assertIn('"invented_classifier.skops" changed', report["reason"])
        self.assertEqual(set(self.private_parent.iterdir()), before)

    def test_folder_shape_is_enforced(self):
        (self.folder / ".cache").mkdir()
        (self.folder / ".cache" / "download-metadata").write_text("ignored")
        self.assertEqual(self.record("--source", "local")[0], 0)
        self.assertEqual(self.check()[0], 0)

        (self.folder / "nested").mkdir()
        code, report, _ = self.check()
        self.assertEqual(code, 1)
        self.assertIn("is a subfolder", report["reason"])
        (self.folder / "nested").rmdir()

        os.symlink(self.folder / "model_info.json", self.folder / "linked.json")
        code, report, _ = self.check()
        self.assertEqual(code, 1)
        self.assertIn("symbolic link", report["reason"])
        code, report, _ = self.stage()
        self.assertEqual(code, 1)
        self.assertEqual(list(self.private_parent.iterdir()), [])

    def test_record_refuses_unsafe_requests(self):
        cases = [
            (("record", "models/noise_neural", "--manifest", str(self.manifest), "--source", "local"), "absolute path"),
            (("record", str(self.folder), "--manifest", str(self.folder / "m.json"), "--source", "local"), "outside the model folder"),
            (("record", str(self.folder), "--manifest", str(self.manifest), "--source", "owner/model"), "40-character commit"),
            (("record", str(self.folder), "--manifest", str(self.manifest), "--source", "owner/model", "--revision", "main"), "40-character commit"),
            (("record", str(self.folder), "--manifest", str(self.manifest), "--source", "https://example.org/model"), "--source must be"),
            (("record", str(self.folder), "--manifest", str(self.manifest), "--source", "local", "--revision", COMMIT), "omit --revision"),
            (("record", str(self.folder), "--manifest", str(self.manifest), "--source", "local", "--trusted", "os.system; rm"), "dotted type name"),
            (("record", str(self.root / "absent"), "--manifest", str(self.manifest), "--source", "local"), "does not exist"),
        ]
        for args, reason in cases:
            with self.subTest(args=args):
                code, report, _ = self.tool(*args)
                self.assertEqual(code, 1)
                self.assertIn(reason, report["reason"])
                self.assertFalse(self.manifest.exists())

        self.assertEqual(self.record("--source", "local")[0], 0)
        before = self.manifest.read_bytes()
        code, report, _ = self.record("--source", "local")
        self.assertEqual(code, 1)
        self.assertIn("never replaced", report["reason"])
        self.assertEqual(self.manifest.read_bytes(), before)

    def test_check_refuses_a_bad_manifest(self):
        self.manifest.write_text('{"format": "something-else", "files": []}')
        digest = hashlib.sha256(self.manifest.read_bytes()).hexdigest()
        code, report, _ = self.check(digest=digest)
        self.assertEqual(code, 1)
        self.assertIn("is not a biorouter-model-folder-manifest/1 record", report["reason"])

    def test_the_guides_helper_loads_only_what_the_check_returns(self):
        """Run the staged_model function each guide prints, exactly as printed, on invented files."""

        helpers = {guide.name: helper_source(guide) for guide in GUIDES}
        for name, found in helpers.items():
            with self.subTest(guide=name):
                self.assertEqual(len(found), 1, "each guide defines staged_model once")
        texts = {found[0] for found in helpers.values()}
        self.assertEqual(len(texts), 1, "the four guides print the same staged_model")
        namespace = {"json": json, "subprocess": subprocess, "sys": sys, "Path": Path, "CHECKER": SCRIPT}
        exec(compile(texts.pop(), "staged_model", "exec"), namespace)
        staged_model = namespace["staged_model"]

        self.assertEqual(self.record("--source", "local", "--trusted", "numpy.dtype")[0], 0)
        old_tmp = os.environ.get("TMPDIR")
        os.environ["TMPDIR"] = str(self.private_parent)
        try:
            folder, trusted = staged_model(str(self.folder), str(self.manifest), self.digest)
            self.assertEqual(folder.parent, self.private_parent)
            self.assertEqual(trusted, ["numpy.dtype"])
            self.assertEqual((folder / "invented_classifier.skops").read_bytes(),
                             (self.folder / "invented_classifier.skops").read_bytes())

            # A manifest edited to approve more types is refused, even with matching file hashes.
            saved = json.loads(self.manifest.read_text())
            saved["trusted_types"].append("builtins.eval")
            self.manifest.write_text(json.dumps(saved, indent=2) + "\n")
            with self.assertRaisesRegex(RuntimeError, "SHA-256 is not the one recorded"):
                staged_model(str(self.folder), str(self.manifest), self.digest)
            with self.assertRaisesRegex(RuntimeError, "refused"):
                staged_model(str(self.folder), str(self.manifest),
                             hashlib.sha256(self.manifest.read_bytes()).hexdigest() + "0")
        finally:
            if old_tmp is None:
                os.environ.pop("TMPDIR", None)
            else:
                os.environ["TMPDIR"] = old_tmp

    def test_guides_never_trust_a_remote_model_or_the_manifest_file(self):
        for guide in GUIDES:
            text = guide.read_text(encoding="utf-8")
            with self.subTest(guide=guide.name):
                self.assertNotIn("trust_model=True,", text)
                self.assertNotIn('repo_id="', text)
                self.assertNotIn("unitrefine_label_units(", text)
                self.assertIn("model_folder_check.py", text)
                for block in PYTHON_BLOCK.findall(text):
                    if "model_based_label_units(" not in block and "load_model(" not in block:
                        continue
                    # Types come only from the check's report, never from reading the manifest.
                    self.assertIn("staged_model(", block)
                    self.assertNotIn("read_text", block)
                    self.assertNotIn("read_bytes", block)
                    self.assertEqual(block.count('["trusted_types"]'), block.count('report["trusted_types"]'))
                    calls = re.findall(r"(?:model_based_label_units|load_model)\((.*?)\)\n", block, re.S)
                    self.assertTrue(calls)
                    for call in calls:
                        self.assertIn("model_folder=folder", call.replace(" ", ""))
                        self.assertIn("trusted=trusted", call.replace(" ", ""))


if __name__ == "__main__":
    unittest.main()

"""The neurophysiology model folder manifest: record once, check before each load.

Every model file here is invented bytes; nothing is loaded or deserialized.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[2] / "neurophysiology-analysis"
SCRIPT = SKILL / "references" / "neuropixels-analysis" / "scripts" / "model_folder_check.py"
COMMIT = "0123456789abcdef0123456789abcdef01234567"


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

    def tearDown(self):
        self.tmp.cleanup()

    def tool(self, *args):
        result = subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *args],
            capture_output=True, text=True, cwd=self.root,
        )
        report = json.loads(result.stdout) if result.stdout.strip() else None
        return result.returncode, report, result.stderr

    def record(self, *extra, folder=None, manifest=None):
        return self.tool("record", str(folder or self.folder), "--manifest", str(manifest or self.manifest), *extra)

    def check(self, folder=None, manifest=None):
        return self.tool("check", str(folder or self.folder), "--manifest", str(manifest or self.manifest))

    def test_record_then_check_matches_and_returns_the_approved_types(self):
        code, report, _ = self.record("--source", "SpikeInterface/UnitRefine_noise_neural_classifier",
                                      "--revision", COMMIT, "--trusted", "numpy.dtype",
                                      "--trusted", "sklearn.pipeline.Pipeline")
        self.assertEqual((code, report["status"], report["files"]), (0, "recorded", 2))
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
        code, report, _ = self.check()
        self.assertEqual(code, 1)
        self.assertIn("is not a biorouter-model-folder-manifest/1 record", report["reason"])

    def test_guides_never_trust_a_remote_model(self):
        guides = [
            SKILL / "references" / "neuropixels-analysis.md",
            SKILL / "references" / "neuropixels-analysis" / "references" / "AUTOMATED_CURATION.md",
            SKILL / "references" / "neuropixels-analysis" / "references" / "standard_workflow.md",
            SKILL / "references" / "neuropixels-analysis" / "references" / "api_reference.md",
        ]
        for guide in guides:
            text = guide.read_text(encoding="utf-8")
            with self.subTest(guide=guide.name):
                self.assertNotIn("trust_model=True,", text)
                self.assertNotIn('repo_id="', text)
                self.assertNotIn("unitrefine_label_units(", text)
                self.assertIn("model_folder", text)
                self.assertIn("model_folder_check.py", text)


if __name__ == "__main__":
    unittest.main()

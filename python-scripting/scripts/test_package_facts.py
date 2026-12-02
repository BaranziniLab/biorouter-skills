#!/usr/bin/env python3
"""Tests for package_facts.py on invented responses. Run: python3 -I scripts/test_package_facts.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "package_facts.py")

GOOD = {
    "info": {"name": "example-lib", "version": "2.1.0", "summary": "An invented library",
             "project_urls": {"Source": "https://example.invalid/example-lib"}, "author": "A. Person"},
    "releases": {
        "1.0.0": [{"upload_time_iso_8601": "2023-01-10T08:00:00.000000Z"}],
        "2.1.0": [{"upload_time_iso_8601": "2025-06-01T09:30:00.000000Z"}],
    },
}


def run(content, *args):
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "facts.json")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(content if isinstance(content, str) else json.dumps(content))
        done = subprocess.run([sys.executable, "-I", SCRIPT, path, *args], capture_output=True, text=True)
    return done.returncode, done.stdout, done.stderr


class Facts(unittest.TestCase):
    def test_an_established_package_has_no_warnings(self):
        code, out, _ = run(GOOD, "--name", "Example_Lib", "--today", "2026-01-01")
        report = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["first_upload"], "2023-01-10")
        self.assertEqual(report["latest_upload"], "2025-06-01")
        self.assertEqual(report["releases"], 2)

    def test_a_young_package_with_no_links_is_flagged(self):
        young = {"info": {"name": "examplelib", "version": "0.0.1"}, "releases": {"0.0.1": [{"upload_time_iso_8601": "2025-12-20T00:00:00Z"}]}}
        _, out, _ = run(young, "--today", "2026-01-01")
        text = " ".join(json.loads(out)["warnings"])
        self.assertIn("under 90 days", text)
        self.assertIn("no project links", text)
        self.assertIn("one release", text)

    def test_a_different_name_is_flagged(self):
        _, out, _ = run(GOOD, "--name", "exampel-lib", "--today", "2026-01-01")
        self.assertIn("asked for 'exampel-lib'", " ".join(json.loads(out)["warnings"]))

    def test_bad_input_exits_2(self):
        for content in ("not json", "[]", "{}", json.dumps({"info": {}})):
            code, _, err = run(content)
            self.assertEqual(code, 2, content)
            self.assertTrue(err.startswith("error:"), content)

    def test_bad_date_argument_exits_2(self):
        code, _, _ = run(GOOD, "--today", "yesterday")
        self.assertEqual(code, 2)

    def test_missing_file_exits_2(self):
        done = subprocess.run([sys.executable, "-I", SCRIPT, "/nonexistent-folder/facts.json"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 2)


if __name__ == "__main__":
    unittest.main()

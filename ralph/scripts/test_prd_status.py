#!/usr/bin/env python3
"""Tests for prd_status.py on invented data. Run: python3 -I scripts/test_prd_status.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "prd_status.py")


def story(sid, priority, passes=False, blocked=None, notes=""):
    item = {"id": sid, "title": sid, "priority": priority, "passes": passes, "notes": notes}
    if blocked is not None:
        item["blocked"] = blocked
    return item


def run(stories_or_text):
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "prd.json")
        with open(path, "w", encoding="utf-8") as handle:
            if isinstance(stories_or_text, str):
                handle.write(stories_or_text)
            else:
                json.dump({"userStories": stories_or_text}, handle)
        done = subprocess.run([sys.executable, "-I", SCRIPT, path], capture_output=True, text=True)
    return done.returncode, done.stdout.strip(), done.stderr.strip()


class PrdStatus(unittest.TestCase):
    def test_picks_lowest_priority_number_that_is_open(self):
        code, out, _ = run([story("US-002", 2), story("US-001", 1, passes=True), story("US-003", 3)])
        self.assertEqual((code, out), (0, "US-002"))

    def test_skips_a_blocked_story(self):
        code, out, _ = run([story("US-001", 1, blocked=True, notes="needs a credential"), story("US-002", 2)])
        self.assertEqual((code, out), (0, "US-002"))

    def test_finished_when_all_pass(self):
        code, out, _ = run([story("US-001", 1, passes=True), story("US-002", 2, passes=True)])
        self.assertEqual((code, out), (10, "all stories pass"))

    def test_stops_when_only_blocked_stories_remain(self):
        code, out, _ = run([story("US-001", 1, passes=True), story("US-002", 2, blocked=True, notes="Blocker 3 of 3: needs a decision")])
        self.assertEqual(code, 11)
        self.assertIn("US-002", out)
        self.assertIn("needs a decision", out)

    def test_a_passing_story_that_is_also_marked_blocked_counts_as_passing(self):
        code, _, _ = run([story("US-001", 1, passes=True, blocked=True)])
        self.assertEqual(code, 10)

    def test_bad_input_exits_2(self):
        for text in ("not json", "{}", '{"userStories": []}', '{"userStories": [{"id": "A"}]}',
                     '{"userStories": [{"id": "A", "passes": "no"}]}',
                     '{"userStories": [{"id": "A", "passes": false, "blocked": "yes"}]}'):
            code, _, err = run(text)
            self.assertEqual(code, 2, text)
            self.assertTrue(err, text)

    def test_missing_file_exits_2(self):
        done = subprocess.run([sys.executable, "-I", SCRIPT, "/nonexistent-folder/prd.json"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 2)

    def test_example_file_is_ready_at_story_one(self):
        example = os.path.join(HERE, "..", "prd.json.example")
        done = subprocess.run([sys.executable, "-I", SCRIPT, example], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "US-001"))


if __name__ == "__main__":
    unittest.main()

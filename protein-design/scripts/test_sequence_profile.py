"""Tests for sequence_profile.py, run on invented sequences only.

    python3 -I scripts/test_sequence_profile.py
"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
SCRIPT = os.path.join(HERE, "sequence_profile.py")
FASTA = ">d01 invented\nMKVLAAGIVGLLNGSKTPEEDG\n>=cmd|bad\nQWERTYIPASDFGHKLCVNM\n"


def run(*args):
    return subprocess.run([sys.executable, "-I", SCRIPT, *args], capture_output=True, text=True)


class SequenceProfile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fasta = os.path.join(self.tmp.name, "in.fasta")
        with open(self.fasta, "w") as fh:
            fh.write(FASTA)

    def tearDown(self):
        self.tmp.cleanup()

    def test_self_test_passes(self):
        r = run("--self-test")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("self-test passed", r.stdout)

    def test_header_cannot_become_a_formula(self):
        r = run(self.fasta)
        self.assertEqual(r.returncode, 0, r.stderr)
        names = [line.split(",")[0] for line in r.stdout.splitlines()[1:]]
        self.assertEqual(len(names), 2)
        for n in names:
            self.assertNotIn(n[0], "=+@-")

    def test_nonstandard_residue_is_refused(self):
        r = run("--seq", "MKXL")
        self.assertEqual(r.returncode, 2)
        self.assertIn("standard amino acids", r.stderr)

    def test_out_writes_a_new_file(self):
        out = os.path.join(self.tmp.name, "profile.csv")
        r = run(self.fasta, "--out", out)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.getsize(out) > 0)

    def test_out_never_overwrites(self):
        out = os.path.join(self.tmp.name, "profile.csv")
        with open(out, "w") as fh:
            fh.write("keep me\n")
        r = run(self.fasta, "--out", out)
        self.assertEqual(r.returncode, 2)
        with open(out) as fh:
            self.assertEqual(fh.read(), "keep me\n")

    def test_out_inside_the_skill_folder_is_refused(self):
        inside = os.path.join(os.path.dirname(HERE), "should-not-exist.csv")
        r = run(self.fasta, "--out", inside)
        self.assertEqual(r.returncode, 2)
        self.assertFalse(os.path.exists(inside))

    def test_out_through_a_link_to_an_existing_file_is_refused(self):
        target = os.path.join(self.tmp.name, "precious.txt")
        with open(target, "w") as fh:
            fh.write("keep me\n")
        link = os.path.join(self.tmp.name, "link.csv")
        os.symlink(target, link)
        r = run(self.fasta, "--out", link)
        self.assertEqual(r.returncode, 2)
        with open(target) as fh:
            self.assertEqual(fh.read(), "keep me\n")


if __name__ == "__main__":
    unittest.main()

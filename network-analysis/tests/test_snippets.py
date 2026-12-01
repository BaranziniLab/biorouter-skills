"""Run every code block marked '# runs' in the references on invented data, and check file mentions.

Run:  python3 -W error -I tests/test_snippets.py
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
DOCS = [os.path.join(SKILL, "SKILL.md")] + [
    os.path.join(SKILL, "references", n) for n in sorted(os.listdir(os.path.join(SKILL, "references"))) if n.endswith(".md")
]
BLOCK = re.compile(r"```python\n(# runs\n.*?)```", re.S)


def blocks():
    for path in DOCS:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        for i, m in enumerate(BLOCK.finditer(text), start=1):
            yield os.path.relpath(path, SKILL), i, m.group(1)


class Snippets(unittest.TestCase):
    def test_there_are_runnable_blocks(self):
        self.assertGreaterEqual(len(list(blocks())), 10)

    def test_each_block_runs(self):
        for name, i, code in blocks():
            with self.subTest(file=name, block=i):
                with tempfile.TemporaryDirectory() as tmp:
                    proc = subprocess.run([sys.executable, "-I", "-c", code], cwd=tmp, capture_output=True, text=True, timeout=300)
                self.assertEqual(proc.returncode, 0, f"{name} block {i}\n{proc.stderr[-1500:]}")


class Mentions(unittest.TestCase):
    def test_mentioned_skill_files_exist(self):
        pat = re.compile(r"`((?:scripts|references|assets|tests)/[A-Za-z0-9_./-]+)`")
        for path in DOCS:
            base = os.path.dirname(path)
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            for rel in pat.findall(text):
                if "<" in rel or rel.endswith("/"):
                    continue
                target = os.path.join(SKILL, rel)
                if not os.path.exists(target):
                    self.fail(f"{os.path.relpath(path, SKILL)} mentions {rel}, which is not in the skill")

    def test_no_em_dashes(self):
        for path in DOCS:
            with open(path, encoding="utf-8") as fh:
                self.assertNotIn("—", fh.read(), path)


if __name__ == "__main__":
    unittest.main()

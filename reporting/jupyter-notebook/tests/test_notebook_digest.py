"""Tests for notebook_digest.py on an invented notebook. Run: python3 -I tests/test_notebook_digest.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import notebook_digest as d  # noqa: E402


def code(cid, source, outputs=(), count=1):
    return {"cell_type": "code", "id": cid, "source": source, "outputs": list(outputs), "execution_count": count, "metadata": {}}


def nb(cells, minor=5):
    return {"nbformat": 4, "nbformat_minor": minor, "cells": cells, "metadata": {}}


class DigestTest(unittest.TestCase):
    def test_long_output_keeps_head_and_tail(self):
        text = "HEAD" + "x" * 5000 + "TAIL"
        out = d.digest(nb([code("a1", "print()", [{"output_type": "stream", "name": "stdout", "text": text}])]), limit=100)
        self.assertIn("HEAD", out)
        self.assertIn("TAIL", out)
        self.assertIn("characters omitted", out)
        self.assertIn("truncated: yes", out)
        self.assertLess(len(out), 700)

    def test_streams_merge_and_images_are_placeholders(self):
        outputs = [{"output_type": "stream", "name": "stdout", "text": ["a\n"]},
                   {"output_type": "stream", "name": "stdout", "text": ["b\n"]},
                   {"output_type": "display_data", "data": {"image/png": "A" * 4000, "text/plain": "<Figure>"}},
                   {"output_type": "execute_result", "data": {"text/html": "<table>" + "r" * 500 + "</table>"}}]
        out = d.digest(nb([code("a1", "plot()", outputs)]))
        self.assertIn("a\nb", out)
        self.assertNotIn("AAAA", out)
        self.assertIn("image/png, about 2 KB, not shown", out)
        self.assertIn("text/html output omitted", out)

    def test_error_status_and_ansi_stripped(self):
        err = {"output_type": "error", "ename": "ValueError", "evalue": "bad", "traceback": ["\x1b[31mTraceback\x1b[0m", "ValueError: bad"]}
        out = d.digest(nb([code("e1", "1/0", [err])]))
        self.assertIn("status=error", out)
        self.assertNotIn("\x1b", out)
        self.assertIn("ValueError: bad", out)

    def test_missing_duplicate_ids_and_old_format_reported(self):
        cells = [code("same", "1"), code("same", "2"), {"cell_type": "markdown", "source": "x", "metadata": {}}]
        out = d.digest(nb(cells, minor=4))
        self.assertIn("nbformat 4.4: cells have no ids", out)
        self.assertIn("1 cell(s) have no id", out)
        self.assertIn("repeated cell ids: same", out)

    def test_single_cell_and_total_budget(self):
        cells = [code(f"c{i}", "x" * 300) for i in range(5)]
        only = d.digest(nb(cells), only="c3")
        self.assertIn("id=c3", only)
        self.assertNotIn("id=c2", only)
        small = d.digest(nb(cells), budget=400)
        self.assertIn("over the total budget", small)

    def test_not_run_status(self):
        out = d.digest(nb([code("n1", "pass", count=None)]))
        self.assertIn("status=not run", out)


if __name__ == "__main__":
    unittest.main()

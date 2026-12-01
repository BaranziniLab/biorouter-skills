"""Tests for the linear SVG text scan in semantic_checks.py."""

import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from semantic_checks import _svg_text  # noqa: E402


class SvgTextTests(unittest.TestCase):
    def test_reads_text_elements(self):
        svg = '<svg><text x="1">Hello &amp; <tspan>world</tspan></text><textPath>no</textPath><TEXT>Two</TEXT ></svg>'
        out = _svg_text(svg)
        self.assertEqual(len(out), 2)
        self.assertIn("Hello & ", out[0])
        self.assertIn("world", out[0])
        self.assertEqual(out[1], "Two")

    def test_many_unclosed_text_tags_are_fast(self):
        svg = "<svg>" + "<text>" * 200000
        start = time.time()
        self.assertEqual(_svg_text(svg), [])
        self.assertLess(time.time() - start, 2)

    def test_unclosed_after_good_element(self):
        self.assertEqual(_svg_text("<text>a</text><text>b"), ["a"])


if __name__ == "__main__":
    unittest.main()

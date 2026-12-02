# Written for Biorouter by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0.
"""Tests for cvd_palette_check.py and pdf_text_sizes.py, on invented inputs.

    python3 -I -m unittest discover -s figure-qa/scripts -p 'test_cvd_and_pdf.py'
"""

import io
import json
import sys
import tempfile
import unittest
import zlib
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cvd_palette_check as cvd  # noqa: E402
import pdf_text_sizes as pts  # noqa: E402


def run(main, argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


def make_pdf(content: bytes, flate: bool = True, extra: bytes = b"") -> bytes:
    body = zlib.compress(content) if flate else content
    filt = b"/Filter /FlateDecode " if flate else b""
    return (
        b"%PDF-1.4\n1 0 obj\n<< " + filt + b"/Length " + str(len(body)).encode() + b" >>\nstream\n"
        + body + b"\nendstream\nendobj\n" + extra + b"%%EOF\n"
    )


class CvdTests(unittest.TestCase):
    def test_red_green_fails_under_deuteranopia(self):
        code, out, _ = run(cvd.main, ["--colour", "#FF0000", "--colour", "#00AA00", "--json"])
        report = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "fail")
        self.assertTrue(any(f["condition"] == "deuteranopia" and f["level"] == "fail" for f in report["findings"]))
        self.assertGreater(report["conditions"]["normal"]["closest_pair"]["delta_e"], 100)

    def test_black_and_white_pass(self):
        code, out, _ = run(cvd.main, ["--colour", "#000000", "--colour", "#FFFFFF", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["status"], "ok")

    def test_three_digit_hex_and_named_palette(self):
        self.assertEqual(cvd.canonical(cvd.parse_hex("#f00")), "#FF0000")
        code, out, _ = run(cvd.main, ["--palette", "okabe-ito", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out)["colours"]), 8)

    def test_bad_input_exits_two(self):
        for argv in (["--colour", "red", "--colour", "#000"], ["--colour", "#000"], ["--palette", "nope"],
                     ["--colour", "#111", "--colour", "#111111"]):
            code, _, err = run(cvd.main, argv)
            self.assertEqual(code, 2, argv)
            self.assertTrue(err.startswith("error:"), argv)

    def test_simulation_leaves_grey_unchanged(self):
        grey = (0.5, 0.5, 0.5)
        for matrix in cvd.CVD_MATRICES.values():
            out = cvd.simulate(grey, matrix)
            for a, b in zip(grey, out):
                self.assertAlmostEqual(a, b, delta=0.02)


class PdfTests(unittest.TestCase):
    def audit(self, content, minimum=5.0, **kw):
        return pts.audit_pdf(make_pdf(content, **kw), minimum_pt=minimum)

    def test_plain_size_passes_and_fails(self):
        ok = self.audit(b"BT /F1 7 Tf (hello) Tj ET")
        self.assertEqual(ok["below_minimum_count"], 0)
        self.assertAlmostEqual(ok["minimum_found_pt"], 7.0)
        bad = self.audit(b"BT /F1 4 Tf (hello) Tj ET")
        self.assertEqual(bad["below_minimum_count"], 1)

    def test_text_matrix_and_cm_scale_the_size(self):
        # A 10 pt font drawn through a 0.45 text matrix is 4.5 pt, as a mathtext script is.
        scripted = self.audit(b"BT /F1 10 Tf 0.45 0 0 0.45 10 10 Tm (2) Tj ET")
        self.assertAlmostEqual(scripted["minimum_found_pt"], 4.5, places=3)
        self.assertEqual(scripted["below_minimum_count"], 1)
        scaled = self.audit(b"q 0.5 0 0 0.5 0 0 cm BT /F1 8 Tf (x) Tj ET Q")
        self.assertAlmostEqual(scaled["minimum_found_pt"], 4.0, places=3)
        restored = self.audit(b"q 0.5 0 0 0.5 0 0 cm Q BT /F1 8 Tf (x) Tj ET")
        self.assertAlmostEqual(restored["minimum_found_pt"], 8.0, places=3)

    def test_uncompressed_stream_and_spacing_note(self):
        result = self.audit(b"BT /F1 6 Tf 0.2 Tc (x) Tj ET", flate=False)
        self.assertEqual(result["below_minimum_count"], 0)
        self.assertEqual(result["spacing_note_count"], 1)

    def test_no_text_is_not_a_pass(self):
        result = self.audit(b"0 0 m 10 10 l S")
        self.assertFalse(result["auditable"])

    def test_form_xobject_is_warned(self):
        result = pts.audit_pdf(make_pdf(b"BT /F1 7 Tf (x) Tj ET", extra=b"<< /Subtype /Form >>\n"))
        self.assertTrue(any("Form XObjects" in w for w in result["warnings"]))

    def test_decompression_bomb_is_refused(self):
        bomb = zlib.compress(b"0" * (pts.MAX_STREAM_BYTES + 10))
        data = (b"%PDF-1.4\n<< /Filter /FlateDecode >>\nstream\n" + bomb + b"\nendstream\n")
        streams, warnings = pts.decoded_streams(data)
        self.assertEqual(streams, [])
        self.assertTrue(any("FlateDecode failed" in w for w in warnings))

    def test_cli_exit_codes_and_journal_minimum(self):
        with tempfile.TemporaryDirectory() as d:
            small = Path(d) / "small.pdf"
            small.write_bytes(make_pdf(b"BT /F1 5.5 Tf (x) Tj ET"))
            self.assertEqual(run(pts.main, [str(small), "--journal", "nature", "--json"])[0], 0)
            self.assertEqual(run(pts.main, [str(small), "--journal", "cell"])[0], 1)
            self.assertEqual(run(pts.main, [str(small), "--min-pt", "5"])[0], 0)
            blank = Path(d) / "blank.pdf"
            blank.write_bytes(make_pdf(b"0 0 m 1 1 l S"))
            self.assertEqual(run(pts.main, [str(blank)])[0], 3)
            junk = Path(d) / "junk.pdf"
            junk.write_bytes(b"not a pdf")
            self.assertEqual(run(pts.main, [str(junk)])[0], 2)
            self.assertEqual(run(pts.main, [str(Path(d) / "missing.pdf")])[0], 2)
            self.assertEqual(run(pts.main, [str(small), "--journal", "nowhere"])[0], 2)
            self.assertEqual(run(pts.main, [str(small), "--min-pt", "0"])[0], 2)

    def test_journal_minimums_match_the_data_file(self):
        self.assertEqual(pts.journal_minimum("nature"), 5.0)
        self.assertEqual(pts.journal_minimum("cell"), 6.0)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the pdf-pii-redaction skill for Biorouter.
"""
Tests of pdf-pii-redaction on invented PDFs only. Run them with run_tests.sh, which
builds a throwaway runtime and runs this file with that runtime's Python under an
operating-system sandbox with networking denied. The detector tests also run with
any Python 3.10 or later; the engine tests skip unless this file runs in the
runtime.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(HERE))

import detect  # noqa: E402
import make_fixtures as FX  # noqa: E402
import runtime as RT  # noqa: E402

YEAR = 2026


def kinds_and_values(text: str) -> set[tuple[str, str]]:
    return {(s.kind, s.value) for s in detect.find_spans(text, YEAR)}


def values(text: str) -> set[str]:
    return {s.value for s in detect.find_spans(text, YEAR)}


class DetectorTests(unittest.TestCase):
    """The identifier shapes the skill promises, on invented strings."""

    def assertFound(self, text: str, value: str):
        self.assertTrue(any(value in v for v in values(text)), f"{value!r} not found in {text!r}: {values(text)}")

    def test_dates_and_birth_dates(self):
        for text, value in [("DOB: 3/14/52", "3/14/52"), ("Date of birth: 1952-03-14", "1952-03-14"),
                            ("seen March 14, 2021", "March 14, 2021"), ("on 2021-03-14", "2021-03-14"),
                            ("Born 14 March 1931", "14 March 1931"), ("admitted 14/3", "14/3"),
                            ("visita 14 de marzo de 2021", "14 de marzo de 2021"), ("born 1931", "1931")]:
            self.assertFound(text, value)

    def test_record_numbers_and_ssn(self):
        for text, value in [("MRN: 00123456", "00123456"), ("Medical record number 4527832", "4527832"),
                            ("Chart # A-99812", "A-99812"), ("SSN 123 45 6789", "123 45 6789"),
                            ("SSN: 123-45-6789", "123-45-6789"), ("ref 4527832 attached", "4527832")]:
            self.assertFound(text, value)

    def test_us_telephones_without_a_plus(self):
        for text in ["(415) 555-0134", "415-555-0134", "415.555.0134", "1-415-555-0134"]:
            self.assertFound(text, "555-0134" if "-" in text else "555.0134")
        self.assertFound("Tel 555 0134", "555 0134")

    def test_zip_codes(self):
        for text, value in [("San Francisco, CA 94143", "94143"), ("ZIP: 94143", "94143"), ("94143-1234", "94143-1234")]:
            self.assertFound(text, value)

    def test_ages_over_89(self):
        for text, value in [("92 years old", "92"), ("Age: 93", "93"), ("a 95F with CHF", "95"),
                            ("nonagenarian", "nonagenarian"), ("in her late 90s", "90s")]:
            self.assertFound(text, value)

    def test_names_with_a_label_title_or_salutation(self):
        for text, value in [("Patient: Jane Roe", "Jane Roe"), ("Dr. Ann Lee", "Ann Lee"), ("Dear Ann Lee,", "Ann Lee"),
                            ("Signed: Ann Lee", "Ann Lee"), ("Mr. John Q. Public", "John Q. Public"),
                            ("Emergency contact: Bo Smith", "Bo Smith")]:
            self.assertFound(text, value)

    def test_contact_details(self):
        self.assertFound("Email: jane.roe@example.org", "jane.roe@example.org")
        self.assertFound("Address: 1200 Ocean View Street", "1200 Ocean View Street")
        self.assertFound("see https://example.org/p/7", "https://example.org/p/7")

    def test_ordinary_values_are_kept(self):
        for text in ["age 45", "glucose 5.6 mmol/L", "year 2021", "rs12345678", "BRCA1 and TP53", "Room 12",
                     "Total 1,234,567 units", "Hemoglobin 13.2 g/dL", "Discharge summary"]:
            self.assertEqual(values(text), set(), text)

    def test_a_label_never_hides_the_next_line(self):
        # On the whole page the name pattern takes "Account" from the next line; the
        # per-line pass still finds the account number.
        self.assertFound("Patient: Jane Roe\nAccount 12345", "12345")
        self.assertFound("Patient: Jane Roe\nAccount 12345", "Jane Roe")

    def test_names_end_at_a_line_break(self):
        for sp in detect.find_spans("Signed: Dr. Ann Lee\nAccount", YEAR):
            self.assertNotIn("\n", sp.value)

    def test_names_stop_before_a_label_word(self):
        names = {s.value for s in detect.find_spans("Patient: Jane Roe MRN: 4527832", YEAR) if s.kind == "name"}
        self.assertEqual(names, {"Jane Roe"})
        self.assertNotIn("MRN", detect.propagation_terms(detect.find_spans("Patient: Jane Roe MRN: 4527832", YEAR)))

    def test_listed_terms(self):
        rx = detect.term_pattern(["Wilhelmina   Zork", "", "  "])
        spans = detect.find_spans("met wilhelmina\nzork today", YEAR, rx)
        self.assertIn("listed_term", {s.kind for s in spans})
        self.assertIsNone(detect.term_pattern(["", " "]))

    def test_leak_values_match_whole_words_only(self):
        vals = detect.leak_values(detect.find_spans("Patient: Jane Roe MRN: 4527832", YEAR))
        self.assertGreater(detect.leaked_values("jane roe was seen", vals), 0)
        self.assertGreater(detect.leaked_values("Ms. Roe agreed", vals), 0)
        self.assertEqual(detect.leaked_values("ref 4527832", vals), 1)
        self.assertEqual(detect.leaked_values("janet roebuck 45278321", vals), 0)


class VendoredCopyTests(unittest.TestCase):
    """phi_patterns.py holds two blocks of phi-deidentification's safe_harbor.py, unchanged."""

    SOURCE = HERE.parent.parent / "phi-deidentification" / "scripts" / "safe_harbor.py"

    def test_blocks_equal_the_source(self):
        if not self.SOURCE.is_file():
            self.skipTest("phi-deidentification is not beside this skill")
        src = self.SOURCE.read_text(encoding="utf-8").splitlines()
        ours = (SCRIPTS / "phi_patterns.py").read_text(encoding="utf-8").splitlines()

        def source_block(start: str, end_before: str) -> list[str]:
            a = src.index(start)
            b = next(i for i in range(a + 1, len(src)) if src[i].startswith(end_before))
            lines = src[a:b]
            while lines and not lines[-1].strip():
                lines.pop()
            return lines

        def our_block(label: str) -> list[str]:
            a = ours.index(f"# BEGIN COPY phi-deidentification/scripts/safe_harbor.py: {label}")
            b = ours.index(f"# END COPY phi-deidentification/scripts/safe_harbor.py: {label}")
            return ours[a + 1:b]

        self.assertEqual(our_block("category words"),
                         source_block("# Category words: a value made only of these is a coded vocabulary, not a name.",
                                      "# Characters that join the letters of one word in these scripts"))
        self.assertEqual(our_block("patterns and dates"),
                         source_block("# ================================================================ patterns",
                                      "def locale_patterns("))


class ReviewFlagTests(unittest.TestCase):
    """The page checks behind marks_not_read and ocr_low_confidence, on drawn bitmaps."""

    DPI = 300

    @classmethod
    def setUpClass(cls):
        import redact_pdf

        cls.R = redact_pdf

    def page(self, inches: float = 3.0) -> tuple[bytearray, int, int]:
        n = int(inches * self.DPI)
        return bytearray(b"\xff" * (n * n)), n, n

    def fill(self, buf: bytearray, w: int, x_pt: float, y_pt: float, w_pt: float, h_pt: float, level: int = 0):
        k = self.DPI / 72
        x0, y0, x1, y1 = round(x_pt * k), round(y_pt * k), round((x_pt + w_pt) * k), round((y_pt + h_pt) * k)
        for y in range(y0, y1):
            buf[y * w + x0: y * w + x1] = bytes([level]) * (x1 - x0)

    def marks(self, buf, w, h, boxes=(), dpi=None):
        return self.R.unread_marks(bytes(buf), w, h, dpi or self.DPI, list(boxes))

    def test_a_shape_nothing_read_is_a_mark(self):
        buf, w, h = self.page()
        self.fill(buf, w, 36, 36, 20, 20)
        self.assertEqual(self.marks(buf, w, h), 1)

    def test_a_shape_under_read_text_is_not_a_mark(self):
        buf, w, h = self.page()
        self.fill(buf, w, 36, 36, 20, 20)
        k = self.DPI / 72
        self.assertEqual(self.marks(buf, w, h, [(round(36 * k), round(36 * k), round(56 * k), round(56 * k))]), 0)
        # A read word over part of the shape does not excuse the rest of it.
        self.assertEqual(self.marks(buf, w, h, [(round(36 * k), round(36 * k), round(44 * k), round(56 * k))]), 1)

    def test_rules_bars_thin_lines_dots_and_light_ink_are_not_marks(self):
        for x, y, ww, hh, level in [(18, 100, 150, 1, 0),     # a horizontal rule
                                    (18, 100, 150, 2.5, 0),   # a thicker rule
                                    (100, 18, 1.5, 150, 0),   # a vertical line
                                    (18, 100, 72, 20, 0),     # a filled bar an inch wide
                                    (100, 100, 3, 3, 0),      # a small bullet
                                    (36, 36, 20, 20, 200)]:   # light grey
            buf, w, h = self.page()
            self.fill(buf, w, x, y, ww, hh, level)
            self.assertEqual(self.marks(buf, w, h), 0, (x, y, ww, hh, level))

    def test_the_check_holds_at_every_allowed_resolution(self):
        for dpi in (150, 300, 400):
            self.DPI = dpi
            buf, w, h = self.page()
            self.fill(buf, w, 36, 36, 12, 12)
            self.fill(buf, w, 18, 150, 150, 1)
            self.assertEqual(self.marks(buf, w, h, dpi=dpi), 1, dpi)

    def test_low_confidence_needs_one_low_word_and_a_tenth_of_them(self):
        lc = self.R.low_confidence
        self.assertFalse(lc([]))
        self.assertFalse(lc([-1.0, 95.0]))
        self.assertTrue(lc([30.0]))  # fewer than five words still count
        self.assertTrue(lc([95.0, 30.0]))
        self.assertTrue(lc([95.0] * 9 + [30.0]))
        self.assertFalse(lc([95.0] * 19 + [30.0]))


@unittest.skipUnless(RT.in_runtime(), "the engine tests run with the runtime's Python (run_tests.sh)")
class EngineTests(unittest.TestCase):
    """The whole pipeline on invented PDFs, as the agent runs it."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="pdf-pii-test-"))
        cls.fx = cls.tmp / "fx"
        subprocess.run([sys.executable, "-I", str(HERE / "make_fixtures.py"), str(cls.fx)], check=True)
        cls.main = cls.run_engine("run", *[str(cls.fx / n) for n in ("letter.pdf", "clean.pdf", "attachment.pdf",
                                                                    "file-attachment-annotation.pdf", "not-really.pdf",
                                                                    "unlabelled.pdf")],
                                  str(cls.fx / "folder"), "--output-dir", str(cls.tmp / "out"), "--review-copy")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @staticmethod
    def run_engine(*args, python=None):
        p = subprocess.run([python or sys.executable, "-I", str(SCRIPTS / "redact_pdf.py"), *args],
                           capture_output=True, text=True, timeout=1800)
        records = [json.loads(line) for line in p.stdout.splitlines() if line.strip()]
        return p.returncode, records, p.stdout

    def file_record(self, records, pos):
        return next(r for r in records if r.get("event") == "file" and r["file"] == f"#{pos}")

    @staticmethod
    def ocr_text(pdf_path: Path) -> str:
        """The rendered pages read by Tesseract at another resolution and layout mode than
        the engine uses, lower-cased with punctuation removed."""
        import pypdfium2 as pdfium

        tess = RT.tesseract_path()
        out = []
        pdf = pdfium.PdfDocument(pdf_path.read_bytes())
        for i in range(len(pdf)):
            bm = pdf[i].render(scale=200 / 72, grayscale=True)
            w, h, st = bm.width, bm.height, bm.stride
            raw = b"".join(bytes(bm.buffer[r * st: r * st + w]) for r in range(h))
            p = subprocess.run([str(tess), "stdin", "stdout", "--tessdata-dir", str(RT.tessdata_dir()), "-l", "eng",
                                "--psm", "6", "--dpi", "200"], input=b"P5\n%d %d\n255\n" % (w, h) + raw,
                               capture_output=True, env={"OMP_THREAD_LIMIT": "1"})
            out.append(p.stdout.decode("utf-8", "replace"))
        pdf.close()
        return " ".join(re.findall(r"[a-z0-9]+", " ".join(out).lower()))

    # ------------------------------------------------------------ the sandbox and the runtime

    def test_network_is_denied_in_the_test_sandbox(self):
        if not os.environ.get("PDF_PII_TEST_SANDBOXED"):
            self.skipTest("not started by run_tests.sh")
        import redact_pdf

        self.assertFalse(redact_pdf.network_reachable())

    def test_runs_inside_the_os_sandbox(self):
        summary = self.main[1][-1]
        self.assertEqual(summary["event"], "summary")
        self.assertNotEqual(summary["os_sandbox"].split()[0], "none")

    def test_doctor_passes_in_the_runtime(self):
        code, records, _ = self.run_engine("doctor")
        self.assertEqual(code, 0, records)

    def test_another_python_is_refused(self):
        code, records, _ = self.run_engine("plan", str(self.fx / "clean.pdf"), python=sys._base_executable)
        self.assertEqual(code, 3)
        self.assertIn("not running in the skill's runtime", json.dumps(records))

    def test_a_changed_runtime_stops_the_run(self):
        rt_file = RT.runtime_json()
        saved = rt_file.read_bytes()
        try:
            data = json.loads(saved)
            data["tesseract"]["sha256"] = "0" * 64
            rt_file.write_text(json.dumps(data))
            self.assertTrue(any("Tesseract program changed" in p for p in RT.runtime_problems()))
        finally:
            rt_file.write_bytes(saved)
        import pypdfium2

        target = Path(pypdfium2.__file__).resolve().parent / "version.py"
        original = target.read_bytes()
        try:
            target.write_bytes(original + b"\n# changed\n")
            self.assertTrue(any("changed since install" in p for p in RT.runtime_problems()))
        finally:
            target.write_bytes(original)
        self.assertEqual(RT.runtime_problems(), [])

    # ------------------------------------------------------------ what a run does

    def test_statuses_and_exit_code(self):
        code, records, _ = self.main
        statuses = {r["file"]: (r["status"], r.get("reason")) for r in records if r.get("event") == "file"}
        self.assertEqual(statuses["#1"][0], "written")
        self.assertEqual(statuses["#2"][0], "written")
        self.assertEqual(statuses["#3"], ("refused", "attachments"))
        self.assertEqual(statuses["#4"], ("refused", "attachments"))
        self.assertEqual(statuses["#5"], ("refused", "not_a_pdf"))
        self.assertEqual(statuses["#6"][0], "written")
        self.assertEqual(statuses["#7"][0], "written")
        self.assertEqual(code, 4)  # refusals and a needs-review flag

    def test_printed_output_never_holds_a_value_or_a_file_name_from_a_folder(self):
        out = self.main[2].lower()
        for value in list(FX.IDENTITY.values()) + ["jane_roe_referral", "4527832", "555-0134", "94143"]:
            self.assertNotIn(value.lower(), out, value)

    def test_identifiers_are_gone_from_the_rendered_pages(self):
        letter = self.tmp / "out" / "redacted-0001.pdf"
        text = self.ocr_text(letter)
        for value in ["jane roe", "roe", "4527832", "03 14 1952", "555 0134", "1200 ocean view", "123 45 6789",
                      "jane roe example org", "ann lee", "94143", "2021 03 14", "92"]:
            self.assertNotIn(f" {value} ", f" {text} ", value)
        for word in FX.KEEP_WORDS:
            self.assertIn(word.lower(), text)

    def test_outputs_hold_one_image_a_page_and_nothing_else(self):
        import pypdfium2 as pdfium
        import pypdfium2.raw as R

        for name in ("redacted-0001.pdf", "redacted-0002.pdf", "redacted-0006.pdf", "redacted-0007.pdf"):
            path = self.tmp / "out" / name
            data = path.read_bytes()
            outside_streams = re.sub(rb"stream\n.*?\nendstream", b"", data, flags=re.S)
            for key in (b"/JavaScript", b"/JS", b"/EmbeddedFile", b"/Outlines", b"/StructTreeRoot", b"/Metadata",
                        b"/Thumb", b"/PieceInfo", b"/XFA", b"/AcroForm", b"/Annots", b"/Info", b"/URI", b"/Font",
                        b"mailto", b"Jane", b"Roe", b"Wilhelmina"):
                self.assertNotIn(key, outside_streams, (name, key))
            pdf = pdfium.PdfDocument(data)
            self.assertEqual(pdf.count_attachments(), 0)
            self.assertFalse(any(pdf.get_metadata_dict().values()))
            self.assertEqual(list(pdf.get_toc()), [])
            for i in range(len(pdf)):
                page = pdf[i]
                self.assertEqual(page.get_textpage().count_chars(), 0)
                self.assertEqual(R.FPDFPage_GetAnnotCount(page.raw), 0)
                kinds = [o.type for o in page.get_objects()]
                self.assertEqual(kinds, [R.FPDF_PAGEOBJ_IMAGE])
            pdf.close()

    def test_what_was_removed_is_counted(self):
        rec = self.file_record(self.main[1], 1)
        removed = rec["removed"]
        self.assertEqual(removed["annotations"], 1)
        self.assertEqual(removed["links"], 1)
        self.assertEqual(removed["outline_entries"], 1)
        self.assertGreaterEqual(removed["javascript_actions"], 1)
        self.assertGreaterEqual(removed["metadata_fields"], 2)
        self.assertGreater(removed["text_layer_characters"], 100)
        # Page 2 is a scanned image. Page 1 draws the note annotation's icon, a mark that
        # neither the text layer nor the OCR reads.
        self.assertEqual(rec["needs_review"], [{"flag": "images_not_checked", "pages": [2]},
                                               {"flag": "marks_not_read", "pages": [1]}])
        self.assertEqual(rec["leak_check"], {"pattern_hits": 0, "value_hits": 0, "pages": []})
        self.assertEqual(rec["pages_with_findings"], [1, 2])

    def test_files_and_folders_are_private_and_the_manifest_is_outside_the_output(self):
        out = self.tmp / "out"
        self.assertEqual(stat.S_IMODE(out.stat().st_mode), 0o700)
        names = sorted(p.name for p in out.iterdir())
        self.assertEqual(names, ["redacted-0001.pdf", "redacted-0002.pdf", "redacted-0006.pdf", "redacted-0007.pdf"])
        for p in out.iterdir():
            self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o600)
        run = Path(self.main[1][-1]["run_folder"])
        self.assertFalse(str(run).startswith(str(out)))
        manifest = run / "manifest.json"
        self.assertEqual(stat.S_IMODE(manifest.stat().st_mode), 0o600)
        m = json.loads(manifest.read_text())
        self.assertIn("Jane_Roe_referral.pdf", json.dumps(m))  # the person's map from outputs to sources
        self.assertNotIn("sha256", json.dumps(m["files"]))  # no input hash
        reviews = sorted(p.name for p in (run / "review").iterdir())
        self.assertEqual(reviews, ["review-0001.pdf", "review-0002.pdf", "review-0006.pdf", "review-0007.pdf"])

    def test_a_name_without_a_label_needs_the_persons_list(self):
        self.assertIn("wilhelmina", self.ocr_text(self.tmp / "out" / "redacted-0006.pdf"))
        terms = self.tmp / "terms.txt"
        terms.write_text("# names to remove\nWilhelmina Zork\n")
        code, records, stdout = self.run_engine("run", str(self.fx / "unlabelled.pdf"), "--output-dir",
                                                str(self.tmp / "out-terms"), "--terms", str(terms))
        self.assertEqual(code, 0, records)
        self.assertNotIn("wilhelmina", stdout.lower())
        text = self.ocr_text(self.tmp / "out-terms" / "redacted-0001.pdf")
        self.assertNotIn("wilhelmina", text)
        self.assertNotIn("zork", text)
        self.assertIn("hemoglobin", text)

    def test_a_page_whose_ink_nothing_read_is_flagged(self):
        # The invented SSN is drawn only as filled vector squares: no text layer, no image,
        # and the OCR reads none of it, so neither the detectors nor the leak check see it.
        # In #2 an invisible text layer that says something else lies over the squares.
        code, records, stdout = self.run_engine("run", str(self.fx / "vector-text.pdf"),
                                                str(self.fx / "vector-text-hidden-layer.pdf"), "--output-dir",
                                                str(self.tmp / "out-vector"))
        for pos in (1, 2):
            rec = self.file_record(records, pos)
            self.assertIn({"flag": "marks_not_read", "pages": [1]}, rec["needs_review"], rec)
        self.assertEqual(code, 4, records)  # never exit 0
        self.assertEqual(records[-1]["files_needing_review"], 2)
        for value in (FX.IDENTITY["ssn"], "123 45 6789", "123456789"):
            self.assertNotIn(value, stdout)

    def test_the_leak_check_withholds_a_page_that_still_shows_an_identifier(self):
        import argparse

        import redact_pdf

        out, run = self.tmp / "out-leak", self.tmp / "run-leak"
        args = argparse.Namespace(command="run", inputs=[str(self.fx / "letter.pdf")], output_dir=str(out),
                                  recursive=False, dpi=200, color=False, keep_names=False, max_file_mb=100,
                                  max_pages=300, max_total_pages=2000, allow_no_os_sandbox=False, terms=None,
                                  review_copy=False, run_dir=str(run))
        args._sandbox = "test"
        saved = redact_pdf.merge_boxes
        redact_pdf.merge_boxes = lambda boxes, pad, w, h: []  # burn nothing
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                code = redact_pdf.cmd_run(args)
        finally:
            redact_pdf.merge_boxes = saved
        rec = json.loads(buf.getvalue().splitlines()[0])
        self.assertEqual(code, 4)
        self.assertEqual(rec["status"], "withheld")
        self.assertGreater(rec["leak_check"]["pattern_hits"] + rec["leak_check"]["value_hits"], 0)
        self.assertEqual(list(out.iterdir()), [])
        withheld = run / "withheld" / "withheld-0001.pdf"
        self.assertEqual(stat.S_IMODE(withheld.stat().st_mode), 0o600)
        self.assertNotIn("roe", buf.getvalue().lower())

    def test_refusals_before_any_file_is_processed(self):
        busy = self.tmp / "busy"
        busy.mkdir()
        (busy / "x.txt").write_text("x")
        link = self.tmp / "link.pdf"
        link.symlink_to(self.fx / "clean.pdf")
        cases = [
            (str(self.fx / "clean.pdf"), "--output-dir", str(busy)),                       # not empty
            (str(self.fx), "--output-dir", str(self.fx / "inside")),                       # inside an input folder
            (str(self.fx / "clean.pdf"), "--output-dir", str(self.tmp / "o1"), "--dpi", "100"),
            (str(link), "--output-dir", str(self.tmp / "o2")),                              # a symbolic link
            (str(self.fx / "clean.pdf"), "--output-dir", str(self.tmp / "o3"), "--terms", str(self.tmp / "o3" / "t.txt")),
        ]
        for case in cases:
            code, records, _ = self.run_engine("run", *case)
            self.assertEqual(code, 2, (case, records))
            self.assertEqual(records[-1]["event"], "refused")

    def test_page_limits(self):
        code, records, _ = self.run_engine("run", str(self.fx / "letter.pdf"), "--output-dir", str(self.tmp / "lim1"),
                                           "--max-pages", "1")
        self.assertEqual(self.file_record(records, 1)["reason"], "too_many_pages")
        code, records, _ = self.run_engine("run", str(self.fx / "letter.pdf"), str(self.fx / "clean.pdf"),
                                           "--output-dir", str(self.tmp / "lim2"), "--max-total-pages", "2")
        self.assertEqual(self.file_record(records, 1)["status"], "written")
        self.assertEqual(self.file_record(records, 2)["reason"], "total_page_limit")

    def test_colour_output_and_source_names(self):
        code, records, stdout = self.run_engine("run", str(self.fx / "folder"), "--output-dir", str(self.tmp / "colour"),
                                                "--color", "--keep-names", "--dpi", "150")
        self.assertEqual(self.file_record(records, 1)["status"], "written")
        # The person asked for source names, so the output carries one; the printed records never do.
        self.assertNotIn("jane", stdout.lower())
        self.assertEqual(sorted(p.name for p in (self.tmp / "colour").iterdir()), ["Jane_Roe_referral-redacted.pdf"])
        data = (self.tmp / "colour" / "Jane_Roe_referral-redacted.pdf").read_bytes()
        self.assertIn(b"/DeviceRGB", data)
        self.assertNotIn("4527832", self.ocr_text(self.tmp / "colour" / "Jane_Roe_referral-redacted.pdf"))

    # ------------------------------------------------------------ output names and leftovers

    def _sources(self, label: str, *rel_paths: str) -> Path:
        """A folder of invented sources: a copy of clean.pdf at each relative path."""
        base = self.tmp / label
        for rel in rel_paths:
            p = base / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.fx / "clean.pdf", p)
        return base

    def _run_args(self, inputs: list[str], out: Path, run: Path, **changes):
        import argparse

        args = argparse.Namespace(command="run", inputs=inputs, output_dir=str(out), recursive=False, dpi=150,
                                  color=False, keep_names=False, max_file_mb=100, max_pages=300,
                                  max_total_pages=2000, allow_no_os_sandbox=False, terms=None, review_copy=True,
                                  run_dir=str(run))
        for key, value in changes.items():
            setattr(args, key, value)
        args._sandbox = "test"
        args._pages_left = args.max_total_pages
        return args

    def test_kept_names_that_would_collide_are_refused_before_anything_is_written(self):
        b = self._sources("collide", "ca/x.pdf", "cb/x.pdf", "cc/X.pdf", "fa/sub/y.pdf", "fb/sub/y.pdf",
                          "ff/a.pdf", "ff/a-redacted.pdf/b.pdf")
        cases = [
            [str(b / "ca" / "x.pdf"), str(b / "cb" / "x.pdf")],  # one file name in two folders
            [str(b / "ca" / "x.pdf"), str(b / "cc" / "X.pdf")],  # names that differ only in letter case
            [str(b / "fa"), str(b / "fb"), "--recursive"],       # one relative path in two input folders
            [str(b / "ff"), "--recursive"],                      # an output that takes the name of a folder of outputs
        ]
        runs = RT.runs_dir()
        runs_before = sorted(runs.iterdir()) if runs.is_dir() else []
        for i, case in enumerate(cases):
            out = self.tmp / f"collide-out-{i}"
            for command in ("plan", "run"):
                code, records, stdout = self.run_engine(command, *case, "--output-dir", str(out), "--keep-names")
                self.assertEqual(code, 2, (command, case, records))
                self.assertEqual([r["event"] for r in records], ["refused"], (command, case))
                self.assertEqual(len(re.findall(r"#\d+", records[-1]["reason"])), 2, records)
                self.assertNotIn(".pdf", stdout.lower())  # positions only, never a source's name
                self.assertFalse(out.exists(), (command, case))
        self.assertEqual(sorted(runs.iterdir()) if runs.is_dir() else [], runs_before)  # no run folder either
        # Positional names never collide.
        code, records, _ = self.run_engine("plan", *cases[0], "--output-dir", str(self.tmp / "collide-plan"))
        self.assertEqual(code, 0, records)

    def test_kept_names_in_subfolders_are_placed_in_private_folders(self):
        b = self._sources("nested", "sub/p.pdf", "sub/q.pdf")
        out = self.tmp / "nested-out"
        code, records, _ = self.run_engine("run", str(b), "--recursive", "--keep-names", "--dpi", "150",
                                           "--output-dir", str(out))
        self.assertEqual(code, 0, records)
        self.assertEqual(sorted(p.relative_to(out).as_posix() for p in out.rglob("*")),
                         ["sub", "sub/p-redacted.pdf", "sub/q-redacted.pdf"])
        self.assertEqual(stat.S_IMODE((out / "sub").stat().st_mode), 0o700)

    def test_a_withheld_file_creates_no_folder_in_the_output(self):
        import redact_pdf

        b = self.tmp / "withheld-src"
        (b / "Jane_Roe").mkdir(parents=True)
        shutil.copyfile(self.fx / "letter.pdf", b / "Jane_Roe" / "letter.pdf")
        out, run = self.tmp / "withheld-out", self.tmp / "withheld-run"
        args = self._run_args([str(b)], out, run, recursive=True, keep_names=True)
        saved = redact_pdf.merge_boxes
        redact_pdf.merge_boxes = lambda boxes, pad, w, h: []  # burn nothing
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                code = redact_pdf.cmd_run(args)
        finally:
            redact_pdf.merge_boxes = saved
        rec = json.loads(buf.getvalue().splitlines()[0])
        self.assertEqual((code, rec["status"]), (4, "withheld"))
        self.assertEqual(rec["review_copy_in_run_folder"], "review/review-0001.pdf")  # reported, not left unsaid
        self.assertEqual(list(out.iterdir()), [])  # neither the file nor a folder named after its source
        self.assertNotIn("jane", buf.getvalue().lower())

    def test_a_file_that_fails_at_its_last_step_leaves_nothing_behind(self):
        import redact_pdf

        # The output name is already taken when the file is about to be placed.
        out, run = self.tmp / "last-taken-out", self.tmp / "last-taken-run"
        out.mkdir(mode=0o700)
        run.mkdir(mode=0o700)
        (out / "redacted-0001.pdf").write_bytes(b"not ours")
        args = self._run_args([str(self.fx / "clean.pdf")], out, run)
        with self.assertRaises(FileExistsError):
            redact_pdf.process_file(1, self.fx / "clean.pdf", self.fx, args, out, run, None, YEAR)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["redacted-0001.pdf"])
        self.assertEqual((out / "redacted-0001.pdf").read_bytes(), b"not ours")
        self.assertEqual([p for p in run.rglob("*") if p.is_file()], [])  # no review copy either

        # The rename fails after the name was claimed: the claim goes too.
        out, run = self.tmp / "last-rename-out", self.tmp / "last-rename-run"
        args = self._run_args([str(self.fx / "clean.pdf")], out, run)

        def failing_replace(*_a, **_k):
            raise OSError("simulated")

        saved = os.replace
        os.replace = failing_replace
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                code = redact_pdf.cmd_run(args)
        finally:
            os.replace = saved
        rec = json.loads(buf.getvalue().splitlines()[0])
        self.assertEqual((code, rec["status"], rec["error"]), (5, "error", "OSError"))
        self.assertEqual(list(out.iterdir()), [])
        self.assertEqual(sorted(p.relative_to(run).as_posix() for p in run.rglob("*") if p.is_file()),
                         ["manifest.json"])

    def test_plan_reads_surfaces_without_writing(self):
        code, records, _ = self.run_engine("plan", str(self.fx / "letter.pdf"), str(self.fx / "attachment.pdf"),
                                           "--output-dir", str(self.tmp / "plan-out"))
        self.assertFalse((self.tmp / "plan-out").exists())
        letter = self.file_record([dict(r, event="file") for r in records if r.get("event") == "plan"], 1)
        self.assertEqual(letter["pages_with_images"], [2])
        self.assertEqual(self.file_record([dict(r, event="file") for r in records if r.get("event") == "plan"], 2)["would_refuse"],
                         "attachments")

    # ------------------------------------------------------------ errors print a type name only

    def test_plan_reports_an_unreadable_file_in_a_folder_by_position_only(self):
        base = self.tmp / "plan-unreadable"
        base.mkdir()
        secret = base / "Jane Roe secret.pdf"  # sorts first, so it is #1
        shutil.copyfile(self.fx / "clean.pdf", secret)
        shutil.copyfile(self.fx / "clean.pdf", base / "a.pdf")
        secret.chmod(0)
        try:
            if os.access(secret, os.R_OK):
                self.skipTest("this account can read a file with no permissions")
            p = subprocess.run([sys.executable, "-I", str(SCRIPTS / "redact_pdf.py"), "plan", str(base)],
                               capture_output=True, text=True, timeout=600)
        finally:
            secret.chmod(0o600)
        printed = (p.stdout + p.stderr).lower()
        self.assertNotIn("jane", printed)
        self.assertNotIn("secret", printed)
        self.assertNotIn("traceback", printed)
        records = [json.loads(line) for line in p.stdout.splitlines() if line.strip()]
        plans = {r["file"]: r for r in records if r.get("event") == "plan"}
        self.assertEqual(plans["#1"], {"event": "plan", "file": "#1", "would_refuse": "error", "error": "PermissionError"})
        self.assertNotIn("would_refuse", plans["#2"])  # the next file is still planned
        self.assertEqual((records[-1]["event"], records[-1]["would_refuse"], p.returncode), ("plan_summary", 1, 4))

    def test_plan_reports_any_error_while_reading_a_file_by_its_type_only(self):
        import redact_pdf

        args = self._run_args([str(self.fx / "letter.pdf"), str(self.fx / "clean.pdf")], self.tmp / "plan-err-out",
                              self.tmp / "plan-err-run", command="plan")
        real, calls = redact_pdf.inventory, []

        def failing_once(pdf):
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError("Patient: Jane Roe MRN: 4527832")  # a message that carries document text
            return real(pdf)

        redact_pdf.inventory = failing_once
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = redact_pdf.cmd_plan(args)
        finally:
            redact_pdf.inventory = real
        printed = (out.getvalue() + err.getvalue()).lower()
        self.assertNotIn("jane", printed)
        self.assertNotIn("4527832", printed)
        records = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual(records[0], {"event": "plan", "file": "#1", "would_refuse": "error", "error": "RuntimeError"})
        self.assertEqual((records[1]["file"], records[1].get("would_refuse"), records[1]["pages"]), ("#2", None, 1))
        self.assertEqual((records[-1]["would_refuse"], records[-1]["pages"], code), (1, 1, 4))
        self.assertFalse((self.tmp / "plan-err-out").exists())

    def test_an_unexpected_error_outside_a_file_prints_its_type_only(self):
        import redact_pdf

        def failing_collect(*_a, **_k):
            raise PermissionError(13, "Permission denied", str(self.tmp / "in" / "Jane Roe secret.pdf"))

        saved = redact_pdf.collect_inputs
        redact_pdf.collect_inputs = failing_collect
        try:
            for command in (["plan", str(self.tmp / "in")],
                            ["run", str(self.tmp / "in"), "--output-dir", str(self.tmp / "unexpected-out")]):
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    code = redact_pdf.main([*command, "--allow-no-os-sandbox"])
                self.assertEqual(code, 5, command)
                self.assertEqual([json.loads(line) for line in out.getvalue().splitlines()],
                                 [{"event": "error", "error": "PermissionError"}], command)
                self.assertEqual(err.getvalue(), "", command)
        finally:
            redact_pdf.collect_inputs = saved
        self.assertFalse((self.tmp / "unexpected-out").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)

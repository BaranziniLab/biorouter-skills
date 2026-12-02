# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the clinical-text-deidentification skill for Biorouter.
"""
Tests for clinical-text-deidentification. Every note, name, number and address in them is
invented. Run them with tests/run_tests.sh, which denies networking to the whole process;
run directly, the tests that need the sandbox are skipped.

  sh tests/run_tests.sh
"""

from __future__ import annotations

import io
import os
import socket
import json
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))

import deid_text as E  # noqa: E402
import rehydrate as R  # noqa: E402
import synth  # noqa: E402
import text_detect as D  # noqa: E402

YEAR = 2026
SANDBOXED = os.environ.get("CTD_TEST_SANDBOXED") == "1"

NOTE = """Patient: Maria Quillfeather
DOB: 03/14/1961   MRN: 4829174
Phone: (415) 555-0123   Email: maria.q@example.org
Address: 1200 Oak Street, Oakland, CA 94143
Her husband Hartnoll Vesk came with her. Dr. Lee saw her on 14 March 2021.
She is a 93-year-old woman. Quillfeather agrees with the plan. SSN 123-45-6789.
Continue lisinopril 10 mg. Parkinson disease is stable.
"""
VALUES = ["Maria Quillfeather", "Quillfeather", "03/14/1961", "4829174", "(415) 555-0123", "maria.q@example.org",
          "1200 Oak Street", "94143", "Hartnoll Vesk", "123-45-6789", "93-year-old"]


def run_main(module, argv: list[str]) -> tuple[int, list[dict], str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = module.main(argv)
    rows = [json.loads(line) for line in buf.getvalue().splitlines() if line.strip()]
    return rc, rows, buf.getvalue()


def covered(text: str, spans, value: str) -> bool:
    i = text.index(value)
    return E.cover((i, i + len(value)), spans)


class Workspace:
    """A private folder tree in a throwaway place outside any git work tree."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ctd-test-")
        self.root = Path(os.path.realpath(self.tmp.name))
        os.chmod(self.root, 0o700)
        self.workdir = self.folder("cwd")

    def folder(self, name: str) -> Path:
        p = self.root / name
        p.mkdir(mode=0o700)
        return p

    def file(self, folder: Path, name: str, text: str) -> Path:
        p = folder / name
        p.write_text(text, encoding="utf-8")
        return p

    def close(self):
        self.tmp.cleanup()


class AnonCase(unittest.TestCase):
    def setUp(self):
        self.ws = Workspace()
        self.addCleanup(self.ws.close)
        self.inp = self.ws.folder("in")
        self.out = self.ws.root / "out"
        self.key = self.ws.folder("key")
        self.review = self.ws.folder("review")

    def anon(self, *extra, files=None, key=True, review=False, out=None):
        args = ["anon", *(files or [str(self.inp)]), "--output-dir", str(out or self.out), "--reference-year", str(YEAR),
                "--allow-no-os-sandbox"]
        if key:
            args += ["--key-dir", str(self.key)]
        if review:
            args += ["--review-dir", str(self.review)]
        return run_main(E, args + list(extra))


class LayerTests(unittest.TestCase):
    def test_every_layer_passes_its_own_test(self):
        status = D.selftest(YEAR)
        self.assertEqual(set(status), {name for name, *_ in D.LAYERS})
        self.assertEqual(len(D.LAYERS), 5)

    def test_a_layer_that_raises_stops_the_run(self):
        def boom(chunk, ctx):
            raise RuntimeError("secret value in message")

        layers = (D.LAYERS[0], ("labelled", boom, D.LAYERS[1][2], D.LAYERS[1][3])) + D.LAYERS[2:]
        with mock.patch.object(D, "LAYERS", layers):
            with self.assertRaises(D.LayerFailure) as cm:
                D.detect(NOTE, YEAR)
        self.assertNotIn("secret", str(cm.exception))

    def test_a_layer_that_finds_nothing_in_its_own_text_stops_the_run(self):
        layers = D.LAYERS[:3] + (("gazetteer", lambda chunk, ctx: [], D.LAYERS[3][2], D.LAYERS[3][3]),) + D.LAYERS[4:]
        with mock.patch.object(D, "LAYERS", layers):
            with self.assertRaises(D.LayerFailure):
                D.detect(NOTE, YEAR)

    def test_an_empty_name_list_stops_the_run(self):
        with mock.patch.object(D.N, "FIRST", frozenset()), mock.patch.object(D.N, "LAST", frozenset()):
            with self.assertRaises(D.LayerFailure):
                D.detect(NOTE, YEAR)

    def test_a_failed_layer_writes_nothing(self):
        ws = Workspace()
        self.addCleanup(ws.close)
        inp, out = ws.folder("in"), ws.root / "out"
        ws.file(inp, "a.txt", NOTE)
        layers = D.LAYERS[:1] + (("labelled", lambda c, x: [], D.LAYERS[1][2], D.LAYERS[1][3]),) + D.LAYERS[2:]
        with mock.patch.object(D, "LAYERS", layers):
            rc, rows, _ = run_main(E, ["anon", str(inp), "--output-dir", str(out), "--allow-no-os-sandbox"])
        self.assertEqual(rc, E.EXIT_FAILED)
        self.assertEqual(rows[-1]["event"], "failed")
        self.assertEqual(rows[-1]["written"], 0)
        self.assertEqual(list(out.iterdir()), [])

    def test_no_option_turns_a_layer_off(self):
        text = E.parser().format_help() + " ".join(a.dest for s in E.parser()._subparsers._group_actions[0].choices.values()
                                                   for a in s._actions)
        self.assertNotIn("layers", text)
        self.assertNotIn("model", text.lower().replace("measure", ""))

    def test_there_is_no_model_layer_and_no_network_library(self):
        for f in SCRIPTS.glob("*.py"):
            src = f.read_text(encoding="utf-8")
            for banned in ("import urllib", "import http", "import requests", "import ssl", "import ftplib",
                           "import smtplib", "import ollama", "import openai", "import spacy", "import presidio"):
                self.assertNotIn(banned, src, f.name)


class DetectionTests(unittest.TestCase):
    def setUp(self):
        self.spans, _, _ = D.detect(NOTE, YEAR)

    def test_the_identifiers_of_the_note_are_found(self):
        for v in VALUES:
            self.assertTrue(covered(NOTE, self.spans, v), v)

    def test_clinical_words_are_left_alone(self):
        for v in ("Parkinson", "lisinopril", "Continue"):
            self.assertFalse(any(sp.start <= NOTE.index(v) < sp.end for sp in self.spans), v)

    def test_cued_names_the_lists_do_not_hold(self):
        t = "Patient: Zorvath Quillandt. Her sister Velmira Tovash agreed. Seen by Dr. Gwenhollow. Mr. Brelquist left."
        spans, _, _ = D.detect(t, YEAR)
        for v in ("Zorvath Quillandt", "Velmira Tovash", "Gwenhollow", "Brelquist"):
            self.assertTrue(covered(t, spans, v), v)

    def test_a_bare_name_the_lists_do_not_hold_is_missed_and_the_terms_file_finds_it(self):
        t = "Velmira called again about the forms."
        spans, _, _ = D.detect(t, YEAR)
        self.assertFalse(covered(t, spans, "Velmira"))
        spans, _, _ = D.detect(t, YEAR, D.term_pattern(["Velmira"]))
        self.assertTrue(covered(t, spans, "Velmira"))

    def test_the_same_value_elsewhere_is_found(self):
        t = "Patient: Zorvath Quillandt.\nLater note: Quillandt was cheerful. QUILLANDT signed."
        spans, _, _ = D.detect(t, YEAR)
        self.assertEqual(sum(1 for s in spans if "uillandt" in s.value.lower() or "UILLANDT" in s.value), 3)

    def test_spans_do_not_overlap_and_lie_in_the_text(self):
        last = 0
        for sp in self.spans:
            self.assertGreaterEqual(sp.start, last)
            self.assertEqual(NOTE[sp.start:sp.end], sp.value)
            last = sp.end

    def test_ages_over_89_and_dates(self):
        t = "He is 94 years old and was seen 2021-06-02 and on June 2nd, 2021."
        spans, _, _ = D.detect(t, YEAR)
        self.assertTrue(covered(t, spans, "94 years old"))
        self.assertTrue(covered(t, spans, "2021-06-02"))

    def test_a_two_digit_year_date(self):
        t = "Return visit on 3/16/14."
        spans, _, _ = D.detect(t, YEAR)
        self.assertTrue(covered(t, spans, "3/16/14"))


class OffsetTests(unittest.TestCase):
    def test_invisible_characters_inside_a_name_do_not_hide_it(self):
        t = "Patient: Ma​ria Quill­feather was seen."
        spans, _, info = D.detect(t, YEAR)
        self.assertTrue(covered(t, spans, "Ma​ria Quill­feather"))
        self.assertEqual(info["invisible"], 2)

    def test_fullwidth_digits_and_no_break_spaces(self):
        t = "Call ４１５-555-0123 or MRN 4829174 today."
        spans, _, _ = D.detect(t, YEAR)
        self.assertTrue(covered(t, spans, "４１５-555-0123"))
        self.assertTrue(covered(t, spans, "4829174"))

    def test_a_character_whose_lowercase_is_longer_does_not_shift_later_spans(self):
        t = "İstanbul notes. Patient: Zorvath Quillandt. Phone 415-555-0123."
        spans, _, _ = D.detect(t, YEAR)
        for v in ("Zorvath Quillandt", "415-555-0123"):
            self.assertTrue(covered(t, spans, v), v)
        for sp in spans:
            self.assertEqual(t[sp.start:sp.end], sp.value)

    def test_removing_the_spans_leaves_the_rest_of_the_text_untouched(self):
        spans, _, _ = D.detect(NOTE, YEAR)
        rest = "".join(NOTE[a:b] for a, b in zip([0] + [s.end for s in spans], [s.start for s in spans] + [len(NOTE)]))
        for sp in spans:
            self.assertNotIn(sp.value, rest.replace("Quillfeather", "") if len(sp.value) < 4 else rest)

    def test_every_character_is_read_in_long_text(self):
        filler = "Continue lisinopril and review the plan with the clinic. " * 40
        parts = [filler for _ in range(40)]  # about 90,000 characters in one line
        parts[17] += " Patient: Zorvath Quillandt. "
        parts[31] += " Her husband Hartnoll Vesk called 415-555-0123. "
        text = "".join(parts)
        self.assertGreater(len(text), 3 * D.WINDOW)
        wins = D.windows(text)
        self.assertTrue(all(wins[i][0] + len(wins[i][1]) >= wins[i + 1][0] for i in range(len(wins) - 1)))
        self.assertEqual(wins[-1][0] + len(wins[-1][1]), len(text))
        spans, _, info = D.detect(text, YEAR)
        self.assertGreater(info["windows"], 3)
        for v in ("Zorvath Quillandt", "Hartnoll Vesk", "415-555-0123"):
            self.assertTrue(covered(text, spans, v), v)

    def test_a_value_across_a_window_cut_is_found(self):
        base = "x " * (D.WINDOW // 2 - 8)
        for pad in range(0, 40, 7):
            text = ("y" * pad) + base + "Patient: Zorvath Quillandt called 415-555-0123 " + "z " * 200
            spans, _, _ = D.detect(text, YEAR)
            self.assertTrue(covered(text, spans, "415-555-0123"), pad)


class PlaceholderCopyTests(AnonCase):
    def test_a_run_writes_a_copy_a_key_and_a_review_page(self):
        self.ws.file(self.inp, "a.txt", NOTE)
        rc, rows, raw = self.anon(review=True)
        self.assertIn(rc, (E.EXIT_OK, E.EXIT_REVIEW))
        doc = rows[-1]["documents"][0]
        copy = (self.out / doc["output"]).read_text(encoding="utf-8")
        for v in ("Maria", "4829174", "03/14/1961", "123-45-6789", "maria.q@example.org"):
            self.assertNotIn(v, copy)
        self.assertRegex(copy, E.PLACEHOLDER_RX)
        key = json.loads((self.key / doc["key"]).read_text(encoding="utf-8"))
        self.assertEqual(key["format"], E.KEY_FORMAT)
        self.assertEqual(key["doc_tag"], doc["doc_tag"])
        self.assertTrue((self.review / doc["review"]).is_file())

    def test_the_run_prints_counts_and_never_a_value_or_a_path(self):
        f = self.ws.file(self.inp, "Maria_Quillfeather_visit.txt", NOTE)
        rc, rows, raw = self.anon(review=True)
        for v in VALUES + ["Maria_Quillfeather", str(self.inp), f.name, "Quillfeather"]:
            self.assertNotIn(v, raw, v)
        self.assertIn("Not certified", raw)
        for word in ("GREEN", " safe ", "anonymous"):
            self.assertNotIn(word, raw)

    def test_outputs_are_private_and_never_overwrite(self):
        self.ws.file(self.inp, "a.txt", NOTE)
        rc, rows, _ = self.anon(review=True)
        doc = rows[-1]["documents"][0]
        for folder, name in ((self.out, doc["output"]), (self.key, doc["key"]), (self.review, doc["review"])):
            mode = stat.S_IMODE((folder / name).stat().st_mode)
            self.assertEqual(mode, 0o600, name)
        self.assertEqual(stat.S_IMODE(self.out.stat().st_mode), 0o700)
        with self.assertRaises(FileExistsError):
            E._create(self.out / doc["output"], b"x")

    def test_a_planted_link_at_an_output_name_is_not_followed(self):
        target = self.ws.root / "victim.txt"
        target.write_text("keep", encoding="utf-8")
        link = self.ws.folder("links") / "planted.txt"
        os.symlink(target, link)
        with self.assertRaises(OSError):
            E._create(link, b"overwritten")
        self.assertEqual(target.read_text(encoding="utf-8"), "keep")

    def test_the_same_value_gets_the_same_placeholder_and_different_values_differ(self):
        t = "Patient: Zorvath Quillandt.\nZorvath Quillandt again. Her husband Hartnoll Vesk."
        spans, _, _ = D.detect(t, YEAR)
        copy, entries, by_type = E.build_copy(t, spans, "abcdef")
        names = [e for e in entries if e["type"] == "PERSON"]
        self.assertEqual(len({e["placeholder"] for e in names}), len(names))
        self.assertEqual(copy.count(names[0]["placeholder"]), 2)

    def test_no_key_without_a_key_dir(self):
        self.ws.file(self.inp, "a.txt", NOTE)
        rc, rows, _ = self.anon(key=False)
        self.assertFalse(rows[-1]["key_written"])
        self.assertFalse(rows[-1]["restore_possible"])
        self.assertEqual(list(self.key.iterdir()), [])

    def test_the_erasure_check_stops_a_copy_that_still_holds_a_value(self):
        self.assertEqual(E.erasure_check("none here", [{"original": "Quillandt"}]), 0)
        self.assertEqual(E.erasure_check("Mr Quillandt is here", [{"original": "Quillandt"}]), 1)

    def test_a_file_with_no_person_found_is_flagged(self):
        self.ws.file(self.inp, "a.txt", "Continue lisinopril and review the plan with the clinic. " * 10)
        rc, rows, _ = self.anon()
        self.assertEqual(rc, E.EXIT_REVIEW)
        self.assertIn("no_person_found", rows[-1]["documents"][0]["flags"])

    def test_invisible_characters_are_flagged(self):
        self.ws.file(self.inp, "a.txt", NOTE + "z​z")
        rc, rows, _ = self.anon()
        self.assertIn("invisible_characters_kept", rows[-1]["documents"][0]["flags"])

    def test_plan_writes_nothing_and_counts_by_type(self):
        self.ws.file(self.inp, "a.txt", NOTE)
        rc, rows, raw = run_main(E, ["plan", str(self.inp), "--reference-year", str(YEAR), "--allow-no-os-sandbox"])
        self.assertEqual(rc, E.EXIT_OK)
        self.assertGreater(rows[-1]["found_by_type"]["PERSON"], 0)
        self.assertIn("coarse screen", raw)
        for v in VALUES:
            self.assertNotIn(v, raw)
        self.assertFalse(self.out.exists())

    def test_the_terms_file_is_used_and_never_printed(self):
        self.ws.file(self.inp, "a.txt", "Velmira called again.\n" + NOTE)
        terms = self.ws.file(self.ws.folder("t"), "me.terms.txt", "Velmira\n")
        rc, rows, raw = self.anon("--terms", str(terms))
        copy = (self.out / rows[-1]["documents"][0]["output"]).read_text(encoding="utf-8")
        self.assertNotIn("Velmira", copy)
        self.assertNotIn("Velmira", raw)


class RefusalTests(AnonCase):
    def refused(self, rc, rows, _raw=None, why=None):
        self.assertEqual(rc, E.EXIT_REFUSED, rows)
        self.assertEqual(rows[-1]["event"], "refused")
        if why:
            self.assertIn(why, rows[-1]["reason"])

    def test_an_input_that_is_a_key_a_copy_or_holds_a_placeholder(self):
        self.ws.file(self.inp, "a.txt", NOTE)
        rc, rows, _ = self.anon(review=True)
        doc = rows[-1]["documents"][0]
        for path in (self.key / doc["key"], self.out / doc["output"]):
            rc2, rows2, _ = run_main(E, ["plan", str(path), "--allow-no-os-sandbox"])
            self.refused(rc2, rows2)
        renamed = self.ws.file(self.ws.folder("r"), "plain.txt", (self.out / doc["output"]).read_text(encoding="utf-8"))
        rc3, rows3, _ = run_main(E, ["plan", str(renamed), "--allow-no-os-sandbox"])
        self.refused(rc3, rows3, "placeholder")
        keyjson = self.ws.file(self.ws.folder("k2"), "plain.txt", (self.key / doc["key"]).read_text(encoding="utf-8"))
        rc4, rows4, _ = run_main(E, ["plan", str(keyjson), "--allow-no-os-sandbox"])
        self.refused(rc4, rows4)

    def test_a_link_a_binary_file_and_text_that_is_not_utf8(self):
        real = self.ws.file(self.inp, "a.txt", NOTE)
        link = self.ws.root / "link.txt"
        os.symlink(real, link)
        self.refused(*run_main(E, ["plan", str(link), "--allow-no-os-sandbox"]))
        bad = self.ws.folder("bad")
        (bad / "b.txt").write_bytes(b"abc\x00def")
        self.refused(*run_main(E, ["plan", str(bad), "--allow-no-os-sandbox"]), why="NUL")
        (bad / "b.txt").write_bytes("caf\xe9".encode("latin-1"))
        self.refused(*run_main(E, ["plan", str(bad), "--allow-no-os-sandbox"]), why="UTF-8")

    def test_a_file_over_the_limit_is_refused_not_cut(self):
        self.ws.file(self.inp, "a.txt", "x " * 3000)
        self.refused(*run_main(E, ["plan", str(self.inp), "--max-kb", "1", "--allow-no-os-sandbox"]), why="nothing is cut")

    def test_a_key_folder_in_the_output_folder_or_synced_storage(self):
        self.ws.file(self.inp, "a.txt", NOTE)
        self.out.mkdir(mode=0o700)
        inside = self.out / "keys"
        inside.mkdir(mode=0o700)
        rc, rows, _ = run_main(E, ["anon", str(self.inp), "--output-dir", str(self.out), "--key-dir", str(inside),
                                   "--allow-no-os-sandbox"])
        self.refused(rc, rows, "apart")
        dropbox = self.ws.folder("Dropbox")
        rc, rows, _ = run_main(E, ["anon", str(self.inp), "--output-dir", str(self.out), "--key-dir", str(dropbox),
                                   "--allow-no-os-sandbox"])
        self.refused(rc, rows, "synced")
        rc, rows, _ = run_main(E, ["anon", str(self.inp), "--output-dir", str(self.out), "--review-dir", str(dropbox),
                                   "--allow-no-os-sandbox"])
        self.refused(rc, rows, "synced")

    def test_macos_desktop_and_documents_count_as_synced(self):
        home = Path(os.path.realpath(os.path.expanduser("~")))
        with mock.patch.object(sys, "platform", "darwin"):
            self.assertIsNotNone(E.synced_location(home / "Desktop" / "x"))
            self.assertIsNotNone(E.synced_location(home / "Documents"))
            self.assertIsNotNone(E.synced_location(Path("/Users/a/Library/CloudStorage/Box-Box/x")))
            self.assertIsNotNone(E.synced_location(Path("/Users/a/Box/x")))
            self.assertIsNone(E.synced_location(Path("/var/data/work")))

    def test_a_key_folder_that_is_a_link_or_can_be_written_by_others(self):
        self.ws.file(self.inp, "a.txt", NOTE)
        link = self.ws.root / "keylink"
        os.symlink(self.key, link)
        rc, rows, _ = run_main(E, ["anon", str(self.inp), "--output-dir", str(self.out), "--key-dir", str(link),
                                   "--allow-no-os-sandbox"])
        self.refused(rc, rows, "link")
        os.chmod(self.key, 0o770)
        rc, rows, _ = run_main(E, ["anon", str(self.inp), "--output-dir", str(self.ws.root / "o2"), "--key-dir", str(self.key),
                                   "--allow-no-os-sandbox"])
        self.refused(rc, rows, "written by others")

    def test_the_output_folder_may_not_be_an_input_folder(self):
        self.ws.file(self.inp, "a.txt", NOTE)
        rc, rows, _ = run_main(E, ["anon", str(self.inp), "--output-dir", str(self.inp), "--allow-no-os-sandbox"])
        self.refused(rc, rows)

    def test_a_short_term_is_refused(self):
        self.ws.file(self.inp, "a.txt", NOTE)
        terms = self.ws.file(self.ws.folder("t"), "x.terms.txt", "ab\n")
        self.refused(*run_main(E, ["plan", str(self.inp), "--terms", str(terms), "--allow-no-os-sandbox"]))

    def test_without_a_sandbox_the_run_refuses_unless_allowed(self):
        self.ws.file(self.inp, "a.txt", NOTE)
        with mock.patch.object(E, "sandbox_prefix", return_value=None):
            rc, rows, _ = run_main(E, ["plan", str(self.inp)])
        self.refused(rc, rows, "sandbox")


class RehydrateCase(AnonCase):
    def setUp(self):
        super().setUp()
        self.ana = self.ws.folder("ana")
        self.dest = self.ws.folder("dest")
        self.ws.file(self.inp, "a.txt", NOTE)
        rc, rows, _ = self.anon()
        self.doc = rows[-1]["documents"][0]
        self.tag = self.doc["doc_tag"]
        self.copy = self.out / self.doc["output"]
        self.keyfile = self.key / self.doc["key"]
        self.key_data = json.loads(self.keyfile.read_text(encoding="utf-8"))
        self.ph = {e["original"]: e["placeholder"] for e in self.key_data["entries"]}

    def rehydrate(self, analysis: str, *, key=None, copy=None, dest=None, cwd=None):
        a = self.ws.file(self.ana, f"a{len(list(self.ana.iterdir()))}.md", analysis)
        argv = ["--analysis", str(a), "--placeholders", str(copy or self.copy), "--key", str(key or self.keyfile),
                "--out-dir", str(dest or self.dest)]
        old = os.getcwd()
        os.chdir(cwd or self.ws.workdir)
        try:
            return run_main(R, argv)
        finally:
            os.chdir(old)

    def restored(self) -> str:
        files = list(self.dest.glob("*.restored.txt"))
        self.assertEqual(len(files), 1)
        return files[0].read_text(encoding="utf-8")

    def test_round_trip_is_exact(self):
        p = self.ph["Maria Quillfeather"]
        rc, rows, raw = self.rehydrate(f"Summary: {p}, seen {self.ph['03/14/1961']}.\nNext line.\n")
        self.assertEqual(rc, R.EXIT_OK, rows)
        self.assertEqual(self.restored(), "Summary: Maria Quillfeather, seen 03/14/1961.\nNext line.\n")
        self.assertEqual(stat.S_IMODE(next(self.dest.glob("*.restored.txt")).stat().st_mode), 0o600)
        for v in VALUES:
            self.assertNotIn(v, raw)
        self.assertNotIn(str(self.dest), raw)

    def test_whitespace_is_never_consumed_around_a_placeholder(self):
        p = self.ph["Hartnoll Vesk"]
        rc, rows, _ = self.rehydrate(f"Seen by {p} today.\n\n{p}\nrow2 |{p}|\n")
        self.assertEqual(self.restored(), "Seen by Hartnoll Vesk today.\n\nHartnoll Vesk\nrow2 |Hartnoll Vesk|\n")

    def test_a_placeholder_of_another_document_is_fatal(self):
        other = self.ph["Maria Quillfeather"].replace(self.tag, "ffffff")
        rc, rows, _ = self.rehydrate(f"{other}")
        self.assertEqual(rc, R.EXIT_PAIRING)
        self.assertEqual(rows[-1]["written"], 0)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_a_placeholder_the_key_lacks_or_the_copy_lacks_is_fatal(self):
        rc, rows, _ = self.rehydrate(f"{{{{CTD-{self.tag}-PERSON-0099}}}}")
        self.assertEqual(rc, R.EXIT_PAIRING)
        # an entry in the key that the copy never carried: add one to a copy of the key
        key = json.loads(json.dumps(self.key_data))
        extra = f"{{{{CTD-{self.tag}-PERSON-0077}}}}"
        key["entries"].append({"placeholder": extra, "type": "PERSON", "original": "Zzyzx Person"})
        k2 = self.ws.folder("k3") / "x.ctdkey.json"
        k2.write_text(json.dumps(key), encoding="utf-8")
        os.chmod(k2, 0o600)
        rc, rows, _ = self.rehydrate(extra, key=k2)
        self.assertEqual(rc, R.EXIT_PAIRING)

    def test_a_changed_placeholder_copy_is_fatal(self):
        other = self.ws.file(self.ws.folder("c2"), "x.placeholders.txt", self.copy.read_text(encoding="utf-8") + " ")
        rc, rows, _ = self.rehydrate(self.ph["Maria Quillfeather"], copy=other)
        self.assertEqual(rc, R.EXIT_PAIRING)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_a_key_the_others_can_read_is_refused(self):
        os.chmod(self.keyfile, 0o644)
        rc, rows, _ = self.rehydrate(self.ph["Maria Quillfeather"])
        self.assertEqual(rc, R.EXIT_REFUSED)

    def test_a_tampered_key_is_refused(self):
        for mutate in (lambda k: k.update(format="other"), lambda k: k.update(extra=1),
                       lambda k: k["entries"][0].update(type="DATE"),
                       lambda k: k["entries"][0].update(original="{{CTD-%s-ID-0001}}" % self.tag),
                       lambda k: k.update(doc_tag="zzzzzz")):
            key = json.loads(json.dumps(self.key_data))
            mutate(key)
            k2 = self.ws.root / "k-tampered.ctdkey.json"
            k2.write_text(json.dumps(key), encoding="utf-8")
            os.chmod(k2, 0o600)
            rc, rows, _ = self.rehydrate(self.ph["Maria Quillfeather"], key=k2)
            self.assertEqual(rc, R.EXIT_REFUSED, rows)
            k2.unlink()

    def test_placeholders_in_code_links_and_urls_are_left_alone(self):
        p, q = self.ph["Maria Quillfeather"], self.ph["Hartnoll Vesk"]
        text = (f"Prose {p}.\n`{q}` inline.\n```\n{q}\n```\n[a]({q}) and ![i](http://evil.example/{q}.png)\n"
                f"https://x.example/{q}?a=1 <a href=\"{q}\">t</a>\n[ref]: http://r.example/{q}\n")
        rc, rows, _ = self.rehydrate(text)
        self.assertEqual(rc, R.EXIT_LEFTOVER)
        out = self.restored()
        self.assertIn("Prose Maria Quillfeather.", out)
        self.assertNotIn("Hartnoll", out)
        self.assertIn(f"`{q}`", out)
        self.assertNotIn("<a ", out)
        self.assertNotIn("![", out)
        self.assertEqual(rows[-1]["restored"], 1)
        self.assertGreaterEqual(rows[-1]["left_in_code_or_link"], 4)

    def test_html_in_the_analysis_or_a_value_is_escaped(self):
        key = json.loads(json.dumps(self.key_data))
        key["entries"][0]["original"] = "<img src=x onerror=1>Name"
        k2 = self.ws.root / "k-html.ctdkey.json"
        k2.write_text(json.dumps(key), encoding="utf-8")
        os.chmod(k2, 0o600)
        p = key["entries"][0]["placeholder"]
        rc, rows, _ = self.rehydrate(f"<script>x</script> {p}", key=k2)
        out = self.restored()
        self.assertNotIn("<script", out)
        self.assertNotIn("<img", out)
        self.assertIn("&lt;img", out)

    def test_near_misses_are_counted_and_not_restored(self):
        p = self.ph["Maria Quillfeather"]
        mangled = p.replace("{{", "").replace("}}", "").lower()
        rc, rows, _ = self.rehydrate(f"{p} and {{{{ {mangled} }}}} and CTD_{self.tag}_PERSON_0001")
        self.assertEqual(rc, R.EXIT_LEFTOVER)
        self.assertEqual(rows[-1]["near_misses_not_restored"], 2)
        self.assertEqual(rows[-1]["restored"], 1)

    def test_an_analysis_without_a_placeholder_restores_nothing(self):
        rc, rows, _ = self.rehydrate("no placeholders here")
        self.assertEqual(rc, R.EXIT_LEFTOVER)
        self.assertEqual(rows[-1]["written"], 0)

    def test_the_output_folder_rules(self):
        p = self.ph["Maria Quillfeather"]
        rc, *_ = self.rehydrate(p, dest=self.ana)
        self.assertEqual(rc, R.EXIT_REFUSED)
        rc, *_ = self.rehydrate(p, dest=self.dest, cwd=self.ws.root)  # inside the working folder
        self.assertEqual(rc, R.EXIT_REFUSED)
        rc, *_ = self.rehydrate(p, dest=self.ws.folder("Dropbox"))
        self.assertEqual(rc, R.EXIT_REFUSED)
        os.chmod(self.dest, 0o777)
        rc, *_ = self.rehydrate(p, dest=self.dest)
        self.assertEqual(rc, R.EXIT_REFUSED)
        os.chmod(self.dest, 0o700)
        rc, *_ = self.rehydrate(p, dest=self.ws.root / "missing")
        self.assertEqual(rc, R.EXIT_REFUSED)
        gitted = self.ws.folder("gitted")
        (gitted / ".git").mkdir()
        sub = gitted / "sub"
        sub.mkdir(mode=0o700)
        rc, rows, _ = self.rehydrate(p, dest=sub)
        self.assertEqual(rc, R.EXIT_REFUSED)
        self.assertIn("git", rows[-1]["reason"])
        rc, *_ = self.rehydrate(p, dest=SKILL)
        self.assertEqual(rc, R.EXIT_REFUSED)

    def test_nothing_is_overwritten(self):
        p = self.ph["Maria Quillfeather"]
        rc, *_ = self.rehydrate(p)
        self.assertEqual(rc, R.EXIT_OK)
        first = next(self.dest.glob("*.restored.txt")).read_text(encoding="utf-8")
        rc, rows, _ = self.rehydrate(p + " changed")
        self.assertEqual(rc, R.EXIT_REFUSED)
        self.assertEqual(next(self.dest.glob("*.restored.txt")).read_text(encoding="utf-8"), first)

    def test_a_link_as_an_input_is_refused(self):
        link = self.ws.root / "copylink.txt"
        os.symlink(self.copy, link)
        rc, *_ = self.rehydrate(self.ph["Maria Quillfeather"], copy=link)
        self.assertEqual(rc, R.EXIT_REFUSED)

    def test_the_same_file_twice_is_refused(self):
        rc, *_ = self.rehydrate(self.ph["Maria Quillfeather"], copy=self.keyfile)
        self.assertIn(rc, (R.EXIT_REFUSED, R.EXIT_PAIRING))

    def test_an_error_prints_its_type_only(self):
        with mock.patch.object(R, "restore", side_effect=RuntimeError("Maria Quillfeather in a message")):
            rc, rows, raw = self.rehydrate(self.ph["Maria Quillfeather"])
        self.assertEqual(rc, R.EXIT_ERROR)
        self.assertEqual(rows[-1], {"event": "error", "error": "RuntimeError"})
        self.assertEqual(list(self.dest.iterdir()), [])


class ConsistencyTests(unittest.TestCase):
    def test_the_two_scripts_agree_on_the_grammar(self):
        self.assertEqual(E.PLACEHOLDER_RX.pattern, R.PLACEHOLDER.pattern)
        self.assertEqual(E.KEY_FORMAT, R.KEY_FORMAT)
        self.assertEqual(E.OWN_SUFFIXES, R.OWN_SUFFIXES)

    def test_rehydrate_imports_only_the_standard_library(self):
        src = (SCRIPTS / "rehydrate.py").read_text(encoding="utf-8")
        imports = set(re.findall(r"^(?:import|from) (\w+)", src, re.M))
        self.assertLessEqual(imports, {"socket", "sys", "argparse", "hashlib", "json", "os", "re", "stat", "pathlib",
                                       "__future__"})
        self.assertNotIn("sys.path", src.replace("sys.path insert", ""))

    def test_the_two_blocks_of_phi_patterns_equal_the_source(self):
        source = SKILL.parent / "phi-deidentification" / "scripts" / "safe_harbor.py"
        if not source.is_file():
            self.skipTest("phi-deidentification is not beside this skill")
        src = source.read_text(encoding="utf-8").splitlines()
        ours = (SCRIPTS / "phi_patterns.py").read_text(encoding="utf-8").splitlines()

        def block(label):
            a = ours.index(f"# BEGIN COPY phi-deidentification/scripts/safe_harbor.py: {label}")
            b = ours.index(f"# END COPY phi-deidentification/scripts/safe_harbor.py: {label}")
            return ours[a + 1:b]

        for label in ("category words", "patterns and dates"):
            blk = block(label)
            self.assertTrue(any(src[i:i + len(blk)] == blk for i in range(len(src) - len(blk) + 1)), label)

    def test_no_em_dash_and_no_certainty_words_in_the_skill_text(self):
        for f in SKILL.rglob("*"):
            if f.is_file() and f.suffix in (".md", ".py", ".sh", ".json") and "__pycache__" not in f.parts:
                text = f.read_text(encoding="utf-8")
                self.assertNotIn(chr(0x2014), text, f.name)
        skill_md = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for word in ("GREEN", "RED copy", "is safe to share", "fully anonymous", "guarantee"):
            self.assertNotIn(word, skill_md)

    def test_no_installer_and_no_residual_recheck(self):
        for f in SCRIPTS.glob("*.py"):
            src = f.read_text(encoding="utf-8")
            for banned in ("pip install", "ollama pull", "npx ", "brew install", "subprocess.run([\"pip"):
                self.assertNotIn(banned, src, f.name)
        names = {f.name for f in SCRIPTS.iterdir()}
        self.assertFalse({"setup.py", "red.py", "setup_runtime.py"} & names)


class ReviewPageTests(unittest.TestCase):
    def test_the_review_page_escapes_and_loads_nothing(self):
        text = "Patient: Zorvath Quillandt <script>alert(1)</script> <img src=http://evil.example/x.png>"
        spans, _, _ = D.detect(text, YEAR)
        page = E.review_html(text, spans, "copy <b>")
        self.assertIn("Content-Security-Policy", page)
        self.assertIn("default-src 'none'", page)
        self.assertNotIn("<script", page.lower())
        self.assertNotIn("<img", page.lower())
        self.assertNotIn("href=", page)
        self.assertNotIn("src=\"", page)
        self.assertNotIn("<a ", page)
        self.assertIn("&lt;script&gt;", page)


class RiskCheckTests(unittest.TestCase):
    def run_risk(self, path, *args):
        p = subprocess.run([sys.executable, "-I", str(SCRIPTS / "risk_check.py"), str(path), *args],
                           capture_output=True, text=True)
        return p.returncode, [json.loads(x) for x in p.stdout.splitlines() if x.strip()], p.stdout

    def test_k_anonymity_counts(self):
        ws = Workspace()
        self.addCleanup(ws.close)
        f = ws.file(ws.root, "t.csv", "a,b,c\n1,x,F\n1,x,F\n1,x,M\n2,y,F\n2,y,F\n2,y,F\n")
        rc, rows, raw = self.run_risk(f, "--columns", "#1,#2,#3", "--k", "2")
        self.assertEqual(rc, 0)
        r = rows[-1]
        self.assertEqual((r["rows"], r["groups"], r["smallest_group"], r["groups_below_k"], r["rows_in_groups_below_k"]),
                         (6, 3, 1, 1, 1))
        self.assertEqual(r["unique_rows"], 1)
        self.assertNotIn("a,b,c", raw)

    def test_small_cells(self):
        ws = Workspace()
        self.addCleanup(ws.close)
        f = ws.file(ws.root, "t.csv", "g,n\nx,3\ny,12\nz,10\nw,abc\n")
        rc, rows, _ = self.run_risk(f, "--count-column", "#2")
        r = rows[-1]
        self.assertEqual((r["cells_below_threshold"], r["cells_below_5"], r["non_numeric_cells"]), (2, 1, 1))

    def test_refusals(self):
        ws = Workspace()
        self.addCleanup(ws.close)
        f = ws.file(ws.root, "t.csv", "a,b\n1,2\n")
        link = ws.root / "l.csv"
        os.symlink(f, link)
        self.assertEqual(self.run_risk(link, "--columns", "#1")[0], 2)
        self.assertEqual(self.run_risk(f, "--columns", "name")[0], 2)
        self.assertEqual(self.run_risk(f)[0], 2)
        self.assertEqual(self.run_risk(f, "--columns", "#9")[0], 2)


class MeasurementTests(unittest.TestCase):
    def test_the_figures_in_the_reference_are_the_ones_measured(self):
        recorded = json.loads((SKILL / "references" / "recall.json").read_text(encoding="utf-8"))
        self.assertEqual(E.run_measure(recorded["seed"], recorded["notes"]), recorded)

    def test_floors(self):
        m = E.run_measure(20261201, 60)
        self.assertGreaterEqual(m["by_bucket"]["name_listed_cued"]["recall"], 0.95)
        self.assertGreaterEqual(m["by_bucket"]["name_invented_cued"]["recall"], 0.95)
        self.assertGreaterEqual(m["hand_written_held_out"]["recall"], 0.70)
        self.assertLessEqual(m["benign_text"]["spans_per_1000_words"], 2.0)
        # names the lists lack, written bare, are not found: the skill says so
        self.assertLessEqual(m["by_bucket"]["name_invented_bare"]["recall"], 0.2)


@unittest.skipUnless(SANDBOXED, "run tests/run_tests.sh to run inside the network-denied sandbox")
class SandboxTests(unittest.TestCase):
    def test_the_kernel_refuses_a_connection(self):
        self.assertFalse(E.network_reachable())

    def test_a_real_socket_connect_fails_too(self):
        import _socket

        s = _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM)
        s.settimeout(2)
        with self.assertRaises(OSError):
            s.connect(("127.0.0.1", 9))
        s.close()

    def test_the_guard_refuses_python_sockets(self):
        with self.assertRaises(OSError):
            socket.create_connection(("example.org", 80))
        with self.assertRaises(OSError):
            socket.socket().connect(("127.0.0.1", 9))

    def test_a_whole_run_in_a_child_process_inside_the_sandbox(self):
        ws = Workspace()
        self.addCleanup(ws.close)
        inp = ws.folder("in")
        ws.file(inp, "a.txt", NOTE)
        env = dict(os.environ, CTD_SANDBOX_PROBE="1")
        p = subprocess.run([sys.executable, "-I", str(SCRIPTS / "deid_text.py"), "anon", str(inp), "--output-dir",
                            str(ws.root / "out"), "--allow-no-os-sandbox"], capture_output=True, text=True, env=env)
        self.assertIn(p.returncode, (0, 4), p.stdout + p.stderr)
        for v in VALUES:
            self.assertNotIn(v, p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()

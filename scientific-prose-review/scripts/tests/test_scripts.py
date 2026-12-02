"""Maintainer tests for the two scripts. Invented text only; no network.

Run from the skill folder:  python3 -I -m unittest discover -s scripts/tests -t .
(or: python3 -I scripts/tests/test_scripts.py). The tests load the scripts by
path, so they need no package layout.
"""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


pp = load("prose_prepass")
am = load("apply_conflict_markers")

DOC = """# Invented trial

## Abstract

We tested a drug (DRG) in 30 invented mice. The TLR level fell under DRG.

## Introduction

The receptor family (TLR) has many members. We used DNA from tails.

## Methods

Mice were housed in cages. TLR was read out by the assay. See [plan](plan.md),
[gone](gone.md) and [out](../up.md) and [web](https://example.org/a).

```
XYZZY is code
```

## Funding

None.
"""


def ids(findings, cid):
    return [f for f in findings if f["check_id"] == cid]


class Acronyms(unittest.TestCase):
    def test_abstract_and_body_are_separate_scopes(self):
        got = ids(pp.check_document(DOC, checks=["acronyms"]), "acronym-undefined")
        by = {(f["location"].split("(")[1], f["evidence"]) for f in got}
        names = [f["why"].split()[0] for f in got]
        # TLR used in the abstract without a definition there
        self.assertTrue(any(f["why"].startswith("TLR") and "abstract" in f["location"] for f in got))
        # DRG defined in the abstract: no finding
        self.assertNotIn("DRG", names)
        # TLR defined in the body "(TLR)" before the Methods use: no body finding
        self.assertFalse(any(f["why"].startswith("TLR") and "body" in f["location"] for f in got))
        self.assertTrue(by)

    def test_allowlist_code_and_extra_allow(self):
        got = pp.check_document(DOC, checks=["acronyms"])
        self.assertFalse(any("DNA" in f["why"] or "XYZZY" in f["why"] for f in got))
        allowed = pp.check_document(DOC, checks=["acronyms"], allow=["TLR"])
        self.assertFalse(any(f["why"].startswith("TLR") for f in allowed))

    def test_use_before_definition(self):
        text = "## Introduction\n\nThe XRB signal rose. The x-ray burst (XRB) was brief.\n"
        got = ids(pp.check_document(text, checks=["acronyms"]), "acronym-undefined")
        self.assertEqual(len(got), 1)
        self.assertIn("used before", got[0]["why"])

    def test_plural_and_reference_list_ignored(self):
        text = "## Methods\n\nWe used three single nucleotide polymorphisms (SNPs). The SNPs were few.\n\n## References\n\n1. QQQ study.\n"
        self.assertEqual(ids(pp.check_document(text, checks=["acronyms"]), "acronym-undefined"), [])

    def test_headings_and_tables_not_judged(self):
        text = "## ABC overview\n\n| ZZZ | 1 |\n\nPlain text only.\n"
        self.assertEqual(pp.check_document(text, checks=["acronyms"]), [])


class OtherChecks(unittest.TestCase):
    def test_structure(self):
        got = ids(pp.check_document(DOC, checks=["structure"]), "structure")
        missing = {f["evidence"] for f in got}
        self.assertIn("no data availability block found", missing)
        self.assertIn("no competing interests block found", missing)
        self.assertNotIn("no methods block found", missing)
        self.assertNotIn("no funding block found", missing)

    def test_links_confined_to_folder(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "plan.md").write_text("x")
            got = ids(pp.check_document(DOC, checks=["links"], base_dir=d), "links")
            texts = {f["evidence"]: f["severity"] for f in got}
            self.assertEqual(texts.get("[gone](gone.md)"), "MAJOR")
            self.assertEqual(texts.get("[out](../up.md)"), "MINOR")
            self.assertNotIn("[plan](plan.md)", texts)
            self.assertFalse(any("example.org" in k for k in texts))

    def test_dashes(self):
        text = "Result \u2014 clear. Also a -- pair, and a well-known term. Range 3-5.\n"
        got = ids(pp.check_document(text, checks=["dashes"]), "dash")
        self.assertEqual(len(got), 2)

    def test_readability_flags_dense_section(self):
        dense = " ".join(["The multidimensional characterization of heterogeneous immunological "
                          "phenotypes necessitates comprehensive longitudinal instrumentation."] * 6)
        text = f"## Abstract\n\n{dense}\n"
        got = ids(pp.check_document(text, checks=["readability"], target_grade=13), "readability")
        self.assertEqual(len(got), 1)

    def test_no_network_imports(self):
        src = (SCRIPTS / "prose_prepass.py").read_text()
        for word in ("urllib", "socket", "requests", "http.client"):
            self.assertNotIn("import " + word, src)

    def test_cli_runs_isolated(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "m.md"
            f.write_text(DOC)
            r = subprocess.run([sys.executable, "-I", str(SCRIPTS / "prose_prepass.py"),
                                str(f), "--checks", "acronyms,dashes"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIsInstance(json.loads(r.stdout), list)
            r = subprocess.run([sys.executable, "-I", str(SCRIPTS / "prose_prepass.py"),
                                str(f), "--checks", "nope"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)


SRC = """# Paper {#sec-top}

## Intro {#sec-intro}

The results shows that mice gained weight. We also saw a rise.

## Data {#sec-data}

The results shows that mice gained weight.
    The results shows that
mice  gained weight.

```
The results shows that mice gained weight.
```
"""

REPORT_BOLD = """### [MAJOR] Agreement
**Original:** The results shows that mice gained weight.
**Recommended:** The results show that mice gained weight.
**Reason:** subject and verb disagree
"""

REPORT_BULLET = """**[MAJOR] Agreement** (Intro)
- Original: "We also saw a rise."
- Revision: "We also saw an increase."
- Why: plain word.
"""


class Apply(unittest.TestCase):
    def test_parse_both_forms(self):
        self.assertEqual(am.parse_report(REPORT_BOLD),
                         [("The results shows that mice gained weight.",
                           "The results show that mice gained weight.")])
        self.assertEqual(am.parse_report(REPORT_BULLET),
                         [("We also saw a rise.", "We also saw an increase.")])

    def test_every_occurrence_but_not_code(self):
        pairs = am.parse_report(REPORT_BOLD)
        out, applied, unmatched, _ = am.apply(SRC, pairs)
        self.assertEqual(applied, 3)  # intro, data, and the line-wrapped one
        self.assertEqual(unmatched, [])
        self.assertEqual(out.count("<<<<<<< original"), 3)
        self.assertEqual(out.count(">>>>>>> proposed"), 3)
        code = out.split("```")[1]
        self.assertNotIn("<<<<<<<", code)
        # markers sit at line starts
        for line in out.split("\n"):
            if "<<<<<<<" in line or ">>>>>>>" in line or line == "=======":
                self.assertTrue(line.startswith(("<<<<<<<", ">>>>>>>", "=======")))

    def test_mid_line_edit_wraps_whole_line(self):
        pairs = am.parse_report(REPORT_BULLET)
        out, applied, _, _ = am.apply(SRC, pairs)
        self.assertEqual(applied, 1)
        self.assertIn("<<<<<<< original\nThe results shows that mice gained weight. We also saw a rise.\n"
                      "=======\nThe results shows that mice gained weight. We also saw an increase.\n"
                      ">>>>>>> proposed", out)

    def test_section_filter(self):
        pairs = am.parse_report(REPORT_BOLD)
        out, applied, _, outside = am.apply(SRC, pairs, section="sec-data")
        self.assertEqual(applied, 2)
        self.assertGreaterEqual(outside, 1)
        with self.assertRaises(ValueError) as cm:
            am.apply(SRC, pairs, section="sec-nope")
        self.assertIn("sec-intro", str(cm.exception))

    def test_unmatched_and_existing_markers(self):
        out, applied, unmatched, _ = am.apply(SRC, [("A sentence that is not here at all.", "x")])
        self.assertEqual((applied, unmatched), (0, ["A sentence that is not here at all."]))
        self.assertEqual(out.replace("\r", ""), SRC)
        with self.assertRaises(ValueError):
            am.apply("<<<<<<< original\na\n=======\nb\n>>>>>>> proposed\n", [("a", "b")])

    def test_percent_is_a_comment_only_in_tex(self):
        md = "Response was 12% overall and the effect was very large in the cohort.\n"
        pairs = [("the effect was very large in the cohort.", "the effect was large.")]
        out, applied, unmatched, _ = am.apply(md, pairs)
        self.assertEqual((applied, unmatched), (1, []))
        tex = "Some text.\n% the effect was very large in the cohort.\nKept 12% here.\n"
        stats = {}
        out, applied, unmatched, _ = am.apply(tex, pairs, latex=True, stats=stats)
        self.assertEqual((applied, unmatched, stats["skipped_protected"]), (0, [], [pairs[0][0]]))
        stats = {}
        _, applied, unmatched, _ = am.apply(tex, [("Some text. Kept 12% here.", "x")], latex=True, stats=stats)
        self.assertEqual(applied, 0)

    def test_cli_markdown_percent_and_protected_report(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "r.md").write_text("**Original:** The effect was very large here.\n\n**Recommended:** The effect was large.\n")
            (d / "s.md").write_text("About 12% of patients; The effect was very large here.\n\n```\nThe effect was very large here.\n```\n")
            run = subprocess.run([sys.executable, "-I", str(SCRIPTS / "apply_conflict_markers.py"),
                                  str(d / "r.md"), str(d / "s.md")], capture_output=True, text=True)
            res = json.loads(run.stdout)
            self.assertEqual((res["conflict_blocks_written"], res["unmatched"]), (1, []))
            (d / "c.md").write_text("```\nThe effect was very large here.\n```\n")
            res = json.loads(subprocess.run([sys.executable, "-I", str(SCRIPTS / "apply_conflict_markers.py"),
                                  str(d / "r.md"), str(d / "c.md"), "--dry-run"], capture_output=True, text=True).stdout)
            self.assertEqual((res["unmatched"], len(res["skipped_protected"])), ([], 1))

    def test_two_recommendations_for_one_sentence_take_occurrences_in_order(self):
        src = "Alpha beta gamma.\n\nAlpha beta gamma.\n"
        out, applied, _, _ = am.apply(src, [("Alpha beta gamma.", "One."), ("Alpha beta gamma.", "Two.")])
        self.assertEqual(applied, 2)
        self.assertLess(out.index("One."), out.index("Two."))

    def test_second_edit_on_one_line_is_overlapping_not_unmatched(self):
        src = "We saw it due to the fact that the data was noisy. The results shows a gain.\n"
        pairs = [("due to the fact that", "because"),
                 ("The results shows a gain.", "The results show a gain.")]
        stats = {}
        out, applied, unmatched, _ = am.apply(src, pairs, stats=stats)
        self.assertEqual((applied, unmatched), (1, []))
        self.assertEqual(stats["overlapping"], [pairs[1][0]])
        self.assertEqual(out.count("<<<<<<<"), 1)

    def test_cli_writes_a_copy_and_refuses_in_place_outside_git(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "p.md").write_text(SRC)
            (d / "r.md").write_text(REPORT_BOLD)
            run = lambda *a: subprocess.run([sys.executable, "-I", str(SCRIPTS / "apply_conflict_markers.py"), *a],
                                            capture_output=True, text=True)
            r = run(str(d / "r.md"), str(d / "p.md"))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((d / "p.md").read_text(), SRC)
            self.assertIn("<<<<<<< original", (d / "p.edits.md").read_text())
            r = run(str(d / "r.md"), str(d / "p.md"), "--in-place")
            self.assertEqual(r.returncode, 2)
            self.assertIn("refusing --in-place", r.stderr)

    def test_in_place_needs_a_clean_tree(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            sh = lambda *a: subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True)
            if sh("init", "-q").returncode != 0:
                self.skipTest("git not available")
            sh("config", "user.email", "t@example.org")
            sh("config", "user.name", "T")
            (d / "p.md").write_text(SRC)
            (d / "r.md").write_text(REPORT_BULLET)
            sh("add", "p.md")
            sh("commit", "-q", "-m", "x")
            cmd = [sys.executable, "-I", str(SCRIPTS / "apply_conflict_markers.py"),
                   str(d / "r.md"), str(d / "p.md"), "--in-place"]
            (d / "p.md").write_text(SRC + "\nedited\n")
            self.assertEqual(subprocess.run(cmd, capture_output=True, text=True).returncode, 2)
            sh("checkout", "--", "p.md")
            r = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(">>>>>>> proposed", (d / "p.md").read_text())

    def test_crlf_source_keeps_its_line_endings(self):
        pairs = am.parse_report(REPORT_BOLD)
        crlf = SRC.replace("\n", "\r\n")
        out, applied, _, _ = am.apply(crlf, pairs)
        self.assertEqual(applied, 3)
        self.assertNotIn("\n", out.replace("\r\n", ""))
        # resolving every block as "original" gives the source back byte for byte
        import re
        back = re.sub(r"<<<<<<< original\r\n(.*?)\r\n=======\r\n.*?\r\n>>>>>>> proposed",
                      lambda m: m.group(1), out, flags=re.S)
        self.assertEqual(back, crlf)
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "p.md").write_bytes(crlf.encode())
            (d / "r.md").write_text(REPORT_BOLD)
            r = subprocess.run([sys.executable, "-I", str(SCRIPTS / "apply_conflict_markers.py"),
                                str(d / "r.md"), str(d / "p.md")], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            data = (d / "p.edits.md").read_bytes()
            self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
            self.assertEqual((d / "p.md").read_bytes(), crlf.encode())

    def test_mixed_line_endings_are_refused(self):
        with self.assertRaises(ValueError):
            am.apply("One line.\r\nTwo lines.\nThree.", [("Two lines.", "x")])


if __name__ == "__main__":
    unittest.main()

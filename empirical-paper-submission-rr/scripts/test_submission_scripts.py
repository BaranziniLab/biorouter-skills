"""Tests for anonymity_scan.py and preflight_counts.py, on invented manuscripts.

Run from anywhere: python3 -I scripts/test_submission_scripts.py
"""

import importlib.util
import os
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


anon = load("anonymity_scan")
pre = load("preflight_counts")

MANUSCRIPT = """---
title: A made-up study
abstract: >
  We study a made-up outcome in a made-up sample and find a small effect.
---

# Introduction

In our previous work we showed that the effect is small (Figure 1). Table 1 lists the sample.
The code is at https://github.com/examplelab/secret-project and questions go to ada@example.org.
See /Users/ada/drafts/notes for details. The reviewers at Journal X asked about Figure 3. TODO check this.

# Methods

Samples were drawn at random from the Quux Institute registry.

**Figure 1.** The effect by group.

**Table 1.** Sample sizes.

# Acknowledgements

We thank the Quux Institute. Supported by grant no. 12345.

# References

1. Doe J. A made-up paper. 2020.
"""


def write(directory, name, content):
    path = os.path.join(directory, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)
    return path


def make_docx(path, paragraphs, creator=None):
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    document = (
        '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    core = ""
    if creator:
        core = (
            '<?xml version="1.0"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"'
            ' xmlns:dc="http://purl.org/dc/elements/1.1/">'
            f"<dc:creator>{creator}</dc:creator></cp:coreProperties>"
        )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", document)
        if core:
            archive.writestr("docProps/core.xml", core)


class AnonymityScan(unittest.TestCase):
    def test_every_layer_fires(self):
        findings = anon.scan(MANUSCRIPT, terms=["Quux Institute", "Ada Lovelace"])
        layers = {f["layer"] for f in findings}
        self.assertEqual(layers, {"terms", "self-cite", "ack", "prior", "internal"})

    def test_term_matching_is_whole_word_and_case_insensitive(self):
        hits = anon.scan("The QUUX institute helped. Quuxes are fine.", terms=["Quux Institute", "Quux"])
        notes = [f["note"] for f in hits]
        self.assertIn("identifying term: Quux Institute", notes)
        self.assertEqual(sum(1 for n in notes if n == "identifying term: Quux"), 1)

    def test_clean_text_has_no_findings(self):
        text = "The estimate is 0.2 (95% interval 0.1 to 0.3). Prior work by Smith et al. shows a larger effect."
        self.assertEqual(anon.scan(text, terms=["Quux"]), [])

    def test_third_person_citation_is_not_self_citation(self):
        self.assertEqual(anon.scan("Smith et al. showed that the effect is small."), [])

    def test_docx_properties_and_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "draft.docx")
            make_docx(path, ["Our previous work showed this.", "Plain line."], creator="Ada Lovelace")
            text, props = anon.read_manuscript(path)
            findings = anon.scan(text, props=props)
            self.assertEqual(props, {"creator": "Ada Lovelace"})
            self.assertIn("properties", {f["layer"] for f in findings})
            self.assertIn("self-cite", {f["layer"] for f in findings})

    def test_pdf_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "x.pdf")
            write(tmp, "x.pdf", "%PDF-1.4")
            with self.assertRaises(anon.UnreadableFile):
                anon.read_manuscript(path)

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            dirty = write(tmp, "dirty.md", MANUSCRIPT)
            clean = write(tmp, "clean.md", "A clean sentence about a sample of 40 people.\n")
            terms = write(tmp, "terms.txt", "# names\nQuux Institute\n")
            self.assertEqual(anon.main([dirty, "--terms", terms]), 1)
            self.assertEqual(anon.main([clean, "--terms", terms]), 0)
            self.assertEqual(anon.main([os.path.join(tmp, "missing.md")]), 2)


class LatexTitleBlock(unittest.TestCase):
    def test_bare_title_macros_are_found_only_through_terms(self):
        tex = "\\author{Jane Roe}\n\\affiliation{Quux Institute}\n\\date{May 2026}\nA sentence.\n"
        self.assertEqual(anon.scan(tex), [])
        layers = {f["layer"] for f in anon.scan(tex, terms=["Jane Roe", "Quux Institute"])}
        self.assertEqual(layers, {"terms"})
        self.assertTrue(any(f["layer"] == "ack" for f in anon.scan("\\author{Jane\\thanks{Funded by X}}\n")))


class PreflightCounts(unittest.TestCase):
    def test_sections_and_counts(self):
        abstract, body, refs = pre.split_sections(MANUSCRIPT)
        self.assertEqual(pre.count_words(abstract), 14)
        self.assertTrue(refs)
        self.assertNotIn("A made-up paper", body)
        self.assertNotIn("made-up outcome in a made-up sample", body)

    def test_limits(self):
        report = pre.build_report(MANUSCRIPT, abstract_limit=10, word_limit=20)
        text = " ".join(report["problems"])
        self.assertIn("abstract has 14 words, limit 10", text)
        self.assertIn("limit 20", text)
        clean = pre.build_report("Abstract\n\nShort one.\n\n# Body\n\nA few words here.\n\n# References\n\n1. x\n", 10, 100)
        self.assertEqual(clean["problems"], [])

    def test_placeholders_and_markers(self):
        report = pre.build_report(MANUSCRIPT)
        self.assertEqual([p["marker"] for p in report["placeholders"]], ["TODO"])
        tex = pre.placeholders("text \\todo{fix} and \\textcolor{red}{new} and ?? ref\n% a plain comment\n")
        self.assertEqual(len(tex), 3)

    def test_callouts_with_numbered_captions(self):
        result = pre.callouts(MANUSCRIPT)
        self.assertEqual([c.split(" (")[0] for c in result["cited_without_caption"]], ["Figure 3"])
        self.assertEqual(result["caption_never_cited"], [])

    def test_callouts_with_latex_labels(self):
        tex = "See Figure~\\ref{fig:a}.\n\\begin{figure}\\caption{x}\\label{fig:a}\\end{figure}\n\\ref{fig:b}\n\\label{fig:c}\n"
        result = pre.callouts(tex)
        self.assertEqual(result["ref_without_label"], ["fig:b"])
        self.assertEqual(result["label_never_referenced"], ["fig:c"])

    def test_latex_abstract_environment_and_comments(self):
        tex = ("\\begin{abstract}Four words in here.\\end{abstract}\n"
               "\\section{Intro}\nBody text of six plain words. % hidden comment words\n"
               "\\begin{thebibliography}{9}\\bibitem{a} Ref words here.\\end{thebibliography}\n")
        report = pre.build_report(tex, source="paper.tex")
        self.assertEqual(report["abstract_words"], 4)
        self.assertEqual(report["body_words"], 7)

    def test_percent_and_dollar_signs_are_counted_outside_latex(self):
        pct = "Abstract\n\nShort one.\n\n# Body\n\nAbout 5% of patients improved and we kept counting these words.\n\n# References\n\n1. x\n"
        for name in ("a.md", "a.txt", "a.docx", ""):
            self.assertEqual(pre.build_report(pct, source=name)["body_words"], 12, name)
        money = "Costs were $5 million and $10 million in the two arms of this study.\n"
        for name in ("a.md", "a.txt", "a.docx"):
            self.assertEqual(pre.count_words(money, name), 14, name)
        self.assertEqual(pre.count_words(money, "a.tex"), 11)  # in LaTeX an unescaped $ opens math
        self.assertEqual(pre.count_words("Four words and 5% hidden here\n", "a.tex"), 4)
        self.assertEqual(pre.count_words("Inline $x+y$ math stays out here\n", "a.qmd"), 5)

    def test_cli_counts_percent_in_markdown_and_docx(self):
        with tempfile.TemporaryDirectory() as tmp:
            md = write(tmp, "p.md", "# Body\n\nAbout 5% of patients improved.\n")
            self.assertEqual(pre.main([md, "--word-limit", "5"]), 1)
            dx = os.path.join(tmp, "p.docx")
            make_docx(dx, ["About 5% of patients improved."])
            self.assertEqual(pre.main([dx, "--word-limit", "5"]), 1)

    def test_plain_text_and_docx_abstract_ends_at_heading_by_shape(self):
        paras = ["Abstract", "We study one made-up outcome in a made-up sample of people.", "Keywords: made-up, sample",
                 "Introduction", "This body has exactly seven plain words.", "Figure 1. A caption here.",
                 "See Figure 1 and Figure 2 for the plots.", "References", "1. Some reference words that must not count."]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.docx")
            make_docx(path, paras)
            text, _ = pre.read_manuscript(path)
        for source in (text, "\n\n".join(paras)):
            report = pre.build_report(source)
            self.assertEqual(report["abstract_words"], 11)
            self.assertTrue(report["references_found"])
            self.assertNotIn("must not count", str(report["body_words"]))
            self.assertTrue(report["body_words"] > 10)
            self.assertEqual([c.split(" (")[0] for c in report["callouts"]["cited_without_caption"]], ["Figure 2"])

    def test_numbered_plain_heading_and_structured_abstract(self):
        text = ("Abstract\nBackground\nWe test one thing here.\nMethods\nWe used a sample of people.\n"
                "1 Introduction\nBody words go here now.\nReferences\nRef words.\n")
        report = pre.build_report(text)
        self.assertEqual(report["abstract_words"], 13)
        self.assertEqual(report["body_words"], 7)

    def test_references_heading_inside_abstract_is_found(self):
        report = pre.build_report("Abstract\nOnly an abstract sentence here.\nReferences\n1. x\n")
        self.assertTrue(report["references_found"])

    def test_no_callout_convention_is_reported_not_guessed(self):
        self.assertIsNone(pre.callouts("Plain text with no captions at all."))

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write(tmp, "m.md", MANUSCRIPT)
            self.assertEqual(pre.main([path, "--word-limit", "5"]), 1)
            self.assertEqual(pre.main([os.path.join(tmp, "nope.md")]), 2)


if __name__ == "__main__":
    unittest.main()

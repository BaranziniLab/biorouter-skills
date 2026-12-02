"""Tests for the pdf-accessibility scripts, on invented PDFs only.

Run with the skill's own runtime (pypdf 7.2.0):
    <runtime>/bin/python -I -m unittest discover -s tests -v
from the skill folder. Nothing here reads a real document or the network.
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SCRIPTS = os.path.join(SKILL, "scripts")
sys.path.insert(0, HERE)
import make_fixtures  # noqa: E402


def run(script, *args):
    p = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, script), *args], capture_output=True, text=True, timeout=120)
    try:
        data = json.loads(p.stdout)
    except ValueError:
        data = None
    return p.returncode, data, p.stderr


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = cls.tmp.name
        make_fixtures.write_all(cls.dir)
        from pypdf import PdfReader, PdfWriter

        for name, user in (("enc_owner.pdf", ""), ("enc_user.pdf", "secret")):
            w = PdfWriter(clone_from=PdfReader(os.path.join(cls.dir, "bad_tagged.pdf")))
            w.encrypt(user, owner_password="own", algorithm="RC4-128", permissions_flag=0)
            with open(os.path.join(cls.dir, name), "wb") as fh:
                w.write(fh)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def p(self, name):
        return os.path.join(self.dir, name)

    def fixes(self, obj):
        path = os.path.join(self.dir, f"fixes-{len(os.listdir(self.dir))}.json")
        with open(path, "w") as fh:
            json.dump(obj, fh)
        return path

    def out(self, name):
        return os.path.join(self.dir, name)


class AuditTests(Base):
    def test_bad_tagged_findings(self):
        rc, d, _ = run("audit_pdf.py", self.p("bad_tagged.pdf"))
        self.assertEqual(rc, 0)
        ch = d["checks"]
        self.assertEqual(ch["document_title"]["status"], "fail")
        self.assertEqual(ch["language"]["status"], "fail")
        self.assertEqual(ch["display_doc_title"]["status"], "fail")
        self.assertEqual(ch["tagged_pdf"]["status"], "pass")
        self.assertEqual(ch["figure_alt_text"]["missing"], ["p1-f2", "p2-f1"])
        self.assertIn("skipped", ch["headings"]["detail"])
        self.assertEqual(ch["tables"]["pages_without_headers"], [2])
        self.assertEqual(ch["links"]["flagged"][0]["contents"], "click here")
        self.assertEqual(ch["fonts_embedded"]["unembedded"], ["InventedSans"])
        self.assertEqual(ch["pdfua_claim"]["status"], "info")
        self.assertTrue(d["needs_a_person"])
        self.assertEqual([f["id"] for f in d["figures"]], ["p1-f1", "p1-f2", "p2-f1"])

    def test_good_file_has_no_failures(self):
        rc, d, _ = run("audit_pdf.py", self.p("good.pdf"))
        self.assertEqual(rc, 0)
        self.assertEqual(d["checks"]["language"]["status"], "pass")
        self.assertEqual(d["checks"]["xmp_title"]["status"], "pass")
        self.assertEqual(d["checks"]["fonts_embedded"]["status"], "pass")
        self.assertIn("not proof", d["not_proven"])

    def test_untagged_and_scanned(self):
        rc, d, _ = run("audit_pdf.py", self.p("untagged.pdf"))
        self.assertEqual(d["checks"]["structure_tree"]["status"], "fail")
        self.assertEqual(d["checks"]["figure_alt_text"]["status"], "info")
        rc, d, _ = run("audit_pdf.py", self.p("scanned.pdf"))
        self.assertEqual(d["checks"]["scanned_pages"]["status"], "fail")
        self.assertEqual(d["checks"]["scanned_pages"]["pages"], [1, 2])

    def test_hostile_strings_are_cleaned_and_capped(self):
        rc, d, _ = run("audit_pdf.py", self.p("hostile.pdf"))
        self.assertEqual(rc, 0)
        text = json.dumps(d)
        self.assertNotIn("\\u0007", text)
        title = d["checks"]["document_title"]["value"]
        self.assertLessEqual(len(title), 200)
        for f in d["figures"]:
            if f["alt"]:
                self.assertLessEqual(len(f["alt"]), 200)
                self.assertNotIn("\n", f["alt"])
        self.assertIn("untrusted_text_notice", d)
        for tags in d["tag_order_by_page"].values():
            for t in tags:
                self.assertLessEqual(len(t), 24)

    def test_cyclic_structure_tree_terminates(self):
        rc, d, _ = run("audit_pdf.py", self.p("cyclic.pdf"))
        self.assertEqual(rc, 0)
        self.assertEqual(d["checks"]["structure_tree"]["status"], "pass")

    def test_password_file_is_refused_and_owner_file_is_read(self):
        rc, d, _ = run("audit_pdf.py", self.p("enc_user.pdf"))
        self.assertEqual(rc, 3)
        self.assertTrue(d["refused"])
        rc, d, _ = run("audit_pdf.py", self.p("enc_owner.pdf"))
        self.assertEqual(rc, 0)
        self.assertTrue(d["file"]["encrypted"])

    def test_refusals(self):
        link = self.out("link.pdf")
        os.symlink(self.p("good.pdf"), link)
        rc, d, _ = run("audit_pdf.py", link)
        self.assertEqual(rc, 3)
        self.assertIn("symbolic link", d["reason"])
        rc, d, _ = run("audit_pdf.py", self.dir)
        self.assertEqual(rc, 3)
        bad = self.out("notpdf.pdf")
        with open(bad, "wb") as fh:
            fh.write(b"not a pdf at all")
        rc, d, _ = run("audit_pdf.py", bad)
        self.assertEqual(rc, 3)
        rc, d, _ = run("audit_pdf.py", self.p("bad_tagged.pdf"), "--max-pages", "1")
        self.assertEqual(rc, 3)
        self.assertIn("page limit", d["reason"])
        rc, d, _ = run("audit_pdf.py", self.out("name\nwith newline.pdf"))
        self.assertEqual(rc, 3)

    def test_a_shell_looking_name_is_just_a_name(self):
        name = self.out("a$(touch pwned)`id`.pdf")
        with open(self.p("good.pdf"), "rb") as src, open(name, "wb") as dst:
            dst.write(src.read())
        rc, d, _ = run("audit_pdf.py", name)
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.exists(self.out("pwned")))

    def test_audit_does_not_modify_the_file(self):
        before = sha(self.p("bad_tagged.pdf"))
        run("audit_pdf.py", self.p("bad_tagged.pdf"))
        self.assertEqual(sha(self.p("bad_tagged.pdf")), before)


class FixTests(Base):
    def test_fixes_are_applied_confirmed_and_the_original_is_untouched(self):
        original = sha(self.p("bad_tagged.pdf"))
        fx = self.fixes({"title": "Invented Study of Nothing", "language": "en-US", "display_doc_title": True,
                         "alt_texts": {"p2-f1": "A line chart of invented values rising over four points."}})
        out = self.out("fixed.pdf")
        rc, d, err = run("apply_fixes.py", self.p("bad_tagged.pdf"), fx, out)
        self.assertEqual(rc, 0, (d, err))
        self.assertTrue(all(s["status"] == "confirmed" for s in d["steps"]), d["steps"])
        self.assertEqual(sha(self.p("bad_tagged.pdf")), original)
        rc, a, _ = run("audit_pdf.py", out)
        self.assertEqual(a["checks"]["document_title"]["status"], "pass")
        self.assertEqual(a["checks"]["xmp_title"]["status"], "pass")
        self.assertEqual(a["checks"]["language"]["value"], "en-US")
        self.assertEqual(a["checks"]["display_doc_title"]["status"], "pass")
        self.assertEqual(a["checks"]["figure_alt_text"]["missing"], ["p1-f2"])
        # the existing alt text and the tree survive
        self.assertEqual(a["figures"][0]["alt"], "A bar chart of invented values")
        self.assertEqual(a["checks"]["structure_tree"]["tag_counts"], run("audit_pdf.py", self.p("bad_tagged.pdf"))[1]["checks"]["structure_tree"]["tag_counts"])
        # never claims what it did not do
        self.assertEqual(a["checks"]["pdfua_claim"]["detail"], "the file makes no PDF/UA claim")
        self.assertTrue(any("PDF/UA identifier" in x for x in d["not_done"]))

    def test_existing_alt_is_kept_unless_replacement_is_asked(self):
        out = self.out("alt-keep.pdf")
        rc, d, _ = run("apply_fixes.py", self.p("bad_tagged.pdf"), self.fixes({"alt_texts": {"p1-f1": "Replacement text for the chart."}}), out)
        self.assertEqual(rc, 3)  # nothing could be applied, nothing written
        self.assertFalse(os.path.exists(out))
        self.assertEqual(d["steps"][0]["status"], "skipped")
        out2 = self.out("alt-replace.pdf")
        rc, d, _ = run("apply_fixes.py", self.p("bad_tagged.pdf"), self.fixes({"replace_existing_alt": True, "alt_texts": {"p1-f1": "Replacement text for the chart."}}), out2)
        self.assertEqual(rc, 0)
        self.assertEqual(run("audit_pdf.py", out2)[1]["figures"][0]["alt"], "Replacement text for the chart.")

    def test_unknown_figure_and_untagged_files_fail_honestly(self):
        out = self.out("unknown.pdf")
        rc, d, _ = run("apply_fixes.py", self.p("bad_tagged.pdf"), self.fixes({"title": "Invented Title", "alt_texts": {"p9-f9": "Nothing here."}}), out)
        self.assertEqual(rc, 4)
        self.assertTrue(os.path.exists(out))
        self.assertIn("failed", [s["status"] for s in d["steps"] if s["step"] == "alt:p9-f9"])
        rc, d, _ = run("apply_fixes.py", self.p("untagged.pdf"), self.fixes({"alt_texts": {"p1-f1": "A description."}}), self.out("untagged-fixed.pdf"))
        self.assertEqual(rc, 3)
        self.assertFalse(os.path.exists(self.out("untagged-fixed.pdf")))
        self.assertIn("untagged", d["steps"][0]["detail"])

    def test_identifier_shaped_text_is_refused(self):
        for bad in ("Chart for patient MRN: 4488123", "Photo of the patient, born 01/02/1980", "Contact jane@example.invalid", "Call 415-555-0100", "SSN 123-45-6789"):
            out = self.out("id-%d.pdf" % (hash(bad) % 10**6))
            rc, d, _ = run("apply_fixes.py", self.p("bad_tagged.pdf"), self.fixes({"alt_texts": {"p2-f1": bad}}), out)
            self.assertEqual(rc, 3, bad)
            self.assertFalse(os.path.exists(out))
            self.assertIn("looks like it holds", d["steps"][0]["detail"])
        rc, d, _ = run("apply_fixes.py", self.p("bad_tagged.pdf"), self.fixes({"subject": "Notes on MRN: 99887766"}), self.out("subj.pdf"))
        self.assertEqual(rc, 3)

    def test_encrypted_files_are_refused_and_nothing_is_written(self):
        for name in ("enc_owner.pdf", "enc_user.pdf"):
            out = self.out("from-" + name)
            rc, d, _ = run("apply_fixes.py", self.p(name), self.fixes({"title": "Invented"}), out)
            self.assertEqual(rc, 3)
            self.assertFalse(os.path.exists(out))
        rc, d, _ = run("apply_fixes.py", self.p("enc_owner.pdf"), self.fixes({"title": "Invented"}), self.out("x.pdf"))
        self.assertIn("restrictions", d["reason"])

    def test_output_rules(self):
        fx = self.fixes({"title": "Invented Title Here"})
        existing = self.out("exists.pdf")
        with open(existing, "wb") as fh:
            fh.write(b"keep me")
        rc, d, _ = run("apply_fixes.py", self.p("bad_tagged.pdf"), fx, existing)
        self.assertEqual(rc, 3)
        with open(existing, "rb") as fh:
            self.assertEqual(fh.read(), b"keep me")
        link = self.out("outlink.pdf")
        os.symlink(self.out("elsewhere.pdf"), link)
        rc, d, _ = run("apply_fixes.py", self.p("bad_tagged.pdf"), fx, link)
        self.assertEqual(rc, 3)
        self.assertFalse(os.path.exists(self.out("elsewhere.pdf")))
        rc, d, _ = run("apply_fixes.py", self.p("bad_tagged.pdf"), fx, self.p("bad_tagged.pdf"))
        self.assertEqual(rc, 3)
        rc, d, _ = run("apply_fixes.py", self.p("bad_tagged.pdf"), fx, self.out("noext"))
        self.assertEqual(rc, 3)
        rc, d, _ = run("apply_fixes.py", self.p("bad_tagged.pdf"), fx, os.path.join(self.dir, "nofolder", "o.pdf"))
        self.assertEqual(rc, 3)

    def test_fixes_file_is_validated(self):
        for bad in ({"set_pdfua": True}, {"set_tagged": True}, {"language": "not a tag!"}, {"title": ""}, {"alt_texts": {"figure one": "x"}},
                    {"display_doc_title": "yes"}, {"alt_texts": {"p1-f1": "x" * 501}}):
            rc, d, _ = run("apply_fixes.py", self.p("bad_tagged.pdf"), self.fixes(bad), self.out("v-%d.pdf" % (hash(json.dumps(bad)) % 10**6)))
            self.assertEqual(rc, 3, bad)

    def test_existing_xmp_title_is_replaced_and_pdfua_is_not_added(self):
        out = self.out("xmp.pdf")
        rc, d, _ = run("apply_fixes.py", self.p("good.pdf"), self.fixes({"title": "A Better Invented Title"}), out)
        self.assertEqual(rc, 0, d)
        a = run("audit_pdf.py", out)[1]
        self.assertEqual(a["checks"]["xmp_title"]["value"], "A Better Invented Title")
        self.assertEqual(a["checks"]["pdfua_claim"]["detail"], "the file makes no PDF/UA claim")

    def test_hostile_xmp_is_not_expanded(self):
        make_fixtures.write_all(self.dir)
        data = make_fixtures.make(lang="en", xmp_title="x").replace(b"<x:xmpmeta", b"<!DOCTYPE a [<!ENTITY e 'boom'>]><x:xmpmeta")
        bad = self.out("xxe.pdf")
        with open(bad, "wb") as fh:
            fh.write(data)
        rc, a, _ = run("audit_pdf.py", bad)
        self.assertEqual(rc, 0)
        self.assertEqual(a["checks"]["xmp_title"]["status"], "warn")
        rc, d, _ = run("apply_fixes.py", bad, self.fixes({"title": "Invented Title"}), self.out("xxe-fixed.pdf"))
        self.assertIn("failed", [s["status"] for s in d["steps"] if s["step"] == "xmp_title"])


class StaticTests(unittest.TestCase):
    def test_scripts_use_no_network_shell_or_eval(self):
        banned = ("import socket", "urllib", "requests", "http.client", "subprocess", "os.system", "eval(", "exec(", "pickle", "shell=True")
        for name in ("a11y_common.py", "audit_pdf.py", "apply_fixes.py"):
            with open(os.path.join(SCRIPTS, name)) as fh:
                text = fh.read()
            for b in banned:
                self.assertNotIn(b, text, f"{name} contains {b}")

    def test_lock_file_pins_pypdf_with_a_hash(self):
        with open(os.path.join(SCRIPTS, "requirements.lock")) as fh:
            text = fh.read()
        self.assertIn("pypdf==7.2.0", text)
        self.assertIn("--hash=sha256:", text)


if __name__ == "__main__":
    unittest.main()

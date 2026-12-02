#!/usr/bin/env python3
"""Self test for blind_residue_scan.py and declared_limits_check.py.

Builds invented fixtures in a temporary folder, runs both tools as separate
processes and asserts their statuses and exit codes. Offline, standard library
only. Run:  python3 -I selftest_venue_tools.py
"""

import json
import os
import subprocess
import sys
import tempfile
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SCAN = os.path.join(HERE, "blind_residue_scan.py")
LIMITS = os.path.join(HERE, "declared_limits_check.py")

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def docx(path, creator="", modified="", paras=("Title: Gene study",), ins_author=None, comment_author=None, dtd=False):
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paras)
    if ins_author:
        body += f'<w:p><w:ins w:id="1" w:author="{ins_author}"><w:r><w:t>added</w:t></w:r></w:ins></w:p>'
    doc = f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>'
    core = (
        '<?xml version="1.0" encoding="UTF-8"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties/" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f"<dc:creator>{creator}</dc:creator><cp:lastModifiedBy>{modified}</cp:lastModifiedBy></cp:coreProperties>"
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", doc)
        z.writestr("docProps/core.xml", core)
        if comment_author:
            z.writestr("word/comments.xml", f'<w:comments xmlns:w="{W}"><w:comment w:id="0" w:author="{comment_author}" w:initials="RR"><w:p/></w:comment></w:comments>')
        if dtd:
            z.writestr("word/footnotes.xml", '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><w:footnotes xmlns:w="%s">&a;</w:footnotes>' % W)


def pdf(path, author=None, xmp_author=None, compress=False, encrypt=False):
    info = f"<< /Title (T) /Author ({author}) >>" if author else "<< /Title (T) >>"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>", b"<< /Type /Page /Parent 2 0 R >>"]
    out = b"%PDF-1.7\n"
    if compress:
        # the Info dictionary sits inside a compressed stream, as in a PDF saved with object streams
        body = zlib.compress(info.encode())
        out += b"4 0 obj\n<< /Type /ObjStm /Filter /FlateDecode /Length %d >>\nstream\n" % len(body) + body + b"\nendstream\nendobj\n"
    else:
        out += b"4 0 obj\n" + info.encode() + b"\nendobj\n"
    for i, o in enumerate(objs, 1):
        out += b"%d 0 obj\n" % (i + 4) + o + b"\nendobj\n"
    if xmp_author:
        x = ('<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
             '<rdf:Description xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:creator><rdf:Seq>'
             f"<rdf:li>{xmp_author}</rdf:li></rdf:Seq></dc:creator></rdf:Description></rdf:RDF></x:xmpmeta>").encode()
        out += b"9 0 obj\n<< /Type /Metadata /Length %d >>\nstream\n" % len(x) + x + b"\nendstream\nendobj\n"
    if encrypt:
        out += b"trailer\n<< /Encrypt 12 0 R >>\n"
    open(path, "wb").write(out + b"%%EOF\n")


def run(script, *args):
    p = subprocess.run([sys.executable, "-I", script, *args, "--json"], capture_output=True, text=True, timeout=60)
    try:
        return p.returncode, json.loads(p.stdout)
    except ValueError:
        return p.returncode, {"stderr": p.stderr, "stdout": p.stdout}


def status(report, fi, cid):
    for c in report["files"][fi]["checks"]:
        if c["id"] == cid:
            return c["status"]
    raise AssertionError(f"no check {cid}")


def main():
    failures = []

    def expect(cond, msg):
        if not cond:
            failures.append(msg)
            print("FAIL", msg)

    with tempfile.TemporaryDirectory() as d:
        p = lambda n: os.path.join(d, n)
        # identified docx: creator, tracked change, comment, ack heading, self citation
        docx(p("Roe_manuscript.docx"), creator="Jane Roe", modified="J Roe", ins_author="Jane Roe", comment_author="Alex Kim",
             paras=("Title: Gene study", "Abstract", "We previously showed that genes matter.", "Acknowledgements", "Thanks to Jane Roe."))
        rc, r = run(SCAN, p("Roe_manuscript.docx"), "--names", "Jane Roe;Alex Kim")
        expect(rc == 1, f"identified docx should exit 1, got {rc}")
        for cid in ("docx_core_properties", "docx_revision_and_comment_authors", "acknowledgements", "self_citation_phrasing", "author_names_in_text", "author_names_in_file_name"):
            expect(status(r, 0, cid) == "found", f"{cid} should be found")
        # clean docx
        docx(p("blind.docx"), creator="", modified="Anonymous", paras=("Title: Gene study", "Abstract", "Genes matter.", "Methods", "We did things."))
        rc, r = run(SCAN, p("blind.docx"), "--names", "Jane Roe;Alex Kim")
        expect(rc == 0, f"clean docx should exit 0, got {rc}: {r}")
        expect(status(r, 0, "docx_core_properties") == "clean", "clean core")
        # no names supplied -> not_checked, exit 3
        rc, r = run(SCAN, p("blind.docx"))
        expect(rc == 3 and status(r, 0, "author_names_in_text") == "not_checked", "no names means not_checked and exit 3")
        # people.xml residue (w15:author, w15:userId) with no tracked change left
        docx(p("people.docx"), paras=("Title: x",))
        with zipfile.ZipFile(p("people.docx"), "a") as z:
            z.writestr("word/people.xml", '<w15:people xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml"><w15:person w15:author="Jane Roe"><w15:presenceInfo w15:providerId="None" w15:userId="Jane Roe"/></w15:person></w15:people>')
        rc, r = run(SCAN, p("people.docx"))
        expect(rc == 1 and status(r, 0, "docx_revision_and_comment_authors") == "found", "people.xml author must be found")
        # DTD part is refused and reported, never clean
        docx(p("dtd.docx"), dtd=True, paras=("Title: x",))
        rc, r = run(SCAN, p("dtd.docx"), "--names", "Jane Roe")
        expect(status(r, 0, "docx_revision_and_comment_authors") == "not_checked", "a DTD part must be not_checked")
        expect(rc in (3,), f"DTD docx should exit 3, got {rc}")
        # zip with a huge expansion ratio is refused whole
        with zipfile.ZipFile(p("bomb.docx"), "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("word/document.xml", b"a" * (30 * 1024 * 1024))
        rc, r = run(SCAN, p("bomb.docx"))
        expect(status(r, 0, "docx_core_properties") == "not_checked", "ratio guard should refuse the archive")
        # pdf: plain, compressed and XMP
        pdf(p("a.pdf"), author="Jane Roe", xmp_author="Jane Roe")
        rc, r = run(SCAN, p("a.pdf"), "--names", "Jane Roe")
        expect(rc == 1 and status(r, 0, "pdf_info_author") == "found" and status(r, 0, "pdf_xmp_authors") == "found", "plain pdf author and xmp found")
        pdf(p("b.pdf"), author="Jane Roe", compress=True)
        rc, r = run(SCAN, p("b.pdf"))
        expect(status(r, 0, "pdf_info_author") == "found", "author inside a compressed stream is found")
        pdf(p("c.pdf"))
        rc, r = run(SCAN, p("c.pdf"))
        expect(status(r, 0, "pdf_info_author") == "clean" and status(r, 0, "acknowledgements") == "not_checked", "clean pdf: metadata clean, text not checked")
        pdf(p("e.pdf"), encrypt=True)
        rc, r = run(SCAN, p("e.pdf"))
        expect(status(r, 0, "pdf_info_author") == "not_checked", "encrypted pdf is not_checked")
        # an XMP packet with a DTD is refused and reported, never clean
        open(p("d.pdf"), "wb").write(b"%PDF-1.7\n9 0 obj\n<< /Type /Metadata >>\nstream\n<x:xmpmeta xmlns:x=\"adobe:ns:meta/\"><!DOCTYPE a [<!ENTITY b \"c\">]></x:xmpmeta>\nendstream\nendobj\n")
        rc, r = run(SCAN, p("d.pdf"))
        expect(status(r, 0, "pdf_xmp_authors") == "not_checked", "an XMP packet with a DTD must be not_checked")
        # an XMP packet with a default-namespace root and another prefix is still read
        for name, root in (("x1.pdf", "xmpmeta"), ("x2.pdf", "meta:xmpmeta")):
            body = ('<%s xmlns="adobe:ns:meta/" xmlns:meta="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
                    '<rdf:Description xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:creator><rdf:Seq><rdf:li>Jane Roe</rdf:li></rdf:Seq></dc:creator>'
                    '</rdf:Description></rdf:RDF></%s>' % (root, root)).encode()
            open(p(name), "wb").write(b"%PDF-1.7\n9 0 obj\n<< /Type /Metadata >>\nstream\n" + body + b"\nendstream\nendobj\n")
            rc, r = run(SCAN, p(name), "--names", "Jane Roe")
            expect(status(r, 0, "pdf_xmp_authors") == "found", f"{root} root xmp author must be found")
        open(p("x3.pdf"), "wb").write(b"%PDF-1.7\n9 0 obj\nstream\n<?xpacket begin?> dc:creator Jane Roe garbled\nendstream\nendobj\n")
        rc, r = run(SCAN, p("x3.pdf"))
        expect(status(r, 0, "pdf_xmp_authors") == "not_checked", "unparsed xmp text must be not_checked")
        # a hex-encoded Info author is decoded
        open(p("h.pdf"), "wb").write(b"%PDF-1.7\n4 0 obj\n<< /Author <FEFF004A0061006E0065> >>\nendobj\n")
        rc, r = run(SCAN, p("h.pdf"))
        expect(status(r, 0, "pdf_info_author") == "found" and "Jane" in json.dumps(r), "hex author decoded")
        # pairing
        rc, r = run(SCAN, p("Roe_manuscript.docx"), "--double-blind")
        expect(r["pairing"]["status"] == "found", "double-blind with no variant is a finding")
        rc, r = run(SCAN, p("blind.docx"), "--double-blind", "--anonymized-variant", p("blind.docx"))
        expect(r["pairing"]["status"] in ("clean", "found"), "pairing runs")
        # declared limits
        open(p("m.md"), "w").write("Title: A short title\n\nAbstract\n" + "word " * 30 + "\n\nKeywords: a, b, c\n\nIntroduction\n" + "word " * 500 + "\n\nReferences\n1. x\n")
        json.dump({"abstract_words_max": 25, "main_words_max": 1000, "keywords_max": 5, "title_chars_max": 50}, open(p("lim.json"), "w"))
        rc, r = run(LIMITS, p("m.md"), "--limits", p("lim.json"))
        res = {x["limit"]: x["status"] for x in r["results"]}
        expect(rc == 1 and res["abstract_words_max"] == "fail" and res["main_words_max"] == "pass" and res["keywords_max"] == "pass", f"limits: {res} rc={rc}")
        json.dump({"pages_max": 5}, open(p("lim2.json"), "w"))
        rc, r = run(LIMITS, p("m.md"), "--limits", p("lim2.json"))
        expect(rc == 3 and r["results"][0]["status"] == "not_checked", "pages on a text file is not_checked")
        rc, r = run(LIMITS, p("c.pdf"), "--limits", p("lim2.json"))
        expect(r["results"][0]["status"] in ("pass", "not_checked"), "pdf pages answer")
        json.dump({"abstract_word_max": 5}, open(p("lim3.json"), "w"))
        rc, r = run(LIMITS, p("m.md"), "--limits", p("lim3.json"))
        expect(rc == 2, "an unknown limit key is an error")
        open(p("n.md"), "w").write("just text\n")
        json.dump({"abstract_words_max": 250}, open(p("lim4.json"), "w"))
        rc, r = run(LIMITS, p("n.md"), "--limits", p("lim4.json"))
        expect(rc == 3 and r["results"][0]["status"] == "not_checked", "a missing Abstract heading is not_checked")
    with tempfile.TemporaryDirectory() as d:
        p = lambda n: os.path.join(d, n)
        # a structured abstract is counted whole, not cut at its first subheading
        sub = "Title: T\n\nAbstract\nBackground\n" + "word " * 100 + "\nMethods\n" + "word " * 100 + "\nResults\n" + "word " * 100 + "\n\nKeywords: a, b\n\nIntroduction\n" + "word " * 50 + "\n\nReferences\n1. x\n"
        open(p("s.md"), "w").write(sub)
        json.dump({"abstract_words_max": 250, "main_words_max": 1000}, open(p("sl.json"), "w"))
        rc, r = run(LIMITS, p("s.md"), "--limits", p("sl.json"))
        res = {x["limit"]: x for x in r["results"]}
        expect(rc == 1 and res["abstract_words_max"]["status"] == "fail" and "30" in res["abstract_words_max"]["detail"], f"structured abstract should fail at about 300 words: {res}")
        # no Keywords or Introduction after subheadings: the end is unknown, so not_checked
        open(p("s2.md"), "w").write("Title: T\n\nAbstract\nBackground\n" + "word " * 100 + "\nMethods\n" + "word " * 100 + "\n\nReferences\n1. x\n")
        rc, r = run(LIMITS, p("s2.md"), "--limits", p("sl.json"))
        expect(all(x["status"] == "not_checked" for x in r["results"]), "ambiguous abstract end must be not_checked")
    with tempfile.TemporaryDirectory() as d:
        p = lambda n: os.path.join(d, n)
        # an unreadable header/footnote part must not read as clean for supplied names
        docx(p("dtdfoot.docx"), creator="", modified="Anonymous", paras=("Title: Gene study", "Abstract", "Genes matter."), dtd=True)
        rc, r = run(SCAN, p("dtdfoot.docx"), "--names", "Jane Roe")
        expect(status(r, 0, "author_names_in_headers_footnotes_comments") == "not_checked", "refused footnote part must be not_checked, not clean")
        # plain abstract, unknown heading, no Keywords: the end is a guess, never a fail
        open(p("u.md"), "w").write("Title: T\n\nAbstract\n" + "word " * 300 + "\n\nMotivation and scope\n" + "word " * 50 + "\n\nReferences\n1. x\n")
        json.dump({"abstract_words_max": 250}, open(p("ul.json"), "w"))
        rc, r = run(LIMITS, p("u.md"), "--limits", p("ul.json"))
        expect(rc == 3 and r["results"][0]["status"] == "not_checked", f"unknown heading after abstract must be not_checked: {r}")
    if failures:
        print(f"{len(failures)} failures")
        return 1
    print("all venue tool checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

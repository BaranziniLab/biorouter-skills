"""Builds small invented Word, Excel, PowerPoint and PDF files for the tests.
Standard library only. Every name, author, address and value here is made up."""

import struct
import zipfile
import zlib

HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
CORE_REL = "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties"
W_NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml"')
S_NS = ('xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
P_NS = ('xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
TYPES = {
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml",
    "docm": "application/vnd.ms-word.document.macroEnabled.main+xml",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml",
    "sheet": "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml",
    "slide": "application/vnd.openxmlformats-officedocument.presentationml.slide+xml",
    "xml": "application/xml",
}


class Pkg:
    def __init__(self):
        self.parts = {}
        self.types = {}
        self.rels = {}
        self.raw = []

    def part(self, name, data, ctype="xml"):
        self.parts[name] = data.encode("utf-8") if isinstance(data, str) else data
        self.types[name] = TYPES.get(ctype, ctype)
        return self

    def rel(self, source, rtype, target, external=False, rid=None):
        items = self.rels.setdefault(source, [])
        rid = rid or "rId%d" % (len(items) + 1)
        items.append((rid, rtype if rtype.startswith("http") else REL + rtype, target, external))
        return rid

    def save(self, path):
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            types = "".join('<Override PartName="/%s" ContentType="%s"/>' % (n, t) for n, t in self.types.items())
            z.writestr("[Content_Types].xml", HEAD + (
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>%s</Types>' % types))
            for source, items in self.rels.items():
                if source:
                    folder, _, base = source.rpartition("/")
                    name = "%s/_rels/%s.rels" % (folder, base)
                else:
                    name = "_rels/.rels"
                body = "".join('<Relationship Id="%s" Type="%s" Target="%s"%s/>' % (
                    rid, t, target.replace("&", "&amp;").replace('"', "&quot;"), ' TargetMode="External"' if ext else "")
                    for rid, t, target, ext in items)
                z.writestr(name, HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>' % body)
            for name, data in self.parts.items():
                z.writestr(name, data)
            for name, data in self.raw:
                z.writestr(name, data)
        return path


def patch_zip(path, member, local=None, central=None):
    """Rewrite header fields of one member in place, as a damaged or crafted file
    would carry them. local and central map a field ("flags", "usize") to a new
    value; "flags" is OR'd into the field. zipfile writes consistent headers, so
    the tests need this to build the inconsistent ones."""
    with open(path, "rb") as fh:
        data = bytearray(fh.read())
    with zipfile.ZipFile(path) as z:
        info = z.getinfo(member)
    offsets = {"flags": (6, "<H"), "usize": (22, "<L")}
    for field, value in (local or {}).items():
        at, fmt = offsets[field]
        at += info.header_offset
        if field == "flags":
            value |= struct.unpack_from(fmt, data, at)[0]
        struct.pack_into(fmt, data, at, value)
    end = data.rfind(b"PK\x05\x06")
    cd_size, cd_offset = struct.unpack_from("<LL", data, end + 12)
    at = cd_offset
    central_offsets = {"flags": (8, "<H"), "usize": (24, "<L")}
    while at < cd_offset + cd_size:
        name_len, extra_len, comment_len = struct.unpack_from("<HHH", data, at + 28)
        name = bytes(data[at + 46:at + 46 + name_len]).decode("utf-8")
        if name == member:
            for field, value in (central or {}).items():
                off, fmt = central_offsets[field]
                if field == "flags":
                    value |= struct.unpack_from(fmt, data, at + off)[0]
                struct.pack_into(fmt, data, at + off, value)
        at += 46 + name_len + extra_len + comment_len
    with open(path, "wb") as fh:
        fh.write(bytes(data))
    return path


def core(creator="Ada Example"):
    return HEAD + ('<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                   'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/">'
                   '<dc:creator>%s</dc:creator><dcterms:modified>2026-01-01T00:00:00Z</dcterms:modified>'
                   '</cp:coreProperties>' % creator)


def para(text, preserve=False):
    space = ' xml:space="preserve"' if preserve else ""
    return "<w:p><w:r><w:t%s>%s</w:t></w:r></w:p>" % (space, text)


def word(body, macro=False, with_core=False):
    """A Word package with `body` as the inside of w:body."""
    pkg = Pkg()
    pkg.part("word/document.xml", HEAD + "<w:document %s><w:body>%s</w:body></w:document>" % (W_NS, body),
             "docm" if macro else "docx")
    pkg.rel("", "officeDocument", "word/document.xml")
    if with_core:
        pkg.part("docProps/core.xml", core())
        pkg.rel("", CORE_REL, "docProps/core.xml")
    return pkg


def add_comments(pkg, comments):
    """comments: [(id, author, text)]"""
    body = "".join('<w:comment w:id="%s" w:author="%s"><w:p><w:r><w:t>%s</w:t></w:r></w:p></w:comment>' % c
                   for c in comments)
    pkg.part("word/comments.xml", HEAD + "<w:comments %s>%s</w:comments>" % (W_NS, body))
    pkg.rel("word/document.xml", "comments", "comments.xml")
    return pkg


def add_settings(pkg, template_target=None, external=True):
    pkg.part("word/settings.xml", HEAD + "<w:settings %s><w:zoom w:percent=\"100\"/></w:settings>" % W_NS)
    pkg.rel("word/document.xml", "settings", "settings.xml")
    if template_target:
        pkg.rel("word/settings.xml", "attachedTemplate", template_target, external=external)
    return pkg


def workbook(sheets, defined_names="", extra_sheet_xml=None):
    """sheets: [(name, sheet_data_xml, state)]"""
    pkg = Pkg()
    entries = []
    for i, (name, data, state) in enumerate(sheets, 1):
        rid = pkg.rel("xl/workbook.xml", "worksheet", "worksheets/sheet%d.xml" % i)
        st = ' state="%s"' % state if state else ""
        entries.append('<sheet name="%s" sheetId="%d"%s r:id="%s"/>' % (name, i, st, rid))
        tail = (extra_sheet_xml or {}).get(i, "")
        pkg.part("xl/worksheets/sheet%d.xml" % i,
                 HEAD + "<worksheet %s><sheetData>%s</sheetData>%s</worksheet>" % (S_NS, data, tail), "sheet")
    names = "<definedNames>%s</definedNames>" % defined_names if defined_names else ""
    pkg.part("xl/workbook.xml", HEAD + "<workbook %s><sheets>%s</sheets>%s</workbook>" % (S_NS, "".join(entries), names), "xlsx")
    pkg.rel("", "officeDocument", "xl/workbook.xml")
    return pkg


def cell(ref, value=None, formula=None, kind=None):
    t = ' t="%s"' % kind if kind else ""
    f = "<f>%s</f>" % formula if formula is not None else ""
    v = "<v>%s</v>" % value if value is not None else ""
    return '<c r="%s"%s>%s%s</c>' % (ref, t, f, v)


def shape(sid, x, y, cx, cy, text="Invented heading", size=None):
    """One text box; `sid` is its shape id (1 is the slide's own group)."""
    sz = ' sz="%d"' % size if size else ""
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="Box %d"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm></p:spPr>'
            '<p:txBody><a:bodyPr/><a:p><a:r><a:rPr lang="en-US"%s/><a:t>%s</a:t></a:r></a:p></p:txBody></p:sp>'
            % (sid, sid, x, y, cx, cy, sz, text))


def deck(slides, notes_for=()):
    """slides: [(shapes_xml, hidden)]; a 10 by 7.5 inch slide."""
    pkg = Pkg()
    ids = []
    for i, (shapes, hidden) in enumerate(slides, 1):
        rid = pkg.rel("ppt/presentation.xml", "slide", "slides/slide%d.xml" % i)
        ids.append('<p:sldId id="%d" r:id="%s"/>' % (255 + i, rid))
        show = ' show="0"' if hidden else ""
        pkg.part("ppt/slides/slide%d.xml" % i, HEAD + (
            '<p:sld %s%s><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr/>%s</p:spTree></p:cSld></p:sld>' % (P_NS, show, shapes)), "slide")
        if i in notes_for:
            pkg.part("ppt/notesSlides/notesSlide%d.xml" % i, HEAD + '<p:notes %s><p:cSld><p:spTree/></p:cSld></p:notes>' % P_NS)
            pkg.rel("ppt/slides/slide%d.xml" % i, "notesSlide", "../notesSlides/notesSlide%d.xml" % i)
    pkg.part("ppt/presentation.xml", HEAD + (
        '<p:presentation %s><p:sldIdLst>%s</p:sldIdLst><p:sldSz cx="9144000" cy="6858000"/></p:presentation>'
        % (P_NS, "".join(ids))), "pptx")
    pkg.rel("", "officeDocument", "ppt/presentation.xml")
    return pkg


def pdf(path, objects, trailer=b"", updates=0, stream_objects=None):
    """objects: list of dictionary bodies (bytes), numbered from 1. stream_objects:
    list of dictionary bodies packed into one Flate object stream."""
    out = [b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n"]
    n = 0
    for body in objects:
        n += 1
        out.append(b"%d 0 obj\n%s\nendobj\n" % (n, body))
    if stream_objects:
        header, blob = [], b""
        for body in stream_objects:
            n += 1
            header.append(b"%d %d" % (n, len(blob)))
            blob += body + b"\n"
        head = b" ".join(header) + b"\n"
        packed = zlib.compress(head + blob)
        n += 1
        out.append(b"%d 0 obj\n<< /Type /ObjStm /N %d /First %d /Filter /FlateDecode /Length %d >>\nstream\n%s\nendstream\nendobj\n"
                   % (n, len(stream_objects), len(head), len(packed), packed))
    out.append(b"trailer\n<< /Root 1 0 R %s >>\nstartxref\n0\n%%%%EOF\n" % trailer)
    for _ in range(updates):
        out.append(b"trailer\n<< /Root 1 0 R >>\nstartxref\n0\n%%EOF\n")
    with open(path, "wb") as fh:
        fh.write(b"".join(out))
    return path


def raw_pdf(path, body, trailer=b"<< /Root 1 0 R >>"):
    """A PDF whose objects are `body` exactly as given, with a header and a trailer
    and no cross-reference table, which the check does not need."""
    with open(path, "wb") as fh:
        fh.write(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n" + body + b"\ntrailer\n" + trailer + b"\nstartxref\n0\n%%EOF\n")
    return path


def stream_object(number, dictionary, body, length=None):
    """One stream object; `length` overrides the /Length written into `dictionary`."""
    stated = len(body) if length is None else length
    return (b"%d 0 obj\n<< %s /Length %s >>\nstream\n" % (number, dictionary, str(stated).encode())
            + body + b"\nendstream\nendobj\n")


CATALOG = b"<< /Type /Catalog /Pages 2 0 R >>"
PAGES = b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>"
PAGE = b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>"

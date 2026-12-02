"""Shared, standard-library readers for the venue checks in this folder.

Written for Biorouter by the Baranzini Lab. Nothing here makes a network call,
runs a subprocess or writes a file. Every reader is bounded: a file, a zip
entry, an inflated stream and an XML part each have a size limit, and a limit
that is hit is reported to the caller as "not read", never as "clean".
"""

from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib

MAX_FILE_BYTES = 100 * 1024 * 1024
MAX_ZIP_ENTRIES = 2000
MAX_PART_BYTES = 25 * 1024 * 1024
MAX_ZIP_TOTAL_BYTES = 200 * 1024 * 1024
MAX_ZIP_RATIO = 200
MAX_INFLATED_STREAM = 20 * 1024 * 1024
MAX_INFLATED_TOTAL = 200 * 1024 * 1024

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
DC_NS = "http://purl.org/dc/elements/1.1/"
CP_NS = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties/"
PDF_NS = "http://ns.adobe.com/pdf/1.3/"
RDF_NS = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"


class NotRead(Exception):
    """A part could not be read safely. The message says why."""


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_file(path: str) -> bytes:
    import os

    try:
        size = os.path.getsize(path)
    except OSError as exc:
        raise NotRead(f"cannot read the file: {exc.strerror}") from exc
    if size > MAX_FILE_BYTES:
        raise NotRead(f"file is {size} bytes, above the {MAX_FILE_BYTES} byte limit")
    with open(path, "rb") as handle:
        return handle.read()


# ---------------------------------------------------------------- XML


def parse_xml(data: bytes, label: str) -> ET.Element:
    """Parse an XML part after refusing any document type declaration.

    The standard parser expands internal entities, so a small file can ask for
    gigabytes. Word and XMP files never need a DTD, so a part that carries one
    is refused whole.
    """
    if len(data) > MAX_PART_BYTES:
        raise NotRead(f"{label} is above the {MAX_PART_BYTES} byte part limit")
    if data[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\x00" in data[:256]:
        raise NotRead(f"{label} is not UTF-8 and was refused, because a DTD could not be ruled out")
    probe = data.upper()
    if b"<!DOCTYPE" in probe or b"<!ENTITY" in probe:
        raise NotRead(f"{label} declares a DTD or an entity and was refused")
    try:
        return ET.fromstring(data)
    except ET.ParseError as exc:
        raise NotRead(f"{label} is not well-formed XML ({exc})") from exc


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def ns_of(tag: str) -> str:
    return tag[1:].split("}", 1)[0] if tag.startswith("{") else ""


# ---------------------------------------------------------------- DOCX


class Docx:
    """A bounded, read-only view of a .docx archive. Nothing is extracted to disk."""

    def __init__(self, data: bytes):
        import io

        try:
            self.zf = zipfile.ZipFile(io.BytesIO(data))
        except zipfile.BadZipFile as exc:
            raise NotRead("not a readable zip archive") from exc
        infos = self.zf.infolist()
        if len(infos) > MAX_ZIP_ENTRIES:
            raise NotRead(f"archive has {len(infos)} entries, above the {MAX_ZIP_ENTRIES} limit")
        total = 0
        for info in infos:
            total += info.file_size
            if info.compress_size and info.file_size / info.compress_size > MAX_ZIP_RATIO:
                raise NotRead(f"entry {info.filename!r} expands more than {MAX_ZIP_RATIO} times")
        if total > MAX_ZIP_TOTAL_BYTES:
            raise NotRead(f"archive expands to {total} bytes, above the {MAX_ZIP_TOTAL_BYTES} limit")
        self.names = {info.filename for info in infos}

    def part(self, name: str) -> bytes | None:
        if name not in self.names:
            return None
        info = self.zf.getinfo(name)
        if info.file_size > MAX_PART_BYTES:
            raise NotRead(f"{name} is above the {MAX_PART_BYTES} byte part limit")
        with self.zf.open(info) as handle:
            data = handle.read(MAX_PART_BYTES + 1)
        if len(data) > MAX_PART_BYTES:
            raise NotRead(f"{name} is above the {MAX_PART_BYTES} byte part limit")
        return data

    def word_parts(self) -> list[str]:
        return sorted(n for n in self.names if n.startswith("word/") and n.endswith(".xml"))


def docx_paragraphs(root: ET.Element, include_deleted: bool) -> list[str]:
    """Paragraph texts in reading order. Deleted runs are included only when asked for."""
    w = "{%s}" % W_NS
    deleting = (w + "del", w + "moveFrom")

    def collect(node: ET.Element, parts: list[str], in_deleted: bool) -> None:
        for child in node:
            if child.tag in deleting:
                collect(child, parts, True)
                continue
            if child.tag == w + "t" and (include_deleted or not in_deleted):
                parts.append(child.text or "")
            elif child.tag == w + "delText" and include_deleted:
                parts.append(child.text or "")
            elif child.tag == w + "tab":
                parts.append("\t")
            collect(child, parts, in_deleted)

    paragraphs: list[str] = []
    for p in root.iter(w + "p"):
        parts: list[str] = []
        collect(p, parts, False)
        paragraphs.append("".join(parts))
    return paragraphs


# ---------------------------------------------------------------- PDF

_STREAM_RE = re.compile(rb"stream\r?\n(.*?)endstream", re.S)


def pdf_text_views(data: bytes) -> tuple[list[bytes], dict]:
    """Return the raw file plus every inflated Flate stream, and what was skipped."""
    views: list[bytes] = [data]
    info = {"streams": 0, "inflated": 0, "other_filter": 0, "truncated": 0, "failed": 0, "total_budget_hit": False}
    total = 0
    for match in _STREAM_RE.finditer(data):
        info["streams"] += 1
        head = data[max(0, match.start() - 400) : match.start()]
        dict_start = head.rfind(b"<<")
        dictionary = head[dict_start:] if dict_start >= 0 else head
        if b"/FlateDecode" not in dictionary and b"/Fl " not in dictionary:
            if b"/Filter" in dictionary:
                info["other_filter"] += 1
            continue
        body = match.group(1)
        try:
            inflater = zlib.decompressobj()
            out = inflater.decompress(body, MAX_INFLATED_STREAM)
            if inflater.unconsumed_tail:
                info["truncated"] += 1
        except zlib.error:
            info["failed"] += 1
            continue
        total += len(out)
        if total > MAX_INFLATED_TOTAL:
            info["total_budget_hit"] = True
            break
        info["inflated"] += 1
        views.append(out)
    return views, info


def decode_pdf_string(raw: bytes, hex_form: bool) -> str:
    if hex_form:
        digits = re.sub(rb"\s+", b"", raw)
        if len(digits) % 2:
            digits += b"0"
        try:
            value = bytes.fromhex(digits.decode("ascii"))
        except ValueError:
            return ""
    else:
        out = bytearray()
        i = 0
        while i < len(raw):
            c = raw[i]
            if c == 0x5C and i + 1 < len(raw):  # backslash
                i += 1
                n = raw[i]
                simple = {ord("n"): 10, ord("r"): 13, ord("t"): 9, ord("b"): 8, ord("f"): 12}
                if n in simple:
                    out.append(simple[n])
                elif 0x30 <= n <= 0x37:
                    octal = bytes([n])
                    while len(octal) < 3 and i + 1 < len(raw) and 0x30 <= raw[i + 1] <= 0x37:
                        i += 1
                        octal += bytes([raw[i]])
                    out.append(int(octal, 8) & 0xFF)
                elif n in (10, 13):
                    pass
                else:
                    out.append(n)
            else:
                out.append(c)
            i += 1
        value = bytes(out)
    if value.startswith(b"\xfe\xff"):
        return value[2:].decode("utf-16-be", "replace")
    if value.startswith(b"\xff\xfe"):
        return value[2:].decode("utf-16-le", "replace")
    return value.decode("utf-8", "replace") if _is_utf8(value) else value.decode("latin-1")


def _is_utf8(value: bytes) -> bool:
    try:
        value.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


_AUTHOR_RE = re.compile(rb"/Author\s*(?:\(((?:\\.|[^\\()]|\((?:\\.|[^\\()])*\))*)\)|<([0-9A-Fa-f\s]*)>)", re.S)


def pdf_info_authors(views: list[bytes]) -> list[str]:
    found: list[str] = []
    for view in views:
        for m in _AUTHOR_RE.finditer(view):
            if m.group(1) is not None:
                text = decode_pdf_string(m.group(1), False)
            else:
                text = decode_pdf_string(m.group(2) or b"", True)
            text = text.strip()
            if text and text not in found:
                found.append(text)
    return found


_XMP_RE = re.compile(rb"<((?:[A-Za-z_][\w.-]*:)?xmpmeta)\b.*?</\1\s*>", re.S)


def pdf_xmp_packets(views: list[bytes]) -> list[bytes]:
    packets: list[bytes] = []
    for view in views:
        for m in _XMP_RE.finditer(view):
            if m.group(0) not in packets:
                packets.append(m.group(0))
    return packets


def pdf_xmp_unparsed(views: list[bytes]) -> bool:
    """True when a view mentions XMP or dc:creator text but no packet was recognised."""
    if pdf_xmp_packets(views):
        return False
    return any(b"dc:creator" in v or b"xpacket" in v or b"xmpmeta" in v for v in views)


def xmp_author_values(packet: bytes) -> list[tuple[str, str]]:
    """(field, value) pairs from dc:creator, dc:contributor and pdf:Author."""
    root = parse_xml(packet, "an XMP packet")
    wanted = {(DC_NS, "creator"), (DC_NS, "contributor"), (PDF_NS, "Author")}
    values: list[tuple[str, str]] = []
    for element in root.iter():
        key = (ns_of(element.tag), local(element.tag))
        if key in wanted:
            texts = [e.text.strip() for e in element.iter("{%s}li" % RDF_NS) if e.text and e.text.strip()]
            if not texts and element.text and element.text.strip():
                texts = [element.text.strip()]
            for t in texts:
                values.append((f"{local(element.tag)}", t))
        for attr, val in element.attrib.items():
            akey = (ns_of(attr), local(attr))
            if akey in wanted and val.strip():
                values.append((local(attr), val.strip()))
    return values


def pdf_is_encrypted(data: bytes) -> bool:
    return re.search(rb"/Encrypt\s*(?:\d+\s+\d+\s+R|<<)", data) is not None


def pdf_page_count(views: list[bytes]) -> tuple[int | None, str]:
    """A page count only when two independent readings of the page tree agree."""
    leaf = 0
    for view in views:
        leaf += len(re.findall(rb"/Type\s*/Page(?![A-Za-z])", view))
    roots: list[int] = []
    for view in views:
        for m in re.finditer(rb"<<[^<>]*?/Type\s*/Pages\b[^<>]*?>>", view, re.S):
            body = m.group(0)
            if b"/Parent" in body:
                continue
            count = re.search(rb"/Count\s+(\d+)", body)
            if count:
                roots.append(int(count.group(1)))
    if len(roots) == 1 and roots[0] == leaf:
        return leaf, f"page tree root says {roots[0]} and {leaf} page objects were found"
    return None, f"page tree root counts {roots or 'not found'} and {leaf} page objects were found; they do not agree"

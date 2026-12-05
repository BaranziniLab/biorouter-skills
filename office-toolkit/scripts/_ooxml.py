"""Bounded, read-only reader for Word, Excel and PowerPoint packages. Standard library only.

Shared by office_check.py and redline_check.py. It reads the zip in memory, never
extracts it to disk, never resolves a relationship target outside the package and
never writes. Every limit fails closed: a package that goes over one is refused, not
partly read.

The relationship and content-type rules follow the package checks in
anthropics/skills (skills/docx/scripts/office/validators/base.py at e4bb5d9,
Apache-2.0, by Peter Lai and Keith Lazuka). Changes for Biorouter: rewritten for the
standard library on in-memory parts instead of an unpacked folder and lxml; the XML
parser refuses a document type declaration instead of reading it; the member limits,
the member reader that checks each member against its headers, the case and duplicate
checks and the safe() output filter are new.

Copyright 2026 Baranzini Lab, University of California, San Francisco. Apache-2.0.
"""

from __future__ import annotations

import hashlib
import os
import posixpath
import re
import stat
import struct
import unicodedata
import zipfile
import zlib
import xml.etree.ElementTree as ET
from xml.parsers import expat

MIB = 1024 * 1024
MAX_FILE = 100 * MIB
MAX_MEMBERS = 4000
MAX_PART = 64 * MIB
MAX_TOTAL = 512 * MIB
MAX_RATIO = 400

# A zip local file header: signature, version, flags, method, time, date, CRC-32,
# compressed size, uncompressed size, name length, extra field length.
LOCAL_HEADER = struct.Struct("<4sHHHHHLLLHH")
CENTRAL_HEADER = struct.Struct("<4s24xHHH12x")
ZIP64_SIZE = 0xFFFFFFFF
DAMAGED = "a member's data is damaged or cut short; not checked"
# "<!DOCTYPE" as it is spelled in each encoding an XML part can use: one byte per
# character (UTF-8, Latin-1 and the like), UTF-16, UTF-32 and EBCDIC.
DOCTYPE_SPELLINGS = tuple(sorted({"<!DOCTYPE".encode(e) for e in (
    "ascii", "utf-16-le", "utf-16-be", "utf-32-le", "utf-32-be", "cp037", "cp500")}))

NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "w14": "http://schemas.microsoft.com/office/word/2010/wordml",
    "s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
    "xml": "http://www.w3.org/XML/1998/namespace",
}

MAIN_PARTS = {
    "docx": "word/document.xml",
    "xlsx": "xl/workbook.xml",
    "pptx": "ppt/presentation.xml",
}


class Refusal(Exception):
    """The package was not read. The message is safe to show."""


def q(prefix, local):
    """Clark notation for a namespaced name: q('w', 't') -> '{...}t'."""
    return "{%s}%s" % (NS[prefix], local)


def local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def safe(text, limit=80):
    """Strip control and format characters and cap the length. Everything a person
    or a model is shown from a document passes through here: the document is data."""
    s = "".join(ch for ch in str(text) if unicodedata.category(ch)[0] != "C")
    if len(s) > limit:
        digest = hashlib.sha256(s.encode("utf-8", "replace")).hexdigest()[:6]
        s = s[:limit] + "~" + digest
    return s


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(MIB), b""):
            h.update(block)
    return h.hexdigest()


def confined(path, root):
    """The real path of `path`, refused unless it is a regular file inside `root`."""
    if os.path.islink(path):
        raise Refusal("the path is a symbolic link; refused")
    real = os.path.realpath(path)
    root_real = os.path.realpath(root)
    if not (real == root_real or real.startswith(root_real + os.sep)):
        raise Refusal("the file is outside the approved folder (--root); refused")
    try:
        st = os.lstat(real)
    except OSError:
        raise Refusal("the file cannot be read")
    if not stat.S_ISREG(st.st_mode):
        raise Refusal("the path is not a regular file; refused")
    if st.st_nlink > 1:
        raise Refusal("the file has more than one hard link; refused")
    return real, st.st_size


def parse_xml(data, name):
    """Parse one XML part; None when it is not well formed. A document type
    declaration, an entity or notation declaration and an external entity reference
    are refused, so no entity can expand and nothing outside the part can be named.
    This is the one place the commands parse XML.

    The refusal is made by expat itself while it reads the part, so it holds in
    every encoding expat accepts, with or without a byte order mark; a byte search
    for "<!DOCTYPE" missed UTF-16 without one. ElementTree's C parser hides its expat
    object, so the guarded pass below runs first with handlers that refuse, and the
    tree is built only from a part that pass read to the end. Both passes are the
    same expat with the same encoding detection, and both run in C, which is simpler
    and much faster than building the tree from Python callbacks."""
    def refuse(*_):
        raise Refusal("%s declares a document type; refused" % safe(name))

    guard = expat.ParserCreate()
    guard.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    guard.StartDoctypeDeclHandler = refuse
    guard.EntityDeclHandler = refuse
    guard.UnparsedEntityDeclHandler = refuse
    guard.NotationDeclHandler = refuse
    guard.ExternalEntityRefHandler = refuse
    try:
        guard.Parse(data, True)
    except (expat.ExpatError, LookupError, ValueError):
        # Expat stopped before it could see a declaration, for example on an encoding
        # declaration that disagrees with the bytes. Another program may read the same
        # bytes in another encoding, so the spelling is looked for in each one.
        if any(spelling in data for spelling in DOCTYPE_SPELLINGS):
            refuse()
        return None
    try:
        return ET.fromstring(data)
    except ET.ParseError:
        return None


class Package:
    """One Office package, read in memory under the limits above."""

    def __init__(self, path, root, max_file=None):
        self.path, self.size = confined(path, root)
        max_file = MAX_FILE if max_file is None else max_file
        if self.size > max_file:
            raise Refusal("the file is larger than %d MiB; refused" % (max_file // MIB))
        with open(self.path, "rb") as fh:
            head = fh.read(8)
        if head.startswith(b"\xd0\xcf\x11\xe0"):
            raise Refusal("a legacy binary or password-protected Office file; not read")
        if head[:4] != b"PK\x03\x04":
            raise Refusal("not an Office package (no zip signature at offset 0); not read")
        self.sha256 = file_sha256(self.path)
        if central_directory_entries(self.path, self.size) > MAX_MEMBERS:
            raise Refusal("more than %d members in the package; refused" % MAX_MEMBERS)
        try:
            self.zf = zipfile.ZipFile(self.path)
        except (zipfile.BadZipFile, OSError):
            raise Refusal("the zip structure is damaged; not read")
        infos = self.zf.infolist()
        if len(infos) > MAX_MEMBERS:
            raise Refusal("more than %d members in the package; refused" % MAX_MEMBERS)
        self.info = {}
        folded = set()
        total = 0
        for i in infos:
            name = i.filename
            if name in self.info:
                raise Refusal("a member name appears twice; refused")
            if (name.startswith("/") or "\\" in name or "\x00" in name
                    or ".." in name.split("/") or re.match(r"^[A-Za-z]:", name)):
                raise Refusal("a member name leaves the package; refused")
            if name.lower() in folded:
                raise Refusal("two member names differ only in case; refused")
            folded.add(name.lower())
            if stat.S_ISLNK(i.external_attr >> 16):
                raise Refusal("a member is a symbolic link; refused")
            if i.flag_bits & 0x1:
                raise Refusal("an encrypted member; not read")
            if i.file_size > MAX_PART:
                raise Refusal("a member would unpack to more than %d MiB; refused" % (MAX_PART // MIB))
            if i.file_size > MAX_RATIO * max(i.compress_size, 1):
                raise Refusal("a member is compressed more than %d to 1; refused" % MAX_RATIO)
            total += i.file_size
            self.info[name] = i
        if total > MAX_TOTAL:
            raise Refusal("the package would unpack to more than %d MiB; refused" % (MAX_TOTAL // MIB))
        self._xml = {}
        self.kind = self._kind()

    def names(self):
        return [n for n in self.info if not n.endswith("/")]

    def has(self, name):
        return name in self.info

    def read(self, name):
        """The bytes of one member. zipfile is used only for the central directory:
        its own reader stops at the size the directory states and says nothing of
        data past it, so a member that understates its size would be read short
        while Word, Excel or PowerPoint read all of it. Here the local header must
        agree with the central directory, and the data must unpack to exactly the
        stated size and checksum, or the package is refused."""
        info = self.info[name]
        with open(self.path, "rb") as fh:
            fh.seek(info.header_offset)
            head = fh.read(LOCAL_HEADER.size)
            if len(head) != LOCAL_HEADER.size:
                raise Refusal(DAMAGED)
            sig, _, flags, method, _, _, crc, csize, usize, name_len, extra_len = LOCAL_HEADER.unpack(head)
            local_name = fh.read(name_len)
            extra = fh.read(extra_len)
            if sig != b"PK\x03\x04" or len(local_name) != name_len or len(extra) != extra_len:
                raise Refusal(DAMAGED)
            raw = fh.read(info.compress_size)
        if flags & 0x1:
            raise Refusal("an encrypted member; not read")
        decoded = local_name.decode("utf-8" if flags & 0x800 else "cp437", "replace")
        if decoded != info.orig_filename or method != info.compress_type:
            raise Refusal("the local and central headers of a member disagree; refused")
        if not flags & 0x8:
            # Without a data descriptor the local header repeats the checksum and sizes.
            if csize == ZIP64_SIZE or usize == ZIP64_SIZE:
                usize, csize = zip64_sizes(extra, usize, csize)
            if (crc, csize, usize) != (info.CRC, info.compress_size, info.file_size):
                raise Refusal("the local and central headers of a member disagree; refused")
        if len(raw) != info.compress_size:
            raise Refusal(DAMAGED)
        if method == zipfile.ZIP_STORED:
            if info.compress_size != info.file_size:
                raise Refusal("the local and central headers of a member disagree; refused")
            data = raw
        elif method == zipfile.ZIP_DEFLATED:
            inflater = zlib.decompressobj(-15)
            try:
                data = inflater.decompress(raw, info.file_size + 1)
            except zlib.error:
                raise Refusal(DAMAGED)
            if len(data) > info.file_size:
                raise Refusal("a member unpacks to more than its stated size; refused")
            if not inflater.eof or len(data) != info.file_size:
                raise Refusal(DAMAGED)
        else:
            raise Refusal("a member is compressed with a method other than stored or deflate; not read")
        if zlib.crc32(data) & 0xFFFFFFFF != info.CRC:
            raise Refusal("a member does not match its checksum; the package is damaged and was not checked")
        return data

    def xml(self, name):
        """The parsed root of one XML part, None when it is missing or not well formed."""
        if name not in self._xml:
            self._xml[name] = parse_xml(self.read(name), name) if self.has(name) else None
        return self._xml[name]

    def well_formed(self, name):
        return self.has(name) and self.xml(name) is not None

    def xml_parts(self):
        return [n for n in self.names() if n.endswith(".xml") or n.endswith(".rels")]

    def check_member_integrity(self):
        # Parsing XML already validates those members through read().
        for name in self.info:
            if name not in self._xml:
                self.read(name)

    def rels(self, part):
        """Relationships of `part` (or of the package for ''), as a list of dicts."""
        rels_name = rels_name_for(part)
        root = self.xml(rels_name)
        out = []
        if root is None:
            return out
        for rel in root.iter(q("pr", "Relationship")):
            mode = rel.get("TargetMode", "")
            target = rel.get("Target", "")
            type_uri = rel.get("Type", "")
            out.append({
                "id": rel.get("Id", ""),
                "type": type_uri.rsplit("/", 1)[-1],
                "type_uri": type_uri,
                "target": target,
                "external": mode == "External",
                "part": None if mode == "External" else resolve(part, target),
                "rels": rels_name,
            })
        return out

    def content_types(self):
        root = self.xml("[Content_Types].xml")
        overrides, defaults = {}, {}
        if root is not None:
            for o in root.iter(q("ct", "Override")):
                overrides[o.get("PartName", "").lstrip("/")] = o.get("ContentType", "")
            for d in root.iter(q("ct", "Default")):
                defaults[d.get("Extension", "").lower()] = d.get("ContentType", "")
        return overrides, defaults

    def content_type(self, name):
        overrides, defaults = self.content_types()
        if name in overrides:
            return overrides[name]
        return defaults.get(extension(name))

    def _kind(self):
        main = None
        for rel in self.rels(""):
            if rel["type"] == "officeDocument" and rel["part"]:
                main = rel["part"]
        for kind, part in MAIN_PARTS.items():
            if main == part or (main is None and self.has(part)):
                return kind
        raise Refusal("not a Word, Excel or PowerPoint package; not read")


def central_directory_entries(path, size):
    """The larger of the member count the end record states and the number of
    central headers in the directory it points at, read before zipfile builds an
    entry for each one, so a package with too many members is refused without
    them. The directory is found as zipfile finds it: the bytes just before the end
    record (or before the zip64 end record), as many as that record says."""
    tail_len = min(size, 22 + 0xFFFF)
    with open(path, "rb") as fh:
        fh.seek(size - tail_len)
        tail = fh.read(tail_len)
        if tail[-22:-18] == b"PK\x05\x06" and tail.endswith(b"\x00\x00"):
            at = len(tail) - 22
        else:
            at = tail.rfind(b"PK\x05\x06")
        if at < 0 or at + 22 > len(tail):
            raise Refusal("the zip structure is damaged; not read")
        entries, cd_size = struct.unpack_from("<HL", tail, at + 10)
        end = size - tail_len + at
        if end >= 76:
            fh.seek(end - 20)
            locator = fh.read(20)
            if locator[:4] == b"PK\x06\x07":
                for record_at in (struct.unpack_from("<Q", locator, 8)[0], end - 76):
                    if record_at > end - 76:
                        continue
                    fh.seek(record_at)
                    record = fh.read(56)
                    if record[:4] == b"PK\x06\x06":
                        entries, cd_size = struct.unpack_from("<QQ", record, 32)
                        end = record_at
                        break
        if entries > MAX_MEMBERS:
            return entries
        if cd_size > end:
            raise Refusal("the zip structure is damaged; not read")
        pos = end - cd_size
        headers = 0
        while pos < end and headers <= MAX_MEMBERS:
            fh.seek(pos)
            header = fh.read(CENTRAL_HEADER.size)
            if len(header) != CENTRAL_HEADER.size or header[:4] != b"PK\x01\x02":
                raise Refusal("the zip structure is damaged; not read")
            headers += 1
            pos += CENTRAL_HEADER.size + sum(CENTRAL_HEADER.unpack(header)[1:])
        if pos > end:
            raise Refusal("the zip structure is damaged; not read")
    return max(entries, headers)


def zip64_sizes(extra, usize, csize):
    """The uncompressed and compressed sizes a local header keeps in its zip64 extra
    field, in that order, for each one it marks with 0xFFFFFFFF."""
    at = 0
    while at + 4 <= len(extra):
        tag, size = struct.unpack_from("<HH", extra, at)
        body = extra[at + 4:at + 4 + size]
        if tag == 1:
            pos = 0
            if usize == ZIP64_SIZE and pos + 8 <= len(body):
                usize = struct.unpack_from("<Q", body, pos)[0]
                pos += 8
            if csize == ZIP64_SIZE and pos + 8 <= len(body):
                csize = struct.unpack_from("<Q", body, pos)[0]
            break
        at += 4 + size
    return usize, csize


def extension(name):
    """The extension a content-type Default matches, lower case. Unlike
    posixpath.splitext, '_rels/.rels' has the extension 'rels'."""
    base = name.rsplit("/", 1)[-1]
    return base.rsplit(".", 1)[-1].lower() if "." in base else ""


def rels_name_for(part):
    """The relationships part of `part`, or of the package for ''."""
    if not part:
        return "_rels/.rels"
    folder, base = posixpath.split(part)
    return posixpath.join(folder, "_rels", base + ".rels")


def resolve(source_part, target):
    """The package part a relationship target names, or None when it leaves the package."""
    if not target or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target):
        return None
    if target.startswith("/"):
        joined = target.lstrip("/")
    else:
        joined = posixpath.join(posixpath.dirname(source_part), target)
    normal = posixpath.normpath(joined)
    if normal.startswith("../") or normal == ".." or normal.startswith("/"):
        return None
    return normal


# Schemes a report may name. Any other is "another scheme", so a scheme made up for
# one document cannot carry its text into the report.
KNOWN_SCHEMES = {
    "http", "https", "mailto", "ftp", "file", "data", "javascript", "vbscript", "smb", "ldap", "tel",
    "ms-msdt", "search-ms", "search", "ms-officecmd", "ms-word", "ms-excel", "ms-powerpoint", "ms-access",
    "ms-visio", "ms-project", "ms-publisher", "ms-spd", "ms-infopath", "onenote", "ms-settings",
    "ms-appinstaller", "mhtml", "mk", "its", "res", "jar", "ppaction",
}


def target_kind(target):
    """A coarse, value-free description of an external target."""
    t = target.strip().lower()
    if t.startswith("\\\\") or t.startswith("//"):
        return "network share"
    m = re.match(r"^([a-z][a-z0-9+.-]*):", t)
    if not m:
        return "relative path"
    scheme = m.group(1)
    if len(scheme) == 1:
        return "local drive path"
    return (scheme if scheme in KNOWN_SCHEMES else "another scheme") + " address"

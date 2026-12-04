"""Bounded, read-only reader for Word, Excel and PowerPoint packages. Standard library only.

Shared by office_check.py and redline_check.py. It reads the zip in memory, never
extracts it to disk, never resolves a relationship target outside the package and
never writes. Every limit fails closed: a package that goes over one is refused, not
partly read.

The relationship and content-type rules follow the package checks in
anthropics/skills (skills/docx/scripts/office/validators/base.py at e4bb5d9,
Apache-2.0, by Peter Lai and Keith Lazuka). Changes for Biorouter: rewritten for the
standard library on in-memory parts instead of an unpacked folder and lxml; an XML
part with a document type declaration is refused instead of parsed; the member
limits, the case and duplicate checks and the safe() output filter are new.

Copyright 2026 Baranzini Lab, University of California, San Francisco. Apache-2.0.
"""

from __future__ import annotations

import hashlib
import os
import posixpath
import re
import stat
import unicodedata
import zipfile
import xml.etree.ElementTree as ET

MIB = 1024 * 1024
MAX_FILE = 100 * MIB
MAX_MEMBERS = 4000
MAX_PART = 64 * MIB
MAX_TOTAL = 512 * MIB
MAX_RATIO = 400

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
    """Parse one XML part. A document type or entity declaration is refused, so no
    entity can expand and nothing outside the part can be named."""
    head = data[:4]
    if head[:2] in (b"\xff\xfe", b"\xfe\xff"):
        try:
            probe = data.decode("utf-16")
        except UnicodeDecodeError:
            raise Refusal("%s is not valid UTF-16; refused" % safe(name))
        if "<!DOCTYPE" in probe.upper() or "<!ENTITY" in probe.upper():
            raise Refusal("%s declares a document type; refused" % safe(name))
    elif re.search(rb"<!\s*(?:DOCTYPE|ENTITY)", data, re.I):
        raise Refusal("%s declares a document type; refused" % safe(name))
    try:
        return ET.fromstring(data)
    except ET.ParseError:
        return None


class Package:
    """One Office package, read in memory under the limits above."""

    def __init__(self, path, root, max_file=MAX_FILE):
        self.path, self.size = confined(path, root)
        if self.size > max_file:
            raise Refusal("the file is larger than %d MiB; refused" % (max_file // MIB))
        with open(self.path, "rb") as fh:
            head = fh.read(8)
        if head.startswith(b"\xd0\xcf\x11\xe0"):
            raise Refusal("a legacy binary or password-protected Office file; not read")
        if head[:4] != b"PK\x03\x04":
            raise Refusal("not an Office package (no zip signature at offset 0); not read")
        self.sha256 = file_sha256(self.path)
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
            if i.compress_size and i.file_size // max(i.compress_size, 1) > MAX_RATIO:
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
        """The bytes of one member, read with a hard cap whatever its header says."""
        info = self.info[name]
        with self.zf.open(info) as fh:
            data = fh.read(MAX_PART + 1)
        if len(data) > MAX_PART:
            raise Refusal("a member unpacks to more than its stated size; refused")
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
            out.append({
                "id": rel.get("Id", ""),
                "type": rel.get("Type", "").rsplit("/", 1)[-1],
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
    return scheme + " address"

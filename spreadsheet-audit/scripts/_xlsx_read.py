"""Bounded, read-only reader for .xlsx workbooks. Standard library only.

It never evaluates a formula, never runs a macro, never opens or resolves a link
target, and never writes. Every limit below fails closed: a workbook that goes over
one is refused, not partly read.

Everything echoed to a person or a model goes through safe(): the workbook is data,
and a sheet name, a defined name or a cell can say anything.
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
from datetime import datetime, timedelta

MIB = 1024 * 1024
DEFAULT_MAX_FILE = 50 * MIB
HARD_MAX_FILE = 200 * MIB
MAX_MEMBERS = 2000
MAX_PART = 200 * MIB
MAX_TOTAL = 800 * MIB
DEFAULT_MAX_CELLS = 500_000
HARD_MAX_CELLS = 2_000_000
MAX_SHEETS = 256
MAX_STRING = 32_767
MAX_FORMULA = 8_192
MAX_SHARED_STRINGS = 1_000_000
MAX_SHARED_CHARS = 64 * MIB
PROLOG_BYTES = 64 * 1024
ERROR_CODES = frozenset({"#REF!", "#VALUE!", "#N/A", "#DIV/0!", "#NAME?", "#NUM!", "#NULL!", "#SPILL!", "#CALC!"})


class Refusal(Exception):
    """The workbook was not read. The message is safe to show."""


def safe(text, limit=64):
    """Strip control and format characters, cap the length, add a hash suffix when cut."""
    s = "".join(ch for ch in str(text) if unicodedata.category(ch)[0] != "C")
    if len(s) > limit:
        h = hashlib.sha256(s.encode("utf-8", "replace")).hexdigest()[:6]
        s = s[:limit] + "~" + h
    return s


def col_letters(n):
    out = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def col_index(letters):
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


_ADDR = re.compile(r"^([A-Z]{1,3})([0-9]{1,7})$")


def parse_addr(a):
    m = _ADDR.match(a.upper())
    if not m or int(m.group(2)) < 1 or col_index(m.group(1)) > 16384:
        raise Refusal("not a cell address: " + safe(a))
    return int(m.group(2)), col_index(m.group(1))


def addr(row, col):
    return "%s%d" % (col_letters(col), row)


def parse_range(text):
    """'A1:F20' or 'C5' -> (r1, c1, r2, c2)."""
    parts = text.split(":")
    if len(parts) > 2:
        raise Refusal("not a range: " + safe(text))
    r1, c1 = parse_addr(parts[0])
    r2, c2 = parse_addr(parts[-1])
    return min(r1, r2), min(c1, c2), max(r1, r2), max(c1, c2)


def ln(tag):
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def rel_id(attrib):
    for k, v in attrib.items():
        if ln(k) == "id" and "relationships" in k:
            return v
    return None


def check_prolog(head, part):
    low = head.lower()
    if b"<!doctype" in low or b"<!entity" in low:
        raise Refusal("a part declares a DOCTYPE or an entity (%s); refused" % safe(part))


class Package:
    def __init__(self, path, root, max_file=DEFAULT_MAX_FILE):
        self.path = os.path.realpath(path)
        root_real = os.path.realpath(root)
        if os.path.islink(path):
            raise Refusal("the workbook path is a symbolic link; refused")
        if not (self.path == root_real or self.path.startswith(root_real + os.sep)):
            raise Refusal("the workbook is outside the approved folder (--root); refused")
        try:
            st = os.lstat(self.path)
        except OSError:
            raise Refusal("the workbook cannot be read")
        if not stat.S_ISREG(st.st_mode):
            raise Refusal("the path is not a regular file; refused")
        if st.st_nlink > 1:
            raise Refusal("the file has more than one hard link; refused")
        if max_file > HARD_MAX_FILE:
            raise Refusal("--max-bytes is above the hard limit of %d MiB" % (HARD_MAX_FILE // MIB))
        if st.st_size > max_file:
            raise Refusal("the file is larger than %d MiB; refused" % (max_file // MIB))
        with open(self.path, "rb") as fh:
            head = fh.read(8)
        if head.startswith(b"\xd0\xcf\x11\xe0"):
            raise Refusal("an old binary or encrypted workbook (.xls or password protected); not read")
        if head[:4] != b"PK\x03\x04":
            raise Refusal("not an .xlsx package (no zip signature at offset 0); not read")
        try:
            self.zf = zipfile.ZipFile(self.path)
        except zipfile.BadZipFile:
            raise Refusal("the zip structure is damaged; not read")
        infos = self.zf.infolist()
        if len(infos) > MAX_MEMBERS:
            raise Refusal("more than %d members in the package; refused" % MAX_MEMBERS)
        seen = set()
        total = 0
        self.info = {}
        for i in infos:
            name = i.filename
            if name in seen:
                raise Refusal("a member name appears twice; refused")
            seen.add(name)
            if name.startswith("/") or ".." in name.split("/") or "\\" in name:
                raise Refusal("a member name leaves the package; refused")
            if i.flag_bits & 0x1:
                raise Refusal("an encrypted member; not read")
            if i.file_size > MAX_PART:
                raise Refusal("a member would unpack to more than %d MiB; refused" % (MAX_PART // MIB))
            total += i.file_size
            self.info[name] = i
        lowered = [n.lower() for n in self.info]
        if len(set(lowered)) != len(lowered):
            raise Refusal("two member names differ only in case; refused")
        if total > MAX_TOTAL:
            raise Refusal("the package would unpack to more than %d MiB; refused" % (MAX_TOTAL // MIB))
        if "xl/workbook.xml" not in self.info:
            raise Refusal("no xl/workbook.xml; not a spreadsheet package")
        self.sha256 = file_sha256(self.path)
        self.size = st.st_size

    def names(self):
        return list(self.info)

    def read(self, name, limit=64 * MIB):
        i = self.info.get(name)
        if i is None:
            return None
        if i.file_size > limit:
            raise Refusal("the part %s is larger than its limit; refused" % safe(name))
        with self.zf.open(i) as fh:
            data = fh.read(i.file_size + 1)
        if len(data) != i.file_size:
            raise Refusal("the part %s does not match its declared size; refused" % safe(name))
        check_prolog(data[:PROLOG_BYTES], name)
        return data

    def parse(self, name, limit=64 * MIB):
        data = self.read(name, limit)
        if data is None:
            return None
        try:
            return ET.fromstring(data)
        except ET.ParseError:
            raise Refusal("the part %s is not valid XML; refused" % safe(name))

    def stream(self, name):
        i = self.info.get(name)
        if i is None:
            return None
        fh = self.zf.open(i)
        head = fh.read(PROLOG_BYTES)
        check_prolog(head, name)
        fh.close()
        return self.zf.open(i)

    def close(self):
        self.zf.close()


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _resolve(base_dir, target):
    t = target
    if t.startswith("/"):
        t = t[1:]
    else:
        t = posixpath.normpath(posixpath.join(base_dir, t))
    if t.startswith("..") or t.startswith("/"):
        raise Refusal("a relationship points outside the package; refused")
    return t


def read_rels(pkg, part):
    base = posixpath.dirname(part)
    relname = posixpath.join(base, "_rels", posixpath.basename(part) + ".rels")
    root = pkg.parse(relname)
    out = {}
    if root is None:
        return out
    for e in root:
        if ln(e.tag) != "Relationship":
            continue
        mode = e.get("TargetMode", "Internal")
        target = e.get("Target", "")
        out[e.get("Id", "")] = {
            "type": e.get("Type", "").rsplit("/", 1)[-1],
            "external": mode == "External",
            "target": None if mode == "External" else _resolve(base, target),
        }
    return out


class Workbook:
    """Structure of the package: sheets, names, parts, calculation state. No cell values."""

    def __init__(self, pkg):
        self.pkg = pkg
        root = pkg.parse("xl/workbook.xml")
        rels = read_rels(pkg, "xl/workbook.xml")
        self.sheets = []
        self.defined_names = []
        self.calc = {}
        self.date1904 = False
        self.external_refs = 0
        for e in root.iter():
            t = ln(e.tag)
            if t == "sheet":
                if len(self.sheets) >= MAX_SHEETS:
                    raise Refusal("more than %d sheets; refused" % MAX_SHEETS)
                rid = rel_id(e.attrib)
                rel = rels.get(rid or "")
                part = rel["target"] if rel and not rel["external"] else None
                self.sheets.append({
                    "index": len(self.sheets) + 1,
                    "name": e.get("name", ""),
                    "state": e.get("state", "visible"),
                    "part": part,
                    "type": rel["type"] if rel else None,
                })
            elif t == "definedName":
                self.defined_names.append({
                    "name": e.get("name", ""),
                    "hidden": e.get("hidden") in ("1", "true"),
                    "text": (e.text or "")[:MAX_FORMULA],
                })
            elif t == "calcPr":
                self.calc = dict(e.attrib)
            elif t == "workbookPr":
                self.date1904 = e.get("date1904") in ("1", "true")
            elif t == "externalReference":
                self.external_refs += 1
        self.sheet_names_lower = {s["name"].lower() for s in self.sheets}
        self._shared = None
        self._date_styles = None

    def shared_strings(self):
        if self._shared is not None:
            return self._shared
        out = []
        total = 0
        fh = self.pkg.stream("xl/sharedStrings.xml")
        if fh is not None:
            with fh:
                for ev, e in ET.iterparse(fh, events=("end",)):
                    if ln(e.tag) == "si":
                        s = "".join((t.text or "") for t in e.iter() if ln(t.tag) == "t" and not _in_phonetic(e, t))
                        s = s[:MAX_STRING]
                        total += len(s)
                        out.append(s)
                        if len(out) > MAX_SHARED_STRINGS or total > MAX_SHARED_CHARS:
                            raise Refusal("the shared string table is over its limit; refused")
                        e.clear()
        self._shared = out
        return out

    def date_styles(self):
        """Set of cellXfs indexes whose number format shows a date or time."""
        if self._date_styles is not None:
            return self._date_styles
        out = set()
        root = self.pkg.parse("xl/styles.xml")
        if root is not None:
            custom = {}
            for e in root.iter():
                if ln(e.tag) == "numFmt":
                    custom[e.get("numFmtId")] = e.get("formatCode", "")
            builtin = set(range(14, 23)) | set(range(27, 37)) | set(range(45, 48)) | set(range(50, 59))
            xfs = None
            for e in root:
                if ln(e.tag) == "cellXfs":
                    xfs = e
            if xfs is not None:
                for i, xf in enumerate(xfs):
                    nid = xf.get("numFmtId", "0")
                    if nid in custom:
                        code = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", custom[nid]).lower()
                        if re.search(r"[ymdhs]", code) and not re.search(r"[#0?]", code):
                            out.add(i)
                    elif nid.isdigit() and int(nid) in builtin:
                        out.add(i)
        self._date_styles = out
        return out

    def part_names(self, prefix):
        return [n for n in self.pkg.names() if n.startswith(prefix)]


def _in_phonetic(si, t):
    for r in si:
        if ln(r.tag) == "rPh":
            for x in r.iter():
                if x is t:
                    return True
    return False


class Cell:
    __slots__ = ("row", "col", "t", "v", "f", "fattr", "style")

    def __init__(self, row, col, t, v, f, fattr, style):
        self.row, self.col, self.t, self.v, self.f, self.fattr, self.style = row, col, t, v, f, fattr, style


class SheetRead:
    def __init__(self):
        self.cells = []
        self.hidden_rows = set()
        self.hidden_cols = []
        self.hyperlinks = 0
        self.merged = 0
        self.protected = False
        self.max_row = 0
        self.max_col = 0


def read_sheet(wb, sheet, max_cells=DEFAULT_MAX_CELLS):
    """Read one worksheet part into a SheetRead, or refuse."""
    if max_cells > HARD_MAX_CELLS:
        raise Refusal("--max-cells is above the hard limit of %d" % HARD_MAX_CELLS)
    if not sheet["part"] or sheet["type"] != "worksheet":
        return None
    fh = wb.pkg.stream(sheet["part"])
    if fh is None:
        raise Refusal("a sheet part is missing from the package")
    shared = wb.shared_strings()
    out = SheetRead()
    cur = None
    fel = None
    with fh:
        for ev, e in ET.iterparse(fh, events=("start", "end")):
            tag = ln(e.tag)
            if ev == "start":
                if tag == "c":
                    ref = e.get("r", "")
                    m = _ADDR.match(ref)
                    if m:
                        cur = [int(m.group(2)), col_index(m.group(1)), e.get("t", "n"), None, None, None, int(e.get("s", "0") or 0)]
                    else:
                        cur = [0, 0, e.get("t", "n"), None, None, None, 0]
                elif tag == "row":
                    if e.get("hidden") in ("1", "true"):
                        try:
                            out.hidden_rows.add(int(e.get("r", "0")))
                        except ValueError:
                            pass
                continue
            # end events
            if tag == "f" and cur is not None:
                cur[4] = (e.text or "")[:MAX_FORMULA]
                cur[5] = dict(e.attrib)
            elif tag == "v" and cur is not None:
                cur[3] = (e.text or "")[:MAX_STRING]
            elif tag == "is" and cur is not None:
                cur[3] = "".join((t.text or "") for t in e.iter() if ln(t.tag) == "t")[:MAX_STRING]
            elif tag == "c" and cur is not None:
                if cur[2] == "s" and cur[3] is not None:
                    try:
                        cur[3] = shared[int(cur[3])]
                        cur[2] = "str"
                    except (ValueError, IndexError):
                        cur[3] = None
                elif cur[2] == "inlineStr":
                    cur[2] = "str"
                if len(out.cells) >= max_cells:
                    raise Refusal("more than %d cells in a sheet; refused (raise --max-cells up to %d if it is expected)" % (max_cells, HARD_MAX_CELLS))
                if cur[0] and cur[1]:
                    out.cells.append(Cell(*cur))
                    out.max_row = max(out.max_row, cur[0])
                    out.max_col = max(out.max_col, cur[1])
                cur = None
                e.clear()
            elif tag == "col":
                if e.get("hidden") in ("1", "true"):
                    try:
                        out.hidden_cols.append((int(e.get("min", "0")), min(int(e.get("max", "0")), 16384)))
                    except ValueError:
                        pass
            elif tag == "hyperlink":
                out.hyperlinks += 1
            elif tag == "mergeCell":
                out.merged += 1
            elif tag == "sheetProtection":
                out.protected = True
    return out


def serial_to_iso(serial, date1904=False):
    base = datetime(1904, 1, 1) if date1904 else datetime(1899, 12, 30)
    try:
        d = base + timedelta(days=float(serial))
    except (OverflowError, ValueError):
        return None
    if d.hour == 0 and d.minute == 0 and d.second == 0:
        return d.strftime("%Y-%m-%d")
    return d.strftime("%Y-%m-%d %H:%M:%S")

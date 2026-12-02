"""Bounded readers for spreadsheets and delimited text, shared by the screening scripts.

Limits are fixed on purpose. A workbook is a zip of XML, so the reader checks the zip
before it reads a byte of XML: member count, per-member and total uncompressed size and
compression ratio. XML is parsed with defusedxml only (no entities, no DTD, no external
references). A script that cannot import defusedxml stops and says how to run it.
"""

from __future__ import annotations

import csv
import os
import re
import sys
import zipfile

MAX_FILE_BYTES = 100 * 1024 * 1024
MAX_MEMBERS = 1000
MAX_MEMBER_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 256 * 1024 * 1024
MAX_RATIO = 100
MAX_SHEETS = 100
MAX_CELLS = 3_000_000
MAX_TEXT = 1000

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "pr": "http://schemas.openxmlformats.org/package/2006/relationships"}

NUMBER_RE = re.compile(r"^-?(\d+\.?\d*|\.\d+)$")


class LimitError(Exception):
    pass


def need_defusedxml():
    try:
        import defusedxml.ElementTree as ET  # type: ignore
        return ET
    except ImportError:
        sys.stderr.write("defusedxml is required to read a workbook. Run the script with:\n"
                         "  uv run --with defusedxml==0.7.1 python3 -I <script> ...\n")
        raise SystemExit(2)


def col_index(ref: str) -> int:
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n


def _read_member(zf: zipfile.ZipFile, info: zipfile.ZipInfo) -> bytes:
    if info.file_size > MAX_MEMBER_BYTES:
        raise LimitError(f"{info.filename} expands to more than {MAX_MEMBER_BYTES} bytes")
    with zf.open(info) as fh:
        data = fh.read(MAX_MEMBER_BYTES + 1)
    if len(data) > MAX_MEMBER_BYTES:
        raise LimitError(f"{info.filename} expands to more than {MAX_MEMBER_BYTES} bytes")
    return data


def check_zip(zf: zipfile.ZipFile) -> None:
    infos = zf.infolist()
    if len(infos) > MAX_MEMBERS:
        raise LimitError(f"the archive has {len(infos)} members; the limit is {MAX_MEMBERS}")
    total = 0
    for i in infos:
        if i.filename.startswith("/") or ".." in i.filename.split("/"):
            raise LimitError(f"unsafe member name {i.filename!r}")
        total += i.file_size
        if i.compress_size and i.file_size / max(i.compress_size, 1) > MAX_RATIO and i.file_size > 1_000_000:
            raise LimitError(f"{i.filename} has a compression ratio above {MAX_RATIO}")
    if total > MAX_TOTAL_BYTES:
        raise LimitError(f"the archive expands to {total} bytes; the limit is {MAX_TOTAL_BYTES}")


def read_xlsx(path: str):
    """Return [(sheet_name, [(row, col, text, is_numeric)])]. Text is what the file stores."""
    ET = need_defusedxml()
    if os.path.getsize(path) > MAX_FILE_BYTES:
        raise LimitError(f"{path} is larger than {MAX_FILE_BYTES} bytes")
    with zipfile.ZipFile(path) as zf:
        check_zip(zf)
        names = {i.filename: i for i in zf.infolist()}
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(_read_member(zf, names["xl/sharedStrings.xml"]))
            for si in root.findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"]))[:MAX_TEXT])
        wb = ET.fromstring(_read_member(zf, names["xl/workbook.xml"]))
        rels = ET.fromstring(_read_member(zf, names["xl/_rels/workbook.xml.rels"]))
        target = {r.get("Id"): r.get("Target") for r in rels.findall("pr:Relationship", NS)}
        sheets = []
        cells_total = 0
        for s in wb.find("m:sheets", NS).findall("m:sheet", NS)[:MAX_SHEETS + 1]:
            if len(sheets) >= MAX_SHEETS:
                raise LimitError(f"more than {MAX_SHEETS} sheets")
            rid = s.get("{%s}id" % NS["r"])
            t = target.get(rid, "")
            member = t.lstrip("/") if t.startswith("/") else "xl/" + t
            if member not in names:
                continue
            root = ET.fromstring(_read_member(zf, names[member]))
            out = []
            for row in root.iter("{%s}row" % NS["m"]):
                for c in row.findall("m:c", NS):
                    ref = c.get("r") or ""
                    if not ref:
                        continue
                    kind = c.get("t", "n")
                    v = c.find("m:v", NS)
                    txt = None
                    numeric = False
                    if kind == "s" and v is not None and v.text is not None:
                        i = int(v.text)
                        txt = shared[i] if 0 <= i < len(shared) else None
                    elif kind == "inlineStr":
                        txt = "".join(t.text or "" for t in c.iter("{%s}t" % NS["m"]))[:MAX_TEXT]
                    elif kind in {"str", "e"} and v is not None:
                        txt = (v.text or "")[:MAX_TEXT]
                    elif kind == "n" and v is not None and v.text is not None:
                        txt, numeric = v.text.strip(), True
                    if txt is None or txt == "":
                        continue
                    cells_total += 1
                    if cells_total > MAX_CELLS:
                        raise LimitError(f"more than {MAX_CELLS} cells")
                    m = re.match(r"([A-Z]+)(\d+)$", ref)
                    out.append((int(m.group(2)), col_index(ref), txt, numeric))
            sheets.append((s.get("name") or "sheet", out))
        return sheets


def read_delimited(path: str):
    if os.path.getsize(path) > MAX_FILE_BYTES:
        raise LimitError(f"{path} is larger than {MAX_FILE_BYTES} bytes")
    delim = "\t" if path.lower().endswith((".tsv", ".tab")) else ","
    out = []
    with open(path, "r", encoding="utf-8-sig", newline="") as fh:
        for r, row in enumerate(csv.reader(fh, delimiter=delim), start=1):
            for c, txt in enumerate(row, start=1):
                txt = txt.strip()[:MAX_TEXT]
                if txt == "":
                    continue
                out.append((r, c, txt, bool(NUMBER_RE.match(txt))))
                if len(out) > MAX_CELLS:
                    raise LimitError(f"more than {MAX_CELLS} cells")
    return [(os.path.basename(path), out)]


def read_tables(path: str):
    low = path.lower()
    if low.endswith((".xlsx", ".xlsm")):
        return read_xlsx(path)
    if low.endswith((".csv", ".tsv", ".tab")):
        return read_delimited(path)
    raise LimitError(f"{path}: only .xlsx, .xlsm, .csv and .tsv are read")


def cell_name(row: int, col: int) -> str:
    s = ""
    while col:
        col, rem = divmod(col - 1, 26)
        s = chr(65 + rem) + s
    return f"{s}{row}"

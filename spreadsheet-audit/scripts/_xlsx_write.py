"""Minimal .xlsx writer. Standard library only.

Text is always written as a typed string (inlineStr), numbers as numbers. Nothing is
ever written as a formula, so text that starts with = + - or @ cannot turn into one,
and the text codes #N/A or #REF! stay text. Formatting, validation, charts and links
are not written, because this writer builds a new workbook from a table.
"""

from __future__ import annotations

import re
import zipfile
from xml.sax.saxutils import escape

from _xlsx_read import MAX_STRING, col_letters

_ILLEGAL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f￾￿]")
_FIXED = (2026, 1, 1, 0, 0, 0)

_CT = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
       '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
       '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
       '<Default Extension="xml" ContentType="application/xml"/>'
       '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
       '%s</Types>')
_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
         '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
         '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
         '</Relationships>')


def clean_text(s):
    return _ILLEGAL.sub("", s)[:MAX_STRING]


def sheet_xml(rows):
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
           '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>']
    for r, row in enumerate(rows, 1):
        cells = []
        for c, v in enumerate(row, 1):
            if v is None or v == "":
                continue
            ref = "%s%d" % (col_letters(c), r)
            if isinstance(v, bool):
                v = str(v)
            if isinstance(v, (int, float)):
                cells.append('<c r="%s"><v>%s</v></c>' % (ref, repr(v)))
            else:
                cells.append('<c r="%s" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (ref, escape(clean_text(str(v)))))
        out.append('<row r="%d">%s</row>' % (r, "".join(cells)))
    out.append("</sheetData></worksheet>")
    return "".join(out)


def write_xlsx(path, sheets, exclusive=True):
    """sheets: list of (name, rows). Sheet names must be fixed, safe text."""
    for name, _ in sheets:
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 ]{0,30}", name):
            raise ValueError("sheet name not allowed")
    wb_sheets = []
    rels = []
    overrides = []
    for i, (name, _) in enumerate(sheets, 1):
        wb_sheets.append('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (name, i, i))
        rels.append('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>' % (i, i))
        overrides.append('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % i)
    wb = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>%s</sheets></workbook>' % "".join(wb_sheets))
    wbrels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>' % "".join(rels))
    with open(path, "xb" if exclusive else "wb") as raw:
        with zipfile.ZipFile(raw, "w", zipfile.ZIP_DEFLATED) as z:
            def put(name, text):
                zi = zipfile.ZipInfo(name, _FIXED)
                zi.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(zi, text)
            put("[Content_Types].xml", _CT % "".join(overrides))
            put("_rels/.rels", _RELS)
            put("xl/workbook.xml", wb)
            put("xl/_rels/workbook.xml.rels", wbrels)
            for i, (_, rows) in enumerate(sheets, 1):
                put("xl/worksheets/sheet%d.xml" % i, sheet_xml(rows))

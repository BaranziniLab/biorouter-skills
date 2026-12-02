"""Builds small invented .xlsx files for the tests, including parts a normal writer never makes."""

import zipfile
from xml.sax.saxutils import escape

FIXED = (2026, 1, 1, 0, 0, 0)
NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def col_letters(n):
    out = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def cell_xml(ref, spec):
    kind = spec[0]
    if kind == "n":
        return '<c r="%s"><v>%s</v></c>' % (ref, spec[1])
    if kind == "s":
        return '<c r="%s" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (ref, escape(spec[1]))
    if kind == "e":
        return '<c r="%s" t="e"><v>%s</v></c>' % (ref, spec[1])
    if kind == "f":
        cached = "" if spec[2] is None else "<v>%s</v>" % spec[2]
        return '<c r="%s"><f>%s</f>%s</c>' % (ref, escape(spec[1]), cached)
    if kind == "fshared":
        attrs = ' t="shared" si="%s"' % spec[3] + (' ref="%s"' % spec[4] if spec[4] else "")
        cached = "" if spec[2] is None else "<v>%s</v>" % spec[2]
        return '<c r="%s"><f%s>%s</f>%s</c>' % (ref, attrs, escape(spec[1]), cached)
    raise ValueError(kind)


def sheet_xml(cells, hidden_rows=(), hidden_cols=(), hyperlinks=0):
    rows = {}
    for (r, c), spec in cells.items():
        rows.setdefault(r, {})[c] = spec
    out = ['<?xml version="1.0" encoding="UTF-8"?><worksheet %s>' % NS]
    if hidden_cols:
        out.append("<cols>" + "".join('<col min="%d" max="%d" hidden="1"/>' % x for x in hidden_cols) + "</cols>")
    out.append("<sheetData>")
    for r in sorted(rows):
        attr = ' hidden="1"' if r in hidden_rows else ""
        out.append('<row r="%d"%s>' % (r, attr) + "".join(cell_xml("%s%d" % (col_letters(c), r), rows[r][c]) for c in sorted(rows[r])) + "</row>")
    out.append("</sheetData>")
    if hyperlinks:
        out.append("<hyperlinks>" + "".join('<hyperlink ref="A%d" r:id="rIdH%d"/>' % (i + 1, i) for i in range(hyperlinks)) + "</hyperlinks>")
    out.append("</worksheet>")
    return "".join(out)


def make(path, sheets, defined_names=(), calc="", extra_parts=None, styles=None, date1904=False):
    """sheets: list of dict(name, cells, state, hidden_rows, hidden_cols, hyperlinks)."""
    extra_parts = extra_parts or {}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        def put(n, data):
            zi = zipfile.ZipInfo(n, FIXED)
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, data)
        put("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        put("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>')
        sh = []
        rels = []
        for i, s in enumerate(sheets, 1):
            state = ' state="%s"' % s["state"] if s.get("state") else ""
            sh.append('<sheet name="%s" sheetId="%d"%s r:id="rId%d"/>' % (escape(s["name"]), i, state, i))
            rels.append('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>' % (i, i))
            put("xl/worksheets/sheet%d.xml" % i, sheet_xml(s["cells"], s.get("hidden_rows", ()), s.get("hidden_cols", ()), s.get("hyperlinks", 0)))
            if s.get("hyperlinks"):
                put("xl/worksheets/_rels/sheet%d.xml.rels" % i, '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>' % "".join(
                    '<Relationship Id="rIdH%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://example.invalid/%d" TargetMode="External"/>' % (k, k) for k in range(s["hyperlinks"])))
        dn = "".join('<definedName name="%s"%s>%s</definedName>' % (n, ' hidden="1"' if h else "", escape(t)) for n, h, t in defined_names)
        wbpr = '<workbookPr date1904="1"/>' if date1904 else ""
        put("xl/workbook.xml", '<?xml version="1.0"?><workbook %s>%s<sheets>%s</sheets>%s%s</workbook>' % (
            NS, wbpr, "".join(sh), "<definedNames>%s</definedNames>" % dn if dn else "", "<calcPr %s/>" % calc if calc else ""))
        put("xl/_rels/workbook.xml.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s</Relationships>' % "".join(rels))
        if styles:
            put("xl/styles.xml", styles)
        for n, data in extra_parts.items():
            put(n, data)

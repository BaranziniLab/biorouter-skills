"""Tests for xlsx_to_latex.py on invented workbooks built here from XML. Run: python3 -I tests/test_xlsx_to_latex.py"""
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples"))
import xlsx_to_latex as x  # noqa: E402

M = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def s(ref, text, style=None):
    return f'<c r="{ref}" t="inlineStr"{f" s={chr(34)}{style}{chr(34)}" if style else ""}><is><t>{text}</t></is></c>'


def n(ref, value, style=None):
    return f'<c r="{ref}"{f" s={chr(34)}{style}{chr(34)}" if style else ""}><v>{value}</v></c>'


def sheet_xml(rows, cols="", merges="", hidden_rows=()):
    body = ""
    for i, cells in enumerate(rows, start=1):
        hid = ' hidden="1"' if i in hidden_rows else ""
        body += f'<row r="{i}"{hid}>{"".join(cells)}</row>'
    return f'<worksheet {M}>{cols}<sheetData>{body}</sheetData>{merges}</worksheet>'


def build(path, sheets):
    """sheets: list of (name, state, xml)."""
    with zipfile.ZipFile(path, "w") as z:
        entries = "".join(f'<sheet name="{nm}" sheetId="{i}"{"" if st == "visible" else f" state={chr(34)}{st}{chr(34)}"} r:id="rId{i}"/>'
                          for i, (nm, st, _) in enumerate(sheets, start=1))
        z.writestr("xl/workbook.xml", f'<workbook {M} {R}><sheets>{entries}</sheets></workbook>')
        rels = "".join(f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1))
        z.writestr("xl/_rels/workbook.xml.rels",
                   f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>')
        z.writestr("xl/styles.xml",
                   f'<styleSheet {M}><numFmts count="1"><numFmt numFmtId="164" formatCode="0.000"/></numFmts>'
                   '<cellXfs count="4"><xf numFmtId="0"/><xf numFmtId="2"/><xf numFmtId="9"/><xf numFmtId="164"/></cellXfs></styleSheet>')
        for i, (_, _, xml) in enumerate(sheets, start=1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", xml)


class XlsxTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.path = os.path.join(self.d, "w.xlsx")

    def convert(self, sheet="Results", **kw):
        return x.convert(self.path, sheet, kw.get("header_rows", 1), kw.get("bold_best"), kw.get("screened", False))

    def test_escaping_formats_and_hidden_content(self):
        cols = '<cols><col min="4" max="4" hidden="1"/></cols>'
        rows = [
            [s("A1", "Gene"), s("B1", "Effect 50% &amp; p"), s("C1", "Share"), s("D1", "Secret")],
            [s("A2", "MT_ND1"), n("B2", "1.5", 1), n("C2", "0.25", 2), n("D2", "42")],
            [s("A3", "\\input{/etc/passwd}"), n("B3", "2.25", 1), n("C3", "0.5", 2), n("D3", "7")],
            [s("A4", "HIDDEN ROW"), n("B4", "9", 1), n("C4", "0.9", 2), n("D4", "1")],
        ]
        build(self.path, [("Results", "visible", sheet_xml(rows, cols=cols, hidden_rows=(4,))),
                          ("Patients", "hidden", sheet_xml([[s("A1", "MRN")]]))])
        tex = self.convert(bold_best="2:max")
        self.assertIn(r"MT\_ND1", tex)
        self.assertIn(r"\textbackslash{}input\{/etc/passwd\}", tex)
        self.assertNotIn("HIDDEN ROW", tex)
        self.assertNotIn("Secret", tex)
        self.assertIn(r"Effect 50\% \& p", tex)
        self.assertIn(r"\textbf{2.25}", tex)
        self.assertIn(r"25\%", tex)
        self.assertIn(r"\toprule", tex)
        self.assertIn(r"\midrule", tex)

    def test_hidden_sheet_refused(self):
        build(self.path, [("Results", "visible", sheet_xml([[s("A1", "a")]])),
                          ("Patients", "veryHidden", sheet_xml([[s("A1", "b")]]))])
        with self.assertRaises(x.Refusal):
            self.convert("Patients")

    def test_formula_without_value_refused(self):
        cell = '<c r="B2"><f>SUM(A1:A3)</f></c>'
        build(self.path, [("Results", "visible", sheet_xml([[s("A1", "a"), s("B1", "b")], [n("A2", "1"), cell]]))])
        with self.assertRaises(x.Refusal) as ctx:
            self.convert()
        self.assertIn("B2", str(ctx.exception))

    def test_formula_with_stored_value_accepted(self):
        cell = '<c r="B2"><f>1+1</f><v>2</v></c>'
        build(self.path, [("Results", "visible", sheet_xml([[s("A1", "a"), s("B1", "b")], [n("A2", "1"), cell]]))])
        self.assertIn("2", self.convert())

    def test_identifier_header_refused_until_screened(self):
        build(self.path, [("Results", "visible", sheet_xml([[s("A1", "MRN"), s("B1", "x")], [n("A2", "1"), n("B2", "2")]]))])
        with self.assertRaises(x.Refusal):
            self.convert()
        self.assertIn("MRN", self.convert(screened=True))

    def test_half_cases_round_as_excel_does(self):
        def f(v, fmt):
            return x.format_number({"num": v, "fmt": fmt, "ref": "A1"})
        self.assertEqual(f(2.675, "0.00"), "2.68")
        self.assertEqual(f(0.125, "0.00"), "0.13")
        self.assertEqual(f(2.5, "0"), "3")
        self.assertEqual(f(0.5, "0"), "1")
        self.assertEqual(f(-2.5, "0"), "-3")
        self.assertEqual(f(0.125, "0%"), r"13\%")
        self.assertEqual(f(1234.565, "#,##0.00"), "1,234.57")
        self.assertEqual(f(0.3, "0.00"), "0.30")

    def test_unsupported_number_format_refused(self):
        build(self.path, [("Results", "visible", sheet_xml([[s("A1", "a")], [n("A2", "1", 3)]]))])
        self.assertIn("1.000", self.convert())  # custom 0.000 is supported
        with zipfile.ZipFile(self.path) as z:
            styles = z.read("xl/styles.xml").decode().replace('formatCode="0.000"', 'formatCode="[Red]0.0;(0.0)"')
            others = {n_: z.read(n_) for n_ in z.namelist() if n_ != "xl/styles.xml"}
        with zipfile.ZipFile(self.path, "w") as z:
            for k, v in others.items():
                z.writestr(k, v)
            z.writestr("xl/styles.xml", styles)
        with self.assertRaises(x.Refusal):
            self.convert()

    def test_merged_header_span(self):
        merges = '<mergeCells count="1"><mergeCell ref="B1:C1"/></mergeCells>'
        rows = [[s("A1", "Gene"), s("B1", "Arm"), s("C1", "")], [s("A2", "g"), n("B2", "1"), n("C2", "2")]]
        build(self.path, [("Results", "visible", sheet_xml(rows, merges=merges))])
        self.assertIn(r"\multicolumn{2}{c}{Arm}", self.convert())

    def test_merged_header_with_hidden_first_column(self):
        cols = '<cols><col min="1" max="1" hidden="1"/></cols>'
        merges = '<mergeCells count="1"><mergeCell ref="A1:C1"/></mergeCells>'
        rows = [[s("A1", ""), s("B1", "Model A"), s("C1", "")], [n("A2", "9"), n("B2", "1"), n("C2", "2")]]
        build(self.path, [("Results", "visible", sheet_xml(rows, cols=cols, merges=merges))])
        out = self.convert()
        self.assertIn(r"\multicolumn{2}{c}{Model A}", out)
        header = [l for l in out.splitlines() if "Model A" in l][0]
        self.assertEqual(header.count("&"), 0)

    def test_identifier_screen_covers_first_row_when_no_header_rows(self):
        build(self.path, [("Results", "visible", sheet_xml([[s("A1", "MRN"), s("B1", "x")], [n("A2", "1"), n("B2", "2")]]))])
        with self.assertRaises(x.Refusal):
            self.convert(header_rows=0)
        self.assertIn("MRN", self.convert(header_rows=0, screened=True))

    def test_negative_header_rows_refused(self):
        build(self.path, [("Results", "visible", sheet_xml([[s("A1", "a")], [n("A2", "1")]]))])
        with self.assertRaises(x.Refusal):
            self.convert(header_rows=-1)

    def test_bad_bold_best_refused(self):
        build(self.path, [("Results", "visible", sheet_xml([[s("A1", "a"), s("B1", "b")], [n("A2", "1"), n("B2", "2")]]))])
        for spec in ("9:max", "0:max", "x:max", "1", "1:best"):
            with self.assertRaises(x.Refusal, msg=spec):
                self.convert(bold_best=spec)
        self.assertIn(r"\textbf{2}", self.convert(bold_best="2:max"))

    def test_cli_list_and_no_overwrite(self):
        build(self.path, [("Results", "visible", sheet_xml([[s("A1", "a")], [n("A2", "1")]]))])
        out = os.path.join(self.d, "o.tex")
        x.main([self.path, "--sheet", "Results", "--out", out])
        with self.assertRaises(SystemExit):
            x.main([self.path, "--sheet", "Results", "--out", out])
        x.main([self.path, "--list"])


if __name__ == "__main__":
    unittest.main()

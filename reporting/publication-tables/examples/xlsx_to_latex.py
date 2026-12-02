#!/usr/bin/env python3
"""Convert one visible sheet of an Excel workbook into a booktabs LaTeX table, safely.

Reads the .xlsx file as a zip of XML with the standard library only. It never runs formulas, macros or
LaTeX, makes no network call and never overwrites a file.

    python3 xlsx_to_latex.py results.xlsx --list
    python3 xlsx_to_latex.py results.xlsx --sheet Results --header-rows 1 --out results_table.tex \
        [--bold-best 3:max,4:min] [--screened]

--list shows every sheet with its visibility, size, hidden rows and hidden columns, and writes nothing.
The conversion keeps visible rows and columns of the named sheet only. It refuses, with a message, when:
the sheet is hidden; a formula cell has no stored value; a number format is outside the supported few
(General, fixed decimals, thousands separator, percent, text); a merged range runs down more than one
row; a --bold-best entry is malformed or names a column outside the visible ones; or a header names a
personal identifier (MRN, date of birth, name, address, phone, SSN) and --screened was not given (the first
visible row is screened even with --header-rows 0). Every cell is LaTeX-escaped, so a cell can never inject LaTeX.
"""
import argparse
import re
import sys
import zipfile
from decimal import Decimal, ROUND_HALF_UP
import xml.etree.ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "rel": "http://schemas.openxmlformats.org/package/2006/relationships"}
BUILTIN_FORMATS = {0: "General", 1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00", 9: "0%", 10: "0.00%", 49: "@"}
ID_WORDS = re.compile(r"\b(mrn|medical record|dob|date of birth|birth ?date|first name|last name|full name|patient name|"
                      r"address|phone|ssn|social security)\b", re.I)
LATEX = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{",
         "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


class Refusal(Exception):
    pass


def escape(text):
    return "".join(LATEX.get(ch, ch) for ch in text)


def col_index(ref):
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def split_ref(ref):
    m = re.match(r"([A-Z]+)(\d+)$", ref)
    return col_index(m.group(1)), int(m.group(2))


class Workbook:
    def __init__(self, path):
        self.zip = zipfile.ZipFile(path)
        wb = ET.fromstring(self.zip.read("xl/workbook.xml"))
        rels = ET.fromstring(self.zip.read("xl/_rels/workbook.xml.rels"))
        targets = {r.get("Id"): r.get("Target") for r in rels.findall("rel:Relationship", NS)}
        self.sheets = []
        for s in wb.find("m:sheets", NS).findall("m:sheet", NS):
            target = targets[s.get("{%s}id" % NS["r"])].lstrip("/")
            self.sheets.append({"name": s.get("name"), "state": s.get("state", "visible"),
                                "path": target if target.startswith("xl/") else "xl/" + target})
        self.strings = []
        if "xl/sharedStrings.xml" in self.zip.namelist():
            sst = ET.fromstring(self.zip.read("xl/sharedStrings.xml"))
            for si in sst.findall("m:si", NS):
                self.strings.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
        self.numfmts, self.xf_fmt = {}, []
        if "xl/styles.xml" in self.zip.namelist():
            st = ET.fromstring(self.zip.read("xl/styles.xml"))
            nf = st.find("m:numFmts", NS)
            if nf is not None:
                self.numfmts = {int(n.get("numFmtId")): n.get("formatCode") for n in nf.findall("m:numFmt", NS)}
            xfs = st.find("m:cellXfs", NS)
            if xfs is not None:
                self.xf_fmt = [int(x.get("numFmtId", "0")) for x in xfs.findall("m:xf", NS)]

    def format_code(self, style):
        fid = self.xf_fmt[style] if style is not None and style < len(self.xf_fmt) else 0
        return self.numfmts.get(fid, BUILTIN_FORMATS.get(fid, f"builtin {fid}"))

    def sheet(self, name):
        for s in self.sheets:
            if s["name"] == name:
                return s
        raise Refusal(f"no sheet named {name!r}; use --list")

    def read(self, name):
        s = self.sheet(name)
        root = ET.fromstring(self.zip.read(s["path"]))
        hidden_cols = set()
        cols = root.find("m:cols", NS)
        if cols is not None:
            for c in cols.findall("m:col", NS):
                if c.get("hidden") in ("1", "true"):
                    hidden_cols.update(range(int(c.get("min")), int(c.get("max")) + 1))
        merges = []
        mc = root.find("m:mergeCells", NS)
        if mc is not None:
            for m in mc.findall("m:mergeCell", NS):
                a, b = m.get("ref").split(":")
                (c1, r1), (c2, r2) = split_ref(a), split_ref(b)
                merges.append((r1, c1, r2, c2))
        rows, hidden_rows = {}, set()
        for row in root.find("m:sheetData", NS).findall("m:row", NS):
            r = int(row.get("r"))
            if row.get("hidden") in ("1", "true"):
                hidden_rows.add(r)
            for c in row.findall("m:c", NS):
                rows.setdefault(r, {})[split_ref(c.get("r"))[0]] = self.cell(c)
        return {"state": s["state"], "rows": rows, "hidden_rows": hidden_rows, "hidden_cols": hidden_cols,
                "merges": merges}

    def cell(self, c):
        kind, v = c.get("t", "n"), c.find("m:v", NS)
        has_formula = c.find("m:f", NS) is not None
        style = int(c.get("s")) if c.get("s") is not None else None
        if kind == "inlineStr":
            return {"text": "".join(t.text or "" for t in c.iter("{%s}t" % NS["m"])), "num": None, "fmt": "@", "ref": c.get("r")}
        if v is None or v.text is None:
            if has_formula:
                raise Refusal(f"cell {c.get('r')} holds a formula with no stored value; open and save the workbook "
                              "in a spreadsheet program, or paste values")
            return {"text": "", "num": None, "fmt": "General", "ref": c.get("r")}
        if kind == "s":
            return {"text": self.strings[int(v.text)], "num": None, "fmt": "@", "ref": c.get("r")}
        if kind in ("str", "e"):
            if kind == "e":
                raise Refusal(f"cell {c.get('r')} holds the error value {v.text}")
            return {"text": v.text, "num": None, "fmt": "@", "ref": c.get("r")}
        if kind == "b":
            return {"text": "TRUE" if v.text == "1" else "FALSE", "num": None, "fmt": "@", "ref": c.get("r")}
        return {"text": v.text, "num": float(v.text), "fmt": self.format_code(style), "ref": c.get("r")}


def format_number(cell):
    value, fmt = cell["num"], cell["fmt"]
    if fmt in ("General", "@"):
        return str(int(value)) if value == int(value) and abs(value) < 1e15 else f"{value:.10g}"
    m = re.fullmatch(r"(#,##)?0(\.(0+))?(%?)", fmt)
    if not m:
        raise Refusal(f"cell {cell['ref']} uses the number format {fmt!r}, which this script does not render; "
                      "change it to General, fixed decimals, thousands separator or percent")
    decimals = len(m.group(3) or "")
    # Excel works on the 15 significant digits it stores and rounds a tie away from zero, so 2.675 shows as 2.68.
    # Python's binary float formatting would give 2.67, so round the decimal text instead.
    exact = Decimal(f"{value:.15g}")
    scaled = exact * 100 if m.group(4) else exact
    scaled = scaled.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    out = f"{scaled:,.{decimals}f}" if m.group(1) else f"{scaled:.{decimals}f}"
    return out + (r"\%" if m.group(4) else "")


def convert(path, sheet, header_rows, bold_best, screened):
    book = Workbook(path)
    data = book.read(sheet)
    if data["state"] != "visible":
        raise Refusal(f"sheet {sheet!r} is {data['state']}; a hidden sheet is not exported")
    for r in data["merges"]:
        if r[2] != r[0]:
            raise Refusal("a merged range runs down more than one row; unmerge it first")
    row_ids = [r for r in sorted(data["rows"]) if r not in data["hidden_rows"]]
    col_ids = sorted({c for r in row_ids for c in data["rows"][r]} - data["hidden_cols"])
    if not row_ids or not col_ids:
        raise Refusal("the sheet has no visible cells")
    if header_rows < 0:
        raise Refusal("--header-rows cannot be negative")
    if header_rows >= len(row_ids):
        raise Refusal("--header-rows is as large as the table")
    # The identifier screen always reads at least the first visible row, so a table with no header
    # rows (--header-rows 0) still has its first row checked for MRN, date of birth, name and so on.
    screen_rows = row_ids[:max(header_rows, 1)]
    header_text = " ".join(data["rows"][r].get(c, {"text": ""})["text"] for r in screen_rows for c in col_ids)
    if ID_WORDS.search(header_text) and not screened:
        raise Refusal("a header names a personal identifier; remove those columns or send the table to "
                      "phi-deidentification, then pass --screened")
    merged_start = {}
    for r1, c1, r2, c2 in data["merges"]:
        visible = [c for c in col_ids if c1 <= c <= c2]
        if len(visible) > 1:
            merged_start[(r1, visible[0])] = len(visible)
    skip = {(r1, c) for r1, c1, r2, c2 in data["merges"] for c in [v for v in col_ids if c1 <= v <= c2][1:]}
    numeric = []
    for c in col_ids:
        body = [data["rows"][r].get(c) for r in row_ids[header_rows:]]
        body = [x for x in body if x and x["text"] != ""]
        numeric.append(bool(body) and all(x["num"] is not None for x in body))
    best = {}
    for spec in filter(None, (bold_best or "").split(",")):
        idx, sep, how = spec.partition(":")
        if not sep or not idx.strip().isdigit() or how not in ("max", "min"):
            raise Refusal(f"--bold-best entry {spec!r} must look like 3:max or 4:min")
        idx = int(idx)
        if not 1 <= idx <= len(col_ids):
            raise Refusal(f"--bold-best column {idx} is outside the {len(col_ids)} visible columns")
        col = col_ids[idx - 1]
        vals = [data["rows"][r][col]["num"] for r in row_ids[header_rows:]
                if col in data["rows"][r] and data["rows"][r][col]["num"] is not None]
        if vals:
            best[idx - 1] = (max(vals) if how == "max" else min(vals))
    lines = [r"\begin{tabular}{" + "".join("r" if n else "l" for n in numeric) + "}", r"\toprule"]
    for pos, r in enumerate(row_ids):
        cells = []
        for j, c in enumerate(col_ids):
            if (r, c) in skip:
                continue
            cell = data["rows"][r].get(c)
            text = ""
            if cell:
                text = format_number(cell) if cell["num"] is not None else escape(cell["text"])
                if cell["num"] is not None and pos >= header_rows and j in best and cell["num"] == best[j]:
                    text = r"\textbf{" + text + "}"
            span = merged_start.get((r, c))
            cells.append(r"\multicolumn{%d}{c}{%s}" % (span, text) if span else text)
        lines.append(" & ".join(cells) + r" \\")
        if pos == header_rows - 1:
            lines.append(r"\midrule")
    lines += [r"\bottomrule", r"\end{tabular}", ""]
    return "\n".join(lines)


def list_sheets(path):
    book = Workbook(path)
    for s in book.sheets:
        try:
            d = book.read(s["name"])
        except Refusal as e:
            print(f"{s['name']}\t{s['state']}\tnot readable: {e}")
            continue
        ncols = len({c for r in d["rows"].values() for c in r})
        print(f"{s['name']}\t{s['state']}\t{len(d['rows'])} rows\t{ncols} columns\t"
              f"{len(d['hidden_rows'])} hidden rows\t{len(d['hidden_cols'])} hidden columns")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("xlsx")
    p.add_argument("--list", action="store_true")
    p.add_argument("--sheet")
    p.add_argument("--out")
    p.add_argument("--header-rows", type=int, default=1)
    p.add_argument("--bold-best")
    p.add_argument("--screened", action="store_true")
    a = p.parse_args(argv)
    try:
        if a.list:
            return list_sheets(a.xlsx)
        if not a.sheet or not a.out:
            p.error("give --sheet and --out, or --list")
        text = convert(a.xlsx, a.sheet, a.header_rows, a.bold_best, a.screened)
        try:
            handle = open(a.out, "x")
        except FileExistsError:
            raise Refusal(f"{a.out} exists; write to a new file")
        with handle:
            handle.write(text)
    except Refusal as e:
        sys.exit(f"refused: {e}")


if __name__ == "__main__":
    main()

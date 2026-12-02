#!/usr/bin/env python3
"""Validate ReportData JSON and render a standalone, fully offline HTML data report.

Usage:
  build_report.py report.json -o report.html [--min-cell 11]
  build_report.py --self-test

The page it writes has no script, no web font, no external request, no image
and no link except in-page anchors. Charts are inline SVG drawn from the numbers
in the JSON; every text field is escaped. It is written for Biorouter after the
block, token and chart guidance of glebis/claude-skills tufte-report (MIT); no
code of that skill is used.

Exit codes: 0 built, 1 the data broke a rule (nothing written), 2 usage.
Standard library only.
"""
import argparse
import html
import json
import math
import re
import sys
from pathlib import Path

MAX_SECTIONS = 8
MAX_CHART_TYPES_PER_SECTION = 2
MAX_DATASETS = 3
MAX_STATE_WORDS = 20
CHART_BLOCKS = {"trend-chart", "strip-chart", "heatmap", "correlation-matrix"}
BLOCKS = CHART_BLOCKS | {"data-table", "narrative"}
FORBIDDEN_CHART_WORDS = re.compile(r"pie|donut|doughnut|3d|three.?d|radar", re.I)
COLOURS = {"primary": "#0072B2", "secondary": "#D55E00", "tertiary": "#009E73"}
DATE_PATTERNS = [
    re.compile(r"\b\d{4}-\d{1,2}-\d{1,2}\b"),
    re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b"),
    re.compile(r"\b\d{1,2}\.\d{1,2}\.\d{4}\b"),
    re.compile(r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.? \d{1,2}(?:st|nd|rd|th)?,? \d{4}\b", re.I),
    re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?(?: of)? (?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?,? \d{4}\b", re.I),
]
IDENTIFIER_PATTERNS = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "a social security number shape"),
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "an email address"),
    (re.compile(r"\b(?:MRN|mrn)\b\W{0,3}\d+"), "a record number"),
    (re.compile(r"\b\d{9,}\b"), "a long digit run that may be an identifier"),
    (re.compile(r"(?<!\d)\(?\d{3}\)?[ -]\d{3}-\d{4}\b"), "a phone number shape"),
]
URL = re.compile(r"(?:https?:|ftp:|file:|data:|javascript:)", re.I)
COUNT_KEYS = {"n", "count", "counts", "n_patients", "n_cases"}


class Invalid(Exception):
    pass


class Ctx:
    def __init__(self, min_cell, patient_level):
        self.min_cell = min_cell
        self.patient_level = patient_level
        self.errors = []
        self.uid = 0

    def err(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def next_id(self, prefix):
        self.uid += 1
        return f"{prefix}{self.uid}"


def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def num(x):
    return f"{x:g}"


def esc(s):
    return html.escape(str(s), quote=True)


def words(s):
    return len(re.findall(r"\S+", re.sub(r"\*\*", "", s)))


def rich(s):
    """Escape, then allow **bold** only."""
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(s))


def check_text(ctx, where, s, allow_dates=False):
    if not isinstance(s, str):
        ctx.err(where, "must be text")
        return ""
    if URL.search(s):
        ctx.err(where, "a link or URL scheme in text; the report makes no links")
    if ctx.patient_level:
        for pat, what in IDENTIFIER_PATTERNS:
            if pat.search(s):
                ctx.err(where, f"looks like {what}; remove it (hiding it with CSS is not removal)")
        if not allow_dates:
            for pat in DATE_PATTERNS:
                if pat.search(s):
                    ctx.err(where, "a full date; coarsen to month or year for patient-level sources")
                    break
    return s


def check_count(ctx, where, v):
    if ctx.patient_level and v is not None and not is_num(v):
        ctx.err(where, "a count must be a number, not text; a text count would skip the small-cell check")
        return
    if ctx.patient_level and is_num(v) and 0 < v < ctx.min_cell:
        ctx.err(where, f"count {num(v)} is below the small-cell minimum {ctx.min_cell}; suppress or merge it")


def check_numeric_cell(ctx, where, v):
    """A bare number shaped like an identifier (nine or more integer digits) is refused."""
    if ctx.patient_level and is_num(v) and v == int(v) and len(str(abs(int(v)))) >= 9:
        ctx.err(where, "a number with nine or more digits may be an identifier; remove it or mark the column \"measure\": true")


def need(ctx, where, d, key, typ):
    if not isinstance(d, dict) or key not in d or not isinstance(d[key], typ) or (typ is str and not d[key].strip()):
        ctx.err(where, f"'{key}' is required")
        return None
    return d[key]


def numlist(ctx, where, v, minlen=1, maxlen=2000):
    if not isinstance(v, list) or not (minlen <= len(v) <= maxlen) or not all(is_num(x) for x in v):
        ctx.err(where, f"must be a list of {minlen} to {maxlen} finite numbers")
        return []
    return v


# ---- SVG pieces ------------------------------------------------------------

def spark(values, colour, w=60, h=16):
    if len(values) < 2:
        return ""
    lo, hi = min(values), max(values)
    rng = (hi - lo) or 1
    step = (w - 4) / (len(values) - 1)
    pts = [(2 + i * step, h - 2 - (v - lo) / rng * (h - 4)) for i, v in enumerate(values)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    x, y = pts[-1]
    return (f'<svg class="spark" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="trend">'
            f'<polyline points="{line}" fill="none" stroke="{colour}" stroke-width="1.3" stroke-linejoin="round"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2" fill="{colour}"/></svg>')


def nice_ticks(lo, hi, n=5):
    if hi == lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            step = m * mag
            break
    start = math.floor(lo / step) * step
    ticks, t = [], start
    while t <= hi + step * 0.5 and len(ticks) < 12:
        ticks.append(round(t, 10))
        t += step
    return ticks


def trend_chart(ctx, where, d):
    kind = d.get("chart_type", "line")
    if not isinstance(kind, str) or FORBIDDEN_CHART_WORDS.search(kind) or kind not in ("line", "bar"):
        ctx.err(where, f"chart_type '{kind}' is not allowed; use line or bar (no pie, donut, 3D or radar)")
        return ""
    labels = d.get("labels")
    if not isinstance(labels, list) or not labels or not all(isinstance(x, str) for x in labels):
        ctx.err(where, "'labels' must be a non-empty list of text")
        return ""
    for i, l in enumerate(labels):
        check_text(ctx, f"{where}.labels[{i}]", l)
    sets = d.get("datasets")
    if not isinstance(sets, list) or not (1 <= len(sets) <= MAX_DATASETS):
        ctx.err(where, f"'datasets' needs 1 to {MAX_DATASETS} series; use small multiples for more")
        return ""
    if not isinstance(d.get("y_label"), str) or not d["y_label"].strip():
        ctx.err(where, "'y_label' is required")
        return ""
    check_text(ctx, f"{where}.y_label", d["y_label"])
    series = []
    for i, s in enumerate(sets):
        w2 = f"{where}.datasets[{i}]"
        name = check_text(ctx, w2 + ".label", s.get("label", "")) if isinstance(s, dict) else ""
        vals = numlist(ctx, w2 + ".values", s.get("values") if isinstance(s, dict) else None, 1, 2000)
        if not name.strip():
            ctx.err(w2, "'label' is required")
        if vals and len(vals) != len(labels):
            ctx.err(w2, f"{len(vals)} values for {len(labels)} labels")
        if isinstance(s, dict) and (s.get("counts") or d.get("counts")):
            for j, v in enumerate(vals):
                check_count(ctx, f"{w2}.values[{j}]", v)
        col = COLOURS.get(s.get("color", ["primary", "secondary", "tertiary"][i]), None) if isinstance(s, dict) else None
        if col is None:
            ctx.err(w2, "'color' must be primary, secondary or tertiary")
            col = "#000"
        series.append((name, vals, col))
    if ctx.errors:
        return ""
    allv = [v for _, vs, _ in series for v in vs]
    lo, hi = min(allv), max(allv)
    if kind == "bar":
        lo = min(lo, 0)
        hi = max(hi, 0)
    ticks = nice_ticks(lo, hi)
    lo, hi = min(lo, ticks[0]), max(hi, ticks[-1])
    W, H, L, R, T, B = 560, 260, 52, 12, 14, 44
    pw, ph = W - L - R, H - T - B
    yv = lambda v: T + ph - (v - lo) / ((hi - lo) or 1) * ph
    n = len(labels)
    xv = lambda i: L + (pw * (i + 0.5) / n)
    tid = ctx.next_id("t")
    desc = "; ".join(f"{nm}: " + ", ".join(f"{lab} {num(v)}" for lab, v in zip(labels, vs)) for nm, vs, _ in series)
    title = esc(check_text(ctx, where + ".title", d.get("title") or d["y_label"]))
    out = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="{tid}">',
           f'<title id="{tid}">{title}</title><desc>{esc(desc)}</desc>']
    for t in ticks:
        y = yv(t)
        out.append(f'<line x1="{L}" x2="{W-R}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/>'
                   f'<text x="{L-6}" y="{y+4:.1f}" text-anchor="end" class="tick">{esc(num(t))}</text>')
    stride = max(1, math.ceil(n / 10))
    for i, l in enumerate(labels):
        if i % stride == 0:
            out.append(f'<text x="{xv(i):.1f}" y="{H-B+16}" text-anchor="middle" class="tick">{esc(l)}</text>')
    out.append(f'<text x="12" y="{T+ph/2:.1f}" transform="rotate(-90 12 {T+ph/2:.1f})" text-anchor="middle" class="axis">{esc(d["y_label"])}</text>')
    k = len(series)
    for si, (name, vals, col) in enumerate(series):
        if kind == "line":
            pts = " ".join(f"{xv(i):.1f},{yv(v):.1f}" for i, v in enumerate(vals))
            dash = ' stroke-dasharray="5 3"' if si == 2 else ""
            out.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2"{dash}/>')
            for i, v in enumerate(vals):
                out.append(f'<circle cx="{xv(i):.1f}" cy="{yv(v):.1f}" r="3" fill="{col}"/>')
        else:
            bw = (pw / n) * 0.7 / k
            for i, v in enumerate(vals):
                x0 = xv(i) - (pw / n) * 0.35 + si * bw
                y0, y1 = yv(max(v, 0)), yv(min(v, 0))
                out.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{max(y1-y0, 0.5):.1f}" fill="{col}"/>')
    lx = L
    for name, _, col in series:
        out.append(f'<rect x="{lx}" y="{H-14}" width="9" height="9" rx="4" fill="{col}"/>'
                   f'<text x="{lx+13}" y="{H-6}" class="tick">{esc(name)}</text>')
        lx += 24 + 6.2 * len(name)
    out.append("</svg>")
    return "".join(out)


def strip_chart(ctx, where, d):
    rows = d.get("rows")
    if not isinstance(rows, list) or not rows or len(rows) > 60:
        ctx.err(where, "'rows' must be 1 to 60 rows")
        return ""
    col = COLOURS.get(d.get("color", "primary"))
    if col is None:
        ctx.err(where, "'color' must be primary, secondary or tertiary")
        return ""
    vals = []
    for i, r in enumerate(rows):
        w2 = f"{where}.rows[{i}]"
        check_text(ctx, w2 + ".label", r.get("label", "") if isinstance(r, dict) else "")
        v = r.get("value") if isinstance(r, dict) else None
        if not is_num(v) or v < 0:
            ctx.err(w2, "'value' must be a finite number of zero or more")
            continue
        if d.get("counts"):
            check_count(ctx, w2 + ".value", v)
        if r.get("note"):
            check_text(ctx, w2 + ".note", r["note"])
        vals.append(v)
    if ctx.errors:
        return ""
    mx = d.get("max_value", max(vals) or 1)
    if not is_num(mx) or mx <= 0:
        ctx.err(where, "'max_value' must be a positive number")
        return ""
    lines = []
    for r in rows:
        pct = min(100, 100 * r["value"] / mx)
        note = f'<span class="tg-note">{esc(r["note"])}</span>' if r.get("note") else ""
        lines.append(f'<div class="tg-row"><span class="tg-label">{esc(r["label"])}</span>'
                     f'<span class="tg-value">{esc(num(r["value"]))}</span>'
                     f'<span class="tg-bar"><span style="width:{pct:.1f}%;background:{col}"></span></span>{note}</div>')
    unit = esc(d.get("value_label", ""))
    return f'<div class="strip" role="group" aria-label="{unit}">' + "".join(lines) + "</div>"


def heatmap(ctx, where, d):
    labels, series = d.get("labels"), d.get("series")
    if not isinstance(labels, list) or not isinstance(series, list) or not series or len(series) > 60:
        ctx.err(where, "'labels' and 1 to 60 'series' are required")
        return ""
    col = COLOURS.get(d.get("color", "primary"))
    if col is None:
        ctx.err(where, "'color' must be primary, secondary or tertiary")
        return ""
    for i, l in enumerate(labels):
        check_text(ctx, f"{where}.labels[{i}]", l)
    mx = d.get("max_value")
    body = []
    for i, r in enumerate(series):
        w2 = f"{where}.series[{i}]"
        name = check_text(ctx, w2 + ".week", r.get("week", "") if isinstance(r, dict) else "")
        vals = numlist(ctx, w2 + ".values", r.get("values") if isinstance(r, dict) else None, 1, 60)
        if vals and len(vals) != len(labels):
            ctx.err(w2, f"{len(vals)} values for {len(labels)} labels")
        if d.get("counts"):
            for j, v in enumerate(vals):
                check_count(ctx, f"{w2}.values[{j}]", v)
        body.append((name, vals))
    if ctx.errors:
        return ""
    if mx is None:
        mx = max((v for _, vs in body for v in vs), default=1) or 1
    if not is_num(mx) or mx <= 0:
        ctx.err(where, "'max_value' must be a positive number")
        return ""
    head = "".join(f"<th>{esc(l)}</th>" for l in labels)
    rows = []
    for name, vals in body:
        cells = "".join(
            f'<td style="background:{col}{int(255*max(0,min(1,v/mx))):02x};color:{"#fff" if v/mx > 0.6 else "#1a1a1a"}">{esc(num(v))}</td>'
            for v in vals)
        rows.append(f"<tr><th>{esc(name)}</th>{cells}</tr>")
    return f'<div class="tbl"><table class="heat"><thead><tr><th></th>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def corr_matrix(ctx, where, d):
    vs, m = d.get("variables"), d.get("matrix")
    if not isinstance(vs, list) or not (2 <= len(vs) <= 12) or not isinstance(m, list) or len(m) != len(vs):
        ctx.err(where, "'variables' (2 to 12) and a square 'matrix' are required")
        return ""
    for i, l in enumerate(vs):
        check_text(ctx, f"{where}.variables[{i}]", l)
    for i, r in enumerate(m):
        r = numlist(ctx, f"{where}.matrix[{i}]", r, len(vs), len(vs))
        if any(abs(x) > 1 for x in r):
            ctx.err(f"{where}.matrix[{i}]", "a correlation must be between -1 and 1")
    if ctx.errors:
        return ""
    head = "".join(f"<th>{esc(v)}</th>" for v in vs)
    rows = []
    for i, r in enumerate(m):
        cells = []
        for j, x in enumerate(r):
            col = COLOURS["primary"] if x >= 0 else COLOURS["secondary"]
            a = 0 if i == j else int(255 * min(1, abs(x)) * 0.5)
            cells.append(f'<td style="background:{col}{a:02x}">{x:.2f}</td>')
        rows.append(f"<tr><th>{esc(vs[i])}</th>{''.join(cells)}</tr>")
    return f'<div class="tbl"><table class="heat"><thead><tr><th></th>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def data_table(ctx, where, d):
    cols, rows = d.get("columns"), d.get("rows")
    if not isinstance(cols, list) or not cols or len(cols) > 12 or not isinstance(rows, list) or len(rows) > 200:
        ctx.err(where, "1 to 12 'columns' and up to 200 'rows' are required")
        return ""
    head, keys = [], []
    for i, c in enumerate(cols):
        if not isinstance(c, dict) or not isinstance(c.get("key"), str) or not isinstance(c.get("header"), str):
            ctx.err(f"{where}.columns[{i}]", "'key' and 'header' are required")
            continue
        check_text(ctx, f"{where}.columns[{i}].header", c["header"])
        keys.append(c)
        cls = "num" if c.get("align") == "right" else ""
        head.append(f'<th class="{cls}">{esc(c["header"])}</th>')
    body = []
    for ri, r in enumerate(rows):
        tds = []
        for c in keys:
            v = r.get(c["key"]) if isinstance(r, dict) else None
            w2 = f"{where}.rows[{ri}].{c['key']}"
            if c.get("type") == "sparkline":
                vals = numlist(ctx, w2, v, 2, 60)
                tds.append(f"<td>{spark(vals, COLOURS['primary']) if vals else ''}</td>")
                continue
            is_count_col = c["key"] in COUNT_KEYS or c.get("counts") or d.get("counts")
            if is_count_col and v is not None:
                check_count(ctx, w2, v)
            if is_num(v):
                if not c.get("measure"):
                    check_numeric_cell(ctx, w2, v)
                tds.append(f'<td class="num">{esc(num(v))}</td>')
            else:
                check_text(ctx, w2, "" if v is None else v)
                cls = "num" if c.get("align") == "right" else ""
                tds.append(f'<td class="{cls}">{esc("" if v is None else v)}</td>')
        hl = ' class="hl"' if isinstance(r, dict) and r.get("highlight") else ""
        body.append(f"<tr{hl}>{''.join(tds)}</tr>")
    return f'<div class="tbl"><table><thead><tr>{"".join(head)}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def narrative(ctx, where, d):
    c = check_text(ctx, where + ".content", d.get("content", ""))
    if not c.strip():
        ctx.err(where, "'content' is required")
    style = d.get("style", "body")
    if style not in ("body", "aside", "flyout"):
        ctx.err(where, "'style' must be body, aside or flyout")
    return c, style


RENDER = {"trend-chart": trend_chart, "strip-chart": strip_chart, "heatmap": heatmap,
          "correlation-matrix": corr_matrix, "data-table": data_table}

CSS = """
:root{--ink:#1a1a1a;--ink2:#555;--ink3:#767676;--bg:#fffff8;--aside:#f9f6ee;--rule:#ccc;--red:#a02a2a;--amber:#8a6400;--green:#2a7a3a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.6 Georgia,'Times New Roman',serif}
main{max-width:1100px;margin:0 auto;padding:2rem 1.25rem 4rem}
h1,h2{font-weight:400;font-variant:small-caps;letter-spacing:.02em}h1{font-size:2.1rem;margin:.2rem 0}h2{font-size:1.5rem;margin:2.4rem 0 .3rem}
.sub{color:var(--ink2);font-style:italic;margin:0}.tags,.mono{font-family:ui-monospace,Menlo,Consolas,monospace}
.tags{font-size:.7rem;color:var(--ink3);margin:.6rem 0 1.4rem}.question{font-size:1.25rem;color:var(--ink2)}
.state{font-size:1.4rem;font-style:italic;color:var(--ink2);margin:.2rem 0 1.4rem;max-width:760px}.state strong{font-style:normal;color:var(--ink)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:0;margin:1.2rem 0 2rem;border-top:1px solid var(--rule)}
.kpi{padding:.7rem 1rem;border-left:4px solid var(--rule);border-bottom:1px solid var(--rule)}.kpi.red{border-left-color:var(--red)}.kpi.amber{border-left-color:var(--amber)}.kpi.green{border-left-color:var(--green)}
.kpi .l{font-size:.85rem;color:var(--ink2)}.kpi .v{font:1.7rem ui-monospace,Menlo,Consolas,monospace}.kpi .c,.kpi .s{font-size:.78rem;color:var(--ink3)}
.pair{display:grid;grid-template-columns:1fr 280px;gap:2rem;align-items:start;margin:1.2rem 0}
.aside{font-size:.88rem;font-style:italic;color:var(--ink2);line-height:1.55}.flyout{background:var(--aside);border:1px solid var(--rule);padding:.8rem 1rem;margin:1.2rem 0;font-size:.95rem}
figure{margin:0}figcaption{font-size:.85rem;font-style:italic;color:var(--ink3);text-align:center;margin-top:.3rem}
svg.chart{width:100%;height:auto}.grid{stroke:#e4e4e4;stroke-width:1}.tick{font:11px Georgia,serif;fill:#555}.axis{font:12px Georgia,serif;fill:#555}
.tbl{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.9rem}th{font-weight:400;font-variant:small-caps;color:var(--ink3);text-align:left;padding:.25rem .5rem;border-bottom:1px solid var(--rule)}
td{padding:.25rem .5rem;border-bottom:1px solid #eee}td.num,th.num{text-align:right;font-family:ui-monospace,Menlo,Consolas,monospace;font-variant-numeric:tabular-nums}tr.hl td{background:#f4efe0}
table.heat td{text-align:center;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.8rem}
.strip .tg-row{display:grid;grid-template-columns:7rem 3rem 1fr auto;gap:.6rem;align-items:center;font-size:.85rem;padding:2px 0}.tg-value{font-family:ui-monospace,Menlo,Consolas,monospace;text-align:right}
.tg-bar{display:block;height:10px;background:#eee}.tg-bar span{display:block;height:10px}.tg-note{font-size:.75rem;color:var(--ink3);font-style:italic}
.spark{vertical-align:middle}footer{margin-top:3rem;border-top:1px solid var(--rule);padding-top:.8rem;font-size:.8rem;color:var(--ink3)}
nav.toc a{display:block;font-size:.9rem;color:var(--ink2);text-decoration:none}
@media (max-width:800px){.pair{grid-template-columns:1fr}.strip .tg-row{grid-template-columns:5rem 2.5rem 1fr}.tg-note{display:none}}
@media print{body{background:#fff}.pair{break-inside:avoid}}
"""


def validate_and_render(data, min_cell=11):
    ctx = Ctx(min_cell, True)
    meta = data.get("meta") if isinstance(data, dict) else None
    if not isinstance(meta, dict):
        raise Invalid("meta: required")
    pl = meta.get("patient_level_source")
    if not isinstance(pl, bool):
        raise Invalid("meta.patient_level_source: must be true or false (say whether the data came from patient-level records; true applies the small-cell, date and identifier rules)")
    ctx.patient_level = pl
    title = need(ctx, "meta", meta, "title", str)
    question = need(ctx, "meta", meta, "question", str)
    gen = need(ctx, "meta", meta, "generated", str)
    sources = meta.get("sources")
    if not isinstance(sources, list) or not sources or not all(isinstance(s, str) and s.strip() for s in sources):
        ctx.err("meta.sources", "must name at least one source as text")
        sources = []
    for k, v in (("title", title), ("question", question), ("subtitle", meta.get("subtitle", "")), ("generated", gen)):
        check_text(ctx, "meta." + k, v or "", allow_dates=(k == "generated"))
    for i, s in enumerate(sources):
        check_text(ctx, f"meta.sources[{i}]", s)
    if question and len(question) > 300:
        ctx.err("meta.question", "keep it to one sentence")

    kpis = data.get("kpis", [])
    if not isinstance(kpis, list) or len(kpis) > 8:
        ctx.err("kpis", "at most 8 KPIs")
        kpis = []
    kpi_html = []
    for i, k in enumerate(kpis):
        w = f"kpis[{i}]"
        if not isinstance(k, dict):
            ctx.err(w, "must be an object")
            continue
        label = need(ctx, w, k, "label", str)
        source = need(ctx, w, k, "source", str)
        if "value" not in k or not (is_num(k["value"]) or isinstance(k["value"], str)):
            ctx.err(w, "'value' is required (a number or text)")
            continue
        check_text(ctx, w + ".label", label or "")
        check_text(ctx, w + ".source", source or "")
        if "n" in k:
            check_count(ctx, w + ".n", k["n"])
        if is_num(k["value"]):
            check_numeric_cell(ctx, w + ".value", k["value"])
        status = k.get("status")
        if status not in (None, "red", "amber", "green"):
            ctx.err(w, "'status' must be red, amber or green")
        v = num(k["value"]) if is_num(k["value"]) else check_text(ctx, w + ".value", k["value"])
        unit = check_text(ctx, w + ".unit", k.get("unit", ""))
        ctxt = check_text(ctx, w + ".context", k.get("context", ""))
        sp = numlist(ctx, w + ".sparkline", k["sparkline"], 2, 60) if "sparkline" in k else []
        kpi_html.append(f'<div class="kpi {esc(status or "")}"><div class="l">{esc(label)}</div>'
                        f'<div class="v">{esc(v)}<span class="u"> {esc(unit)}</span> {spark(sp, COLOURS["primary"]) if sp else ""}</div>'
                        f'<div class="c">{esc(ctxt)}</div><div class="s">Source: {esc(source)}</div></div>')

    sections = data.get("sections")
    if not isinstance(sections, list) or not sections:
        raise Invalid("sections: at least one section is required")
    if len(sections) > MAX_SECTIONS:
        ctx.err("sections", f"{len(sections)} sections; the limit is {MAX_SECTIONS}. Combine related topics")
    sec_html, toc = [], []
    for si, s in enumerate(sections[:MAX_SECTIONS + 4]):
        w = f"sections[{si}]"
        if not isinstance(s, dict):
            ctx.err(w, "must be an object")
            continue
        stitle = need(ctx, w, s, "title", str) or ""
        sid = f"s{si+1}"
        check_text(ctx, w + ".title", stitle)
        sl = need(ctx, w, s, "state_line", str) or ""
        check_text(ctx, w + ".state_line", sl)
        if words(sl) >= MAX_STATE_WORDS:
            ctx.err(w + ".state_line", f"{words(sl)} words; keep it under {MAX_STATE_WORDS}")
        if sl and not re.search(r"\d", sl):
            ctx.err(w + ".state_line", "state the conclusion with a number, not the topic")
        blocks = s.get("blocks")
        if not isinstance(blocks, list) or not blocks:
            ctx.err(w, "'blocks' is required")
            continue
        types = [b.get("type") if isinstance(b, dict) else None for b in blocks]
        if len({t for t in types if t in CHART_BLOCKS}) > MAX_CHART_TYPES_PER_SECTION:
            ctx.err(w, f"more than {MAX_CHART_TYPES_PER_SECTION} chart types in one section; split the section")
        for a, b in zip(types, types[1:]):
            if a in CHART_BLOCKS and b in CHART_BLOCKS:
                ctx.err(w, "two charts back to back; put a narrative or a table between them")
        parts, i = [], 0
        while i < len(blocks):
            b = blocks[i]
            bw = f"{w}.blocks[{i}]"
            if not isinstance(b, dict) or b.get("type") not in BLOCKS:
                ctx.err(bw, f"'type' must be one of {sorted(BLOCKS)}")
                i += 1
                continue
            t = b["type"]
            if t == "narrative":
                c, style = narrative(ctx, bw, b.get("data", b))
                cls = {"body": "", "aside": "aside", "flyout": "flyout"}[style]
                parts.append(f'<p class="{cls}">{rich(c)}</p>' if style != "flyout" else f'<div class="flyout">{rich(c)}</div>')
                i += 1
                continue
            d = b.get("data", {})
            cap = b.get("caption", "")
            if t in CHART_BLOCKS and (not isinstance(cap, str) or not cap.strip()):
                ctx.err(bw, "every chart needs a one-sentence caption")
            check_text(ctx, bw + ".caption", cap if isinstance(cap, str) else "")
            inner = RENDER[t](ctx, bw + ".data", d if isinstance(d, dict) else {})
            if t == "trend-chart" and inner:
                pass
            fig = f"<figure>{inner}<figcaption>{esc(cap)}</figcaption></figure>" if cap else inner
            nxt = blocks[i + 1] if i + 1 < len(blocks) else None
            nd = (nxt.get("data", nxt) if isinstance(nxt, dict) else {}) if isinstance(nxt, dict) and nxt.get("type") == "narrative" else None
            if nd is not None and nd.get("style") == "aside" and t != "correlation-matrix":
                c, _ = narrative(ctx, f"{w}.blocks[{i+1}]", nd)
                parts.append(f'<div class="pair"><div>{fig}</div><aside class="aside">{rich(c)}</aside></div>')
                i += 2
            else:
                parts.append(fig)
                i += 1
        sec_html.append(f'<section id="{sid}"><h2>{esc(stitle)}</h2><p class="state">{rich(sl)}</p>{"".join(parts)}</section>')
        toc.append(f'<a href="#{sid}">{esc(stitle)}</a>')

    if ctx.errors:
        raise Invalid("\n".join(ctx.errors))
    csp = "default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; script-src 'none'; form-action 'none'; base-uri 'none'"
    sub = f'<p class="sub">{esc(meta["subtitle"])}</p>' if meta.get("subtitle") else ""
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta http-equiv="Content-Security-Policy" content="{csp}"><title>{esc(title)}</title><style>{CSS}</style></head><body><main>'
            f'<h1>{esc(title)}</h1>{sub}<p class="tags">{" · ".join(esc(s) for s in sources)}</p>'
            f'<p class="question">{esc(question)}</p>'
            + (f'<div class="kpis">{"".join(kpi_html)}</div>' if kpi_html else "")
            + (f'<nav class="toc" aria-label="Contents">{"".join(toc)}</nav>' if len(toc) > 2 else "")
            + "".join(sec_html)
            + f'<footer>Generated {esc(gen)} from {esc(", ".join(sources))}. Aggregate figures only; small cells suppressed below {min_cell} where the source is patient-level.</footer>'
            + "</main></body></html>")


# ---- self-test -------------------------------------------------------------

def _good():
    return {
        "meta": {"title": "Invented clinic report", "question": "Did median wait fall after the new schedule?",
                 "generated": "2026-12", "sources": ["invented demo table"], "patient_level_source": True},
        "kpis": [{"label": "Median wait", "value": 31, "unit": "min", "source": "invented demo table", "status": "green",
                  "sparkline": [40, 38, 35, 33, 31], "n": 240, "context": "down from 40"}],
        "sections": [{"title": "Waiting time", "state_line": "Median wait fell from **40** to **31** minutes.",
                      "blocks": [
                          {"type": "trend-chart", "caption": "Median wait by month.",
                           "data": {"chart_type": "line", "labels": ["Jan", "Feb", "Mar", "Apr"], "y_label": "minutes",
                                    "datasets": [{"label": "Wait", "values": [40, 38, 33, 31]}]}},
                          {"type": "narrative", "data": {"content": "**Wait** fell in each month shown.", "style": "aside"}},
                          {"type": "data-table", "data": {"columns": [{"key": "m", "header": "Month"}, {"key": "w", "header": "Wait", "align": "right"},
                                                                     {"key": "n", "header": "N", "align": "right"}],
                                                          "rows": [{"m": "Jan", "w": 40, "n": 60}, {"m": "Apr", "w": 31, "n": 58}]}}]}],
    }


def self_test():
    import copy
    fails = 0

    def expect(name, mutate, want_ok, needle=""):
        nonlocal fails
        d = copy.deepcopy(_good())
        mutate(d)
        try:
            out = validate_and_render(d)
            ok, msg = True, out
        except Invalid as e:
            ok, msg = False, str(e)
        good = (ok == want_ok) and (want_ok or needle in msg)
        print(("PASS " if good else "FAIL ") + name)
        fails += 0 if good else 1
        return msg if ok else None

    out = expect("valid report builds", lambda d: None, True)
    if out:
        for bad in ("<script", "http:", "https:", "<img", "<link", "href=\"http", "@import", "onerror"):
            if bad in out:
                print("FAIL output contains", bad)
                fails += 1
        if out.count("<svg") < 2:
            print("FAIL charts missing")
            fails += 1
    expect("html in text is escaped", lambda d: d["meta"].update(title="<b>x</b>"), True)
    expect("ninth section refused", lambda d: d.update(sections=[d["sections"][0]] * 9), False, "limit is 8")
    expect("pie refused", lambda d: d["sections"][0]["blocks"][0]["data"].update(chart_type="pie"), False, "not allowed")
    expect("donut refused", lambda d: d["sections"][0]["blocks"][0]["data"].update(chart_type="donut"), False, "not allowed")
    expect("four series refused", lambda d: d["sections"][0]["blocks"][0]["data"]["datasets"].extend(
        [{"label": f"s{i}", "values": [1, 2, 3, 4]} for i in range(3)]), False, "1 to 3 series")
    expect("chart without caption refused", lambda d: d["sections"][0]["blocks"][0].update(caption=""), False, "caption")
    expect("long state line refused", lambda d: d["sections"][0].update(state_line="one " * 25 + "9"), False, "words")
    expect("state line without a number refused", lambda d: d["sections"][0].update(state_line="Wait improved a lot"), False, "number")
    expect("kpi without source refused", lambda d: d["kpis"][0].pop("source"), False, "'source' is required")
    expect("small cell refused", lambda d: d["sections"][0]["blocks"][2]["data"]["rows"][0].update(n=4), False, "small-cell")
    expect("small cell allowed when not patient level", lambda d: (d["meta"].update(patient_level_source=False),
           d["sections"][0]["blocks"][2]["data"]["rows"][0].update(n=4)), True)
    expect("full date refused", lambda d: d["sections"][0]["blocks"][0]["data"]["labels"].__setitem__(0, "2026-01-15"), False, "full date")
    expect("identifier refused", lambda d: d["sections"][0]["blocks"][1]["data"].update(content="Patient 123456789 improved"), False, "identifier")
    expect("link refused", lambda d: d["sections"][0]["blocks"][1]["data"].update(content="see https://example.com"), False, "link")
    expect("patient_level_source must be stated", lambda d: d["meta"].pop("patient_level_source"), False, "patient_level_source")
    expect("two charts back to back refused", lambda d: d["sections"][0]["blocks"].insert(1, copy.deepcopy(d["sections"][0]["blocks"][0])), False, "back to back")
    expect("nan refused", lambda d: d["sections"][0]["blocks"][0]["data"]["datasets"][0]["values"].__setitem__(0, float("nan")), False, "finite")
    expect("value count mismatch refused", lambda d: d["sections"][0]["blocks"][0]["data"]["datasets"][0].update(values=[1, 2]), False, "values for")
    def tbl(d):
        return d["sections"][0]["blocks"][2]["data"]

    def trend(d):
        return d["sections"][0]["blocks"][0]["data"]
    expect("trend block-level counts refused", lambda d: trend(d).update(counts=True, datasets=[{"label": "W", "values": [40, 3, 33, 31]}]), False, "small-cell")
    expect("trend dataset-level counts refused", lambda d: trend(d).update(datasets=[{"label": "W", "counts": True, "values": [40, 3, 33, 31]}]), False, "small-cell")
    expect("trend small value without counts flag builds", lambda d: trend(d).update(datasets=[{"label": "W", "values": [40, 3, 33, 31]}]), True)
    expect("table block-level counts refused", lambda d: (tbl(d).update(counts=True), tbl(d)["rows"][0].update(w=3)), False, "small-cell")
    expect("table column-level counts refused", lambda d: (tbl(d)["columns"][1].update(counts=True), tbl(d)["rows"][0].update(w=3)), False, "small-cell")
    expect("day-first date in subtitle refused", lambda d: d["meta"].update(subtitle="Seen on 15 January 2026"), False, "full date")
    expect("day-first short date in kpi refused", lambda d: d["kpis"][0].update(context="seen 03 Jan 2026"), False, "full date")
    expect("day-first date with of refused", lambda d: d["meta"].update(subtitle="the 3rd of March 2026"), False, "full date")
    expect("numeric identifier in table refused", lambda d: tbl(d)["rows"][0].update(w=123456789012), False, "identifier")
    expect("numeric identifier in kpi refused", lambda d: d["kpis"][0].update(value=123456789012), False, "identifier")
    expect("measure column may hold a large number", lambda d: (tbl(d)["columns"][1].update(measure=True), tbl(d)["rows"][0].update(w=123456789012)), True)
    expect("string count in count column refused", lambda d: tbl(d)["rows"][0].update(n="3"), False, "must be a number")
    expect("string kpi n refused", lambda d: d["kpis"][0].update(n="3"), False, "must be a number")
    print("self-test:", "FAILED" if fails else "all passed")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report", nargs="?")
    ap.add_argument("-o", "--output")
    ap.add_argument("--min-cell", type=int, default=11)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.report or not a.output:
        ap.print_usage(sys.stderr)
        return 2
    src, dst = Path(a.report), Path(a.output)
    if src.resolve() == dst.resolve():
        print("output must differ from the input", file=sys.stderr)
        return 2
    if dst.exists():
        print(f"refusing to overwrite {dst}", file=sys.stderr)
        return 2
    try:
        data = json.loads(src.read_text(encoding="utf-8"), parse_constant=lambda c: (_ for _ in ()).throw(ValueError("NaN or Infinity")))
    except Exception as e:
        print(f"not valid JSON: {e}", file=sys.stderr)
        return 1
    try:
        out = validate_and_render(data, a.min_cell)
    except Invalid as e:
        print("report data broke a rule; nothing written:\n" + str(e), file=sys.stderr)
        return 1
    dst.write_text(out, encoding="utf-8")
    print(f"wrote {dst} ({len(out)} bytes); no script, no network, no images")
    return 0


if __name__ == "__main__":
    sys.exit(main())

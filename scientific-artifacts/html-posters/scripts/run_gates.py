#!/usr/bin/env python3
"""Run the poster gates in order and write GATE_REPORT.json.

Written for Biorouter. The gate order, the measured quantities and the idea of
one report that lists every failure come from the ARIS paper-poster-html
skill (MIT, wanshuiyin). This code is new: it is not a copy of ARIS's
run_gates.py and takes nothing from posterly's current source.

The one rule that matters most: a gate that could not run has NOT passed.
Every gate ends in exactly one of PASS, FAIL or NOT_RUN. The overall verdict is
PASS only when every gate is PASS. A missing browser, a missing PDF tool, a
crashed gate or a gate skipped after --fail-fast is NOT_RUN, never a pass.

Usage:
  python3 -I run_gates.py poster.html --tokens tokens.json --manifest FIGURE_MANIFEST.json
  python3 -I run_gates.py --self-test

Exit codes: 0 every gate PASS; 1 at least one gate FAIL; 3 no FAIL but at
least one gate NOT_RUN (the poster is unverified); 2 usage error.

Standard library only. The measure gate drives Chromium through Playwright
(python3 -m pip install playwright, then use the person's installed Chrome with
--channel chrome, or install Chromium only after the person agrees). The pdf
gate reads the PDF with Poppler's pdfinfo or with pypdfium2, never PyMuPDF.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

PASS, FAIL, NOT_RUN = "PASS", "FAIL", "NOT_RUN"
ORDER = ["source", "style", "assets", "measure", "pdf"]
DPI = 96.0
UNITS_IN = {"in": 1.0, "cm": 1 / 2.54, "mm": 1 / 25.4, "px": 1 / DPI, "pt": 1 / 72.0}

MEASURE_JS = r"""
() => {
  const box = (el) => { const r = el.getBoundingClientRect();
    return {x: r.left, y: r.top, w: r.width, h: r.height, bottom: r.bottom}; };
  const poster = document.querySelector('.poster');
  const cols = Array.from(document.querySelectorAll('[data-role="column"]')).map(c => ({
    ...box(c),
    cards: Array.from(c.querySelectorAll('[data-role="card"]')).map(box)}));
  const footer = document.querySelector('[data-role="footer"]');
  const clipped = Array.from(document.querySelectorAll('.poster *')).filter(el => {
    const cs = getComputedStyle(el);
    return cs.overflow !== 'visible' && (el.scrollHeight > el.clientHeight + 2 ||
      el.scrollWidth > el.clientWidth + 2); }).map(el => el.className || el.tagName);
  const mj = document.querySelectorAll('mjx-merror, .MathJax_Error').length;
  const unrendered = /\$\$[^$]+\$\$|\\\(|\\\[/.test(document.body.innerText) ? 1 : 0;
  return {poster: poster ? box(poster) : null, columns: cols,
          footer: footer ? box(footer) : null, clipped, mathjax_errors: mj + unrendered};
}
"""


def result(status, **info):
    return {"status": status, **info}


# ---------------------------------------------------------------- parsing
class Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags, self.imgs, self.refs, self.inline_styles = [], [], [], 0
        self.css, self.text, self._in_style, self.roles = [], [], False, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append((tag, a))
        if tag == "style":
            self._in_style = True
        if "style" in a:
            self.inline_styles += 1
        if tag == "img":
            self.imgs.append(a)
        for k in ("src", "href"):
            if a.get(k):
                self.refs.append((tag, k, a[k]))
        if a.get("data-role"):
            self.roles.append(a["data-role"])

    def handle_endtag(self, tag):
        if tag == "style":
            self._in_style = False

    def handle_data(self, data):
        (self.css if self._in_style else self.text).append(data)


def scan(path: Path) -> Scan:
    s = Scan()
    s.feed(path.read_text(encoding="utf-8"))
    return s


def page_size_in(css: str):
    m = re.search(r"@page\s*\{[^}]*size\s*:\s*([\d.]+)\s*(in|cm|mm|px|pt)\s+([\d.]+)\s*(in|cm|mm|px|pt)", css)
    if not m:
        return None
    return float(m[1]) * UNITS_IN[m[2]], float(m[3]) * UNITS_IN[m[4]]



NAMED_COLOURS = set("""aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown
burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod
darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen
darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue
firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew
hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan
lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray
lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine mediumblue mediumorchid
mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream
mistyrose moccasin navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen
paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple rebeccapurple red rosybrown royalblue
saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue slategray slategrey snow springgreen
steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen""".split())
COLOUR_FUNCS = r"(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color|color-mix|light-dark)\s*\("
HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})(?![0-9a-zA-Z_-])")
SKIP_PROPS = {"font-family", "font", "content", "grid-area", "grid-template-areas", "animation-name", "animation",
              "transition-property", "will-change", "src", "counter-reset", "counter-increment", "quotes"}


def norm_hex(h):
    h = h.lower().lstrip("#")
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h)
    return "#" + (h[:6] if len(h) == 8 and h[6:] == "ff" else h)


def declarations(body):
    for m in re.finditer(r"([\w-]+)\s*:\s*([^;{}]+)", body):
        yield m[1].lower(), m[2]


def colours_in(value, prop):
    """Return (hexes, others): normalised hex literals and any other colour syntax in one value."""
    v = re.sub(r"url\([^)]*\)", " ", value)
    v = re.sub(r"(['\"]).*?\1", " ", v)
    hexes = {norm_hex(h) for h in HEX_RE.findall(v)}
    others = [m.group(0).strip(" (").lower() for m in re.finditer(COLOUR_FUNCS, v, re.I)]
    if prop not in SKIP_PROPS:
        for w in re.findall(r"(?<![\w#.-])[a-zA-Z]+(?![\w(-])", HEX_RE.sub(" ", v)):
            if w.lower() in NAMED_COLOURS:
                others.append(w.lower())
    return hexes, others

# ------------------------------------------------------------------ gates
def gate_source(html: Path, s: Scan):
    problems, css = [], "".join(s.css)
    if page_size_in(css) is None:
        problems.append("no @page { size: W H } rule with a unit")
    if sum(1 for t, a in s.tags if "poster" in a.get("class", "").split()) != 1:
        problems.append("expected exactly one element with class poster")
    if "column" not in s.roles or "footer" not in s.roles or "card" not in s.roles:
        problems.append('need data-role="column", "card" and "footer" elements')
    loading = {"img": ("src", "srcset"), "script": ("src",), "source": ("src", "srcset"), "video": ("src", "poster"),
               "audio": ("src",), "iframe": ("src",), "embed": ("src",), "object": ("data",), "track": ("src",),
               "input": ("src",), "link": ("href",), "image": ("href", "xlink:href"), "use": ("href", "xlink:href")}
    for tag, a in s.tags:
        for k in loading.get(tag, ()):
            v = (a.get(k) or "").strip()
            if not v:
                continue
            if re.search(r"(?:^|[\s,])(?:https?:)?//", v):
                problems.append(f"remote {k} on <{tag}>: {v[:60]} (use a local copy)")
            elif k != "srcset" and not v.startswith(("#", "data:")) and not (html.parent / v.split("?")[0]).exists():
                problems.append(f"missing file for {k}={v[:60]}")
    # Ordinary <a href> links (a paper DOI, a lab page) are text, not resources: they are allowed.
    remote_css = r"(?:https?:)?//"
    for m in re.finditer(r"url\(\s*(['\"]?)([^'\")]*)\1\s*\)", css, re.I):
        target = m[2].strip()
        if re.match(remote_css, target, re.I):
            problems.append(f"remote url() in CSS: {target[:60]}")
        elif target and not target.startswith(("#", "data:")) and not re.match(r"(?i)(var|attr)\(", target) \
                and not (html.parent / target.split("?")[0].split("#")[0]).exists():
            problems.append(f"missing file for CSS url({target[:60]})")
    # image-set() and -webkit-image-set() may take a bare quoted string instead of url().
    for m in re.finditer(r"image-set\(((?:[^()]|\([^()]*\))*)\)", css, re.I):
        for q in re.finditer(r"(['\"])(.*?)\1", m[1]):
            target = q[2].strip()
            if re.match(remote_css, target, re.I):
                problems.append(f"remote image-set() string in CSS: {target[:60]}")
            elif target and not target.startswith(("#", "data:")) and not (html.parent / target.split("?")[0]).exists():
                problems.append(f"missing file for CSS image-set({target[:60]})")
    if re.search(r"@import\s+(?:url\(\s*)?['\"]?\s*(https?:)?//", css, re.I):
        problems.append("remote @import in CSS")
    body = " ".join(s.text)
    for pat in (r"\bTODO\b", r"\bFIXME\b", r"\\ref\{", r"\[\?\]", r"\bLorem ipsum\b"):
        if re.search(pat, body):
            problems.append(f"leftover placeholder text matching {pat}")
    return result(FAIL if problems else PASS, problems=problems)


def gate_style(s: Scan, tokens_path):
    problems, css = [], "".join(s.css)
    roots = list(re.finditer(r":root\s*\{(.*?)\}", css, re.S))
    outside = css
    for r in roots:
        outside = outside.replace(r[0], "")
    out_hex, out_other = set(), set()
    for body in re.findall(r"\{([^{}]*)\}", outside):
        for prop, val in declarations(body):
            h, o = colours_in(val, prop)
            out_hex |= h
            out_other |= set(o)
    # Colour written as a presentation attribute (inline SVG fill="#f00", a bgcolor) is outside :root too.
    colour_attrs = ("fill", "stroke", "color", "bgcolor", "text", "link", "vlink", "alink", "stop-color",
                    "flood-color", "lighting-color", "text-decoration-color")
    for tag, a in s.tags:
        for k in colour_attrs:
            if a.get(k):
                h, o = colours_in(a[k], k)
                out_hex |= h
                out_other |= set(o)
    if out_hex:
        problems.append(f"hex colours outside :root tokens: {sorted(out_hex)[:6]}")
    if out_other:
        problems.append(f"colours written other than as :root tokens (rgb(), hsl(), a colour name and so on): {sorted(out_other)[:6]}")
    if s.inline_styles:
        problems.append(f"{s.inline_styles} inline style attribute(s)")
    allowed = None
    if tokens_path:
        try:
            tok = json.loads(Path(tokens_path).read_text(encoding="utf-8"))
            allowed = {norm_hex(v) for v in tok.values() if isinstance(v, str) and HEX_RE.fullmatch(v)}
        except (OSError, ValueError, AttributeError) as e:
            return result(NOT_RUN, reason=f"token file unreadable: {e}")
    used, root_other = set(), set()
    for r in roots:
        for prop, val in declarations(r[1]):
            h, o = colours_in(val, prop)
            used |= h
            root_other |= set(o)
    if root_other:
        problems.append(f"colours in :root not written as hex tokens: {sorted(root_other)[:6]}")
    if allowed is not None and used:
        extra = used - allowed
        if extra:
            problems.append(f"colours in :root not in the token pack: {sorted(extra)}")
    if len(used) + len(root_other) > 12:
        problems.append("more than 12 distinct colours in :root")
    if problems:
        return result(FAIL, problems=problems)
    if allowed is None:
        return result(NOT_RUN, reason="no --tokens given; the check that :root colours come from the token pack was not run")
    return result(PASS, problems=problems)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def gate_assets(html: Path, s: Scan, manifest_path, waive_count: bool):
    if not manifest_path:
        return result(NOT_RUN, reason="no --manifest given; figure provenance was not checked")
    try:
        man = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
        entries = {e["id"]: e for e in man["figures"]}
    except (OSError, ValueError, KeyError, TypeError) as e:
        return result(FAIL, problems=[f"manifest unreadable or malformed: {e}"])
    problems, paper_figs = [], 0
    for img in s.imgs:
        aid, src = img.get("data-asset-id"), img.get("src", "")
        if img.get("data-source") != "paper":
            continue
        paper_figs += 1
        e = entries.get(aid)
        if not e:
            problems.append(f"img {src}: data-asset-id {aid!r} not in manifest")
            continue
        f = html.parent / src
        if not f.is_file():
            problems.append(f"img {src}: file missing")
        elif sha256(f) != e.get("sha256"):
            problems.append(f"img {src}: sha256 differs from manifest")
        for k in ("source_document", "page", "dpi"):
            if e.get(k) in (None, ""):
                problems.append(f"manifest entry {aid}: missing {k}")
    if paper_figs < 2 and not waive_count:
        problems.append(f"{paper_figs} paper figure(s); need at least 2 (or --waive-figure-count with the person's OK)")
    return result(FAIL if problems else PASS, problems=problems, paper_figures=paper_figs)


def evaluate_geometry(g, canvas_px, lim):
    """Pure check of measured geometry. Returns (status, problems, numbers)."""
    problems, nums = [], {}
    if not g or not g.get("poster"):
        return FAIL, ["no .poster element was measured"], nums
    cols = g.get("columns") or []
    if not cols:
        return FAIL, ["no data-role=column elements measured"], nums
    for i, c in enumerate(cols):
        if not c.get("cards"):
            problems.append(f"column {i + 1} has no cards (an empty column is a failure)")
    if not g.get("footer"):
        problems.append("no data-role=footer element measured")
    bottoms = [max(k["bottom"] for k in c["cards"]) for c in cols if c.get("cards")]
    if bottoms:
        nums["spread_px"] = round(max(bottoms) - min(bottoms), 1)
        if nums["spread_px"] > lim["max_spread"]:
            problems.append(f"column bottoms differ by {nums['spread_px']} px (limit {lim['max_spread']})")
    if bottoms and g.get("footer"):
        gaps = [round(g["footer"]["y"] - b, 1) for b in bottoms]
        nums["footer_gap_px"] = gaps
        if any(x < lim["min_gap"] or x > lim["max_gap"] for x in gaps):
            problems.append(f"footer gap {gaps} outside [{lim['min_gap']}, {lim['max_gap']}] px")
    p = g["poster"]
    nums["poster_px"] = [round(p["w"], 1), round(p["h"], 1)]
    if abs(p["w"] - canvas_px[0]) > 2 or abs(p["h"] - canvas_px[1]) > 2:
        problems.append(f"poster box {nums['poster_px']} differs from the @page size {list(map(round, canvas_px))} by more than 2 px")
    for c in cols:
        for k in c.get("cards", []):
            if k["bottom"] > p["y"] + p["h"] + 1:
                problems.append("a card extends past the poster bottom")
                break
    if g.get("clipped"):
        problems.append(f"clipped content in {len(g['clipped'])} element(s): {g['clipped'][:3]}")
    if g.get("mathjax_errors"):
        problems.append("unrendered or erroring math")
    return (FAIL if problems else PASS), problems, nums


def collect_geometry(html: Path, canvas_px, args):
    """Open the poster in print emulation. Returns (geometry, pdf_path) or raises RuntimeError."""
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        raise RuntimeError("playwright is not installed (python3 -m pip install playwright)")
    pdf = html.with_name(html.stem + "_preview.pdf")
    try:
        with sync_playwright() as pw:
            kw = {"channel": args.channel} if args.channel else {}
            browser = pw.chromium.launch(**kw)
            page = browser.new_page(viewport={"width": round(canvas_px[0]), "height": round(canvas_px[1])})
            page.emulate_media(media="print")
            page.goto(html.resolve().as_uri())
            page.wait_for_load_state("networkidle")
            page.evaluate("() => window.MathJax && MathJax.startup && MathJax.startup.promise ? MathJax.startup.promise : null")
            geom = page.evaluate(MEASURE_JS)
            page.pdf(path=str(pdf), prefer_css_page_size=True, print_background=True)
            browser.close()
    except Exception as e:  # browser missing, launch failure, timeout
        raise RuntimeError(f"browser run failed: {type(e).__name__}: {str(e)[:200]}")
    return geom, pdf


def gate_measure(html: Path, canvas, args, state):
    if canvas is None:
        return result(NOT_RUN, reason="canvas size unknown, so nothing to measure against")
    cpx = (canvas[0] * DPI, canvas[1] * DPI)
    lim = {"max_spread": args.max_spread, "min_gap": args.min_gap, "max_gap": args.max_gap}
    if args.geometry_json:
        if not args.allow_supplied_geometry:
            return result(NOT_RUN, reason="geometry was supplied, not measured; add --allow-supplied-geometry only to test the gate logic")
        geom, evidence = json.loads(Path(args.geometry_json).read_text(encoding="utf-8")), "supplied"
    else:
        try:
            geom, state["pdf"] = collect_geometry(html, cpx, args)
        except RuntimeError as e:
            return result(NOT_RUN, reason=str(e))
        evidence = "live"
    status, problems, nums = evaluate_geometry(geom, cpx, lim)
    if evidence == "supplied" and status == PASS:
        # Supplied numbers were never measured by a browser, so they cannot pass the gate.
        return result(NOT_RUN, reason="geometry was supplied, not measured; the gate logic accepted it but the poster is unmeasured",
                      problems=problems, evidence=evidence, logic_status=PASS, **nums)
    return result(status, problems=problems, evidence=evidence, **nums)


def pdf_pages_and_size(pdf: Path):
    if shutil.which("pdfinfo"):
        out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, timeout=60)
        if out.returncode != 0:
            raise RuntimeError("pdfinfo could not read the file")
        pages = int(re.search(r"^Pages:\s+(\d+)", out.stdout, re.M)[1])
        m = re.search(r"^Page size:\s+([\d.]+) x ([\d.]+) pts", out.stdout, re.M)
        return pages, (float(m[1]) / 72.0, float(m[2]) / 72.0)
    try:
        import pypdfium2 as pdfium  # type: ignore
    except ImportError:
        raise RuntimeError("neither Poppler pdfinfo nor pypdfium2 is available")
    doc = pdfium.PdfDocument(str(pdf))
    w, h = doc[0].get_size()
    return len(doc), (w / 72.0, h / 72.0)


def gate_pdf(html: Path, canvas, args, state):
    pdf = Path(args.pdf) if args.pdf else state.get("pdf")
    if pdf is None or not Path(pdf).is_file():
        return result(NOT_RUN, reason="no PDF to check (the measure gate makes one; or pass --pdf)")
    if canvas is None:
        return result(NOT_RUN, reason="canvas size unknown")
    try:
        pages, (w, h) = pdf_pages_and_size(Path(pdf))
    except (RuntimeError, OSError, ValueError, TypeError, subprocess.SubprocessError) as e:
        return result(NOT_RUN, reason=str(e))
    problems, mb = [], Path(pdf).stat().st_size / 1e6
    if pages != 1:
        problems.append(f"{pages} pages (need 1)")
    if abs(w - canvas[0]) > 0.005 * canvas[0] or abs(h - canvas[1]) > 0.005 * canvas[1]:
        problems.append(f"PDF page {w:.2f} x {h:.2f} in differs from @page {canvas[0]:.2f} x {canvas[1]:.2f} in by more than 0.5 percent")
    if mb > args.max_mb:
        problems.append(f"{mb:.1f} MB (limit {args.max_mb})")
    return result(FAIL if problems else PASS, problems=problems, pages=pages, size_mb=round(mb, 2))


# ------------------------------------------------------------- orchestration
def run(args):
    html = Path(args.html)
    gates = {}
    state = {}
    try:
        s = scan(html)
    except (OSError, UnicodeDecodeError) as e:
        print(f"cannot read {html}: {e}", file=sys.stderr)
        return 2, None
    canvas = page_size_in("".join(s.css))
    runners = {
        "source": lambda: gate_source(html, s),
        "style": lambda: gate_style(s, args.tokens),
        "assets": lambda: gate_assets(html, s, args.manifest, args.waive_figure_count),
        "measure": lambda: gate_measure(html, canvas, args, state),
        "pdf": lambda: gate_pdf(html, canvas, args, state),
    }
    stop = False
    for name in ORDER:
        if stop:
            gates[name] = result(NOT_RUN, reason="skipped after --fail-fast")
            continue
        try:
            gates[name] = runners[name]()
        except Exception as e:  # a crashed gate has not passed
            gates[name] = result(NOT_RUN, reason=f"gate crashed: {type(e).__name__}: {str(e)[:200]}")
        if args.fail_fast and gates[name]["status"] != PASS:
            stop = True
    not_passed = [n for n in ORDER if gates[n]["status"] != PASS]
    if any(gates[n]["status"] == FAIL for n in ORDER):
        overall, code = FAIL, 1
    elif not_passed:
        overall, code = NOT_RUN, 3
    else:
        overall, code = PASS, 0
    report = {"schema": 2, "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "poster": str(html), "overall": overall, "not_passed": not_passed, "gates": gates}
    out = Path(args.report) if args.report else html.with_name("GATE_REPORT.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    for n in ORDER:
        g = gates[n]
        extra = g.get("reason") or "; ".join(g.get("problems", [])[:2])
        print(f"{n:8s} {g['status']:8s} {extra}")
    print(f"overall  {overall}  (report: {out})")
    return code, report


def self_test():
    lim = {"max_spread": 5, "min_gap": 30, "max_gap": 50}
    cpx = (1000, 500)
    card = lambda b: {"y": b - 100, "bottom": b}
    good = {"poster": {"x": 0, "y": 0, "w": 1000, "h": 500, "bottom": 500}, "footer": {"y": 460, "bottom": 500},
            "columns": [{"cards": [card(420)]}, {"cards": [card(421)]}], "clipped": [], "mathjax_errors": 0}
    cases = [("good", good, PASS)]
    bad = json.loads(json.dumps(good)); bad["columns"][1]["cards"] = [card(380)]
    cases.append(("spread too large", bad, FAIL))
    empty = json.loads(json.dumps(good)); empty["columns"][0]["cards"] = []
    cases.append(("empty column", empty, FAIL))
    nofoot = json.loads(json.dumps(good)); nofoot["footer"] = None
    cases.append(("no footer", nofoot, FAIL))
    clip = json.loads(json.dumps(good)); clip["clipped"] = ["card"]
    cases.append(("clipped", clip, FAIL))
    cases.append(("nothing measured", None, FAIL))
    ok = True
    for name, g, want in cases:
        got = evaluate_geometry(g, cpx, lim)[0]
        ok &= got == want
        print(f"self-test {name:18s} want {want} got {got}")
    # a gate that cannot run must not pass
    a = argparse.Namespace(geometry_json=None, allow_supplied_geometry=False, channel=None,
                           max_spread=5, min_gap=30, max_gap=50)
    r = gate_measure(Path("/nonexistent/poster.html"), None, a, {})
    ok &= r["status"] == NOT_RUN
    print(f"self-test unknown canvas       want {NOT_RUN} got {r['status']}")
    # style and source gates must refuse what the guide says they refuse
    import tempfile
    def poster(css, body=""):
        return ('<style>@page{size:10in 5in}' + css + '</style><div class="poster"><div data-role="column">'
                '<div data-role="card">x</div></div><div data-role="footer">f' + body + '</div></div>')
    NO_TOKENS = object()
    def gates(css, body="", tokens=None):
        with tempfile.TemporaryDirectory() as d:
            h = Path(d) / "p.html"; h.write_text(poster(css, body), encoding="utf-8")
            if tokens is None:
                (Path(d) / "tokens.json").write_text(json.dumps({"ink": "#1f2933", "paper": "#ffffff"}))
                tokens = str(Path(d) / "tokens.json")
            elif tokens is NO_TOKENS:
                tokens = None
            sc = scan(h)
            return gate_source(h, sc)["status"], gate_style(sc, tokens)["status"]
    root = ":root{--a:#1f2933;--b:#fff}"
    for name, css, body, want in [
        ("clean poster", root + "p{color:var(--a)}", "", (PASS, PASS)),
        ("8-digit hex outside", root + "p{color:#1f2933ff}", "", (PASS, FAIL)),
        ("rgb() outside", root + "p{color:rgb(255,0,0)}", "", (PASS, FAIL)),
        ("hsl() outside", root + "p{background:hsl(0 50% 50%)}", "", (PASS, FAIL)),
        ("named colour outside", root + "p{border:1px solid red}", "", (PASS, FAIL)),
        ("3-digit hex in root, 13 colours", ":root{" + "".join(f"--c{i}:#{i:x}{i:x}{i:x};" for i in range(13)) + "}", "", (PASS, FAIL)),
        ("rgb() in root", ":root{--a:rgb(1,2,3)}", "", (PASS, FAIL)),
        ("remote @import", root + '@import "https://x.test/a.css";', "", (FAIL, PASS)),
        ("remote link href", root, '<link rel="stylesheet" href="https://x.test/a.css">', (FAIL, PASS)),
        ("paper link in footer", root, '<a href="https://doi.org/10.1/x">paper</a>', (PASS, PASS)),
        ("uppercase remote url()", root + "p{background:URL(HTTPS://x.test/a.png)}", "", (FAIL, PASS)),
        ("protocol-relative url()", root + "p{background:url(//x.test/a.png)}", "", (FAIL, PASS)),
        ("missing local url()", root + "p{background:url(nope/a.png)}", "", (FAIL, PASS)),
        ("data url()", root + "p{background:url(data:image/png;base64,AAAA)}", "", (PASS, PASS)),
        ("remote image-set string", root + 'p{background:image-set("https://x.test/a.png" 1x)}', "", (FAIL, PASS)),
        ("remote -webkit-image-set", root + 'p{background:-webkit-image-set("//x.test/a.png" 1x)}', "", (FAIL, PASS)),
        ("svg fill hex attribute", root, '<svg><rect fill="#ff0000"/></svg>', (PASS, FAIL)),
        ("svg stroke name attribute", root, '<svg><rect stroke="red"/></svg>', (PASS, FAIL)),
        ("svg currentColor", root, '<svg><rect fill="currentColor" stroke="none"/></svg>', (PASS, PASS)),
        ("no token file", root, "", "NO_TOKENS"),
    ]:
        if want == "NO_TOKENS":
            got, want = gates(css, body, NO_TOKENS), (PASS, NOT_RUN)
            ok &= got == want
            print(f"self-test {name:32s} want {want} got {got}")
            continue
        got = gates(css, body)
        ok &= got == want
        print(f"self-test {name:32s} want {want} got {got}")
    # supplied geometry is never a pass, even when its numbers are good
    with tempfile.TemporaryDirectory() as d:
        gj = Path(d) / "g.json"; gj.write_text(json.dumps(good))
        a2 = argparse.Namespace(geometry_json=str(gj), allow_supplied_geometry=True, channel=None,
                                max_spread=5, min_gap=30, max_gap=50)
        r = gate_measure(Path(d) / "p.html", (1000 / DPI, 500 / DPI), a2, {})
        ok &= r["status"] == NOT_RUN and r.get("logic_status") == PASS
        print(f"self-test supplied geometry     want {NOT_RUN} got {r['status']}")
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / "t.json"; t.write_text(json.dumps({"ink": "#1F2933", "paper": "#ffffff"}))
        got = gates(root, "", str(t))[1]
        ok &= got == PASS
        print(f"self-test short hex vs token pack   want {PASS} got {got}")
    return 0 if ok else 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("html", nargs="?")
    p.add_argument("--tokens"); p.add_argument("--manifest"); p.add_argument("--report")
    p.add_argument("--pdf", help="check this PDF instead of the one the measure gate makes")
    p.add_argument("--channel", help="Playwright browser channel, for example chrome (uses the installed Chrome)")
    p.add_argument("--fail-fast", action="store_true")
    p.add_argument("--waive-figure-count", action="store_true")
    p.add_argument("--geometry-json"); p.add_argument("--allow-supplied-geometry", action="store_true")
    p.add_argument("--max-spread", type=float, default=5.0)
    p.add_argument("--min-gap", type=float, default=30.0)
    p.add_argument("--max-gap", type=float, default=50.0)
    p.add_argument("--max-mb", type=float, default=20.0)
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.html:
        p.error("html path required")
    return run(a)[0]


if __name__ == "__main__":
    sys.exit(main())

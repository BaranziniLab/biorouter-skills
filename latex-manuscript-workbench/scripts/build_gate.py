#!/usr/bin/env python3
"""Build gate for a LaTeX or Typst manuscript: sandboxed build, log reading, PDF checks.

Part of the latex-manuscript-workbench skill. Standard library only, plus the
Poppler tools pdfinfo, pdffonts, pdftotext and pdftoppm when installed.

Every build goes through tex_sandbox.py (no shell escape, no network, writes only
to the build folder). Gates end PASS, FAIL or NOT_RUN. The overall answer is PASS
only when every gate is PASS, so a gate that could not run is never counted as a
pass. Exit codes: 0 all PASS, 1 any FAIL, 3 nothing failed but something did not
run, 2 bad usage.

  python3 -I build_gate.py PROJECT --main main.tex [--engine pdflatex|xelatex|lualatex|typst]
        [--max-pages N] [--max-mb 10] [--residue] [--json] [--keep-build]
        [--allow-overfull-pt 20] [--self-test]

Gates: build, log, pages, fonts, text, render.
  log     reads the .log: errors, undefined references and citations, missing files,
          and overfull boxes by size and by where they happen.
  render  rasterises every page, checks none is blank, and reports per-page text and
          image counts. This is the fallback when no one can look at the pages; it
          does not replace a person (or a vision-capable model) reading them.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STATUS = ("PASS", "FAIL", "NOT_RUN")


def tool(name):
    return shutil.which(name)


def run_cmd(cmd, timeout=120):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired) as e:
        return 99, "", str(e)


class Gates:
    def __init__(self):
        self.rows = []

    def add(self, name, status, detail, findings=None):
        assert status in STATUS
        self.rows.append({"gate": name, "status": status, "detail": detail, "findings": findings or []})

    def overall(self):
        st = [r["status"] for r in self.rows]
        if "FAIL" in st:
            return "FAIL"
        if "NOT_RUN" in st:
            return "NOT_RUN"
        return "PASS"


# ----------------------------------------------------------------- log reading
def read_log(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def classify_overfull(log, limit_pt):
    """Overfull boxes with the file they happened in. Returns a list of dicts.

    The policy: under 1 pt is ignored. In the bibliography, in a table or at a URL a box up
    to 3x the limit is a warning only. In running text anything over the limit fails, because
    text that sticks into the margin is visible in print.
    """
    out = []
    stack = []
    for line in log.split("\n"):
        scan = [] if re.match(r"(Over|Under)full |LaTeX Warning|Package \w+ Warning", line) else re.finditer(r"\(([^()\s]+\.(?:tex|bbl|sty|cls))|\)", line)
        for m in scan:
            if m.group(0) == ")":
                if stack:
                    stack.pop()
            else:
                stack.append(m.group(1))
        m = re.match(r"Overfull \\hbox \(([0-9.]+)pt too wide\)(.*)", line)
        if not m:
            continue
        pt = float(m.group(1))
        where = m.group(2).strip()
        cur = stack[-1] if stack else "?"
        if pt < 1.0:
            continue
        soft = cur.endswith(".bbl") or "alignment" in where or "http" in line or "\\url" in line
        if pt > limit_pt * (3 if soft else 1):
            level = "FAIL"
        elif pt > limit_pt or pt >= 1.0:
            level = "WARN"
        out.append({"level": level, "pt": pt, "file": cur, "where": where, "soft": soft})
    return out


def check_log(log, limit_pt):
    findings = []
    for m in re.finditer(r"^(?:\./)?([^\s:]+\.\w+):(\d+): (.+)$", log, re.M):
        findings.append({"level": "FAIL", "text": "%s:%s %s" % (m.group(1), m.group(2), m.group(3)[:160])})
    for m in re.finditer(r"^! (.+)$", log, re.M):
        if not any(m.group(1)[:40] in f["text"] for f in findings):
            findings.append({"level": "FAIL", "text": m.group(1)[:160]})
    for m in re.finditer(r"LaTeX Warning: (Reference|Citation) `([^']*)' on page (\d+) undefined", log):
        findings.append({"level": "FAIL", "text": "undefined %s %s on page %s" % (m.group(1).lower(), m.group(2), m.group(3))})
    if re.search(r"There were undefined references|Label\(s\) may have changed", log):
        findings.append({"level": "FAIL", "text": "references or labels are still unsettled after the last pass"})
    for m in re.finditer(r"LaTeX Warning: Label `([^']*)' multiply defined", log):
        findings.append({"level": "FAIL", "text": "label %s is defined more than once" % m.group(1)})
    for m in re.finditer(r"Package (\w+) Warning: (.{0,140})", log):
        if m.group(1) in ("hyperref",) and "Token not allowed" in m.group(2):
            findings.append({"level": "WARN", "text": "hyperref: " + m.group(2)})
    for m in re.finditer(r"Missing character: There is no (.{0,60}) in font", log):
        findings.append({"level": "WARN", "text": "missing glyph: " + m.group(1)})
    for o in classify_overfull(log, limit_pt):
        findings.append({"level": o["level"], "text": "overfull %.1f pt in %s %s" % (o["pt"], o["file"], o["where"])})
    return findings


# ----------------------------------------------------------------- pdf checks
def pdf_pages(pdf):
    if not tool("pdfinfo"):
        return None
    rc, out, _ = run_cmd(["pdfinfo", pdf])
    m = re.search(r"^Pages:\s+(\d+)", out, re.M)
    return int(m.group(1)) if rc == 0 and m else None


def pdf_fonts_unembedded(pdf):
    rc, out, _ = run_cmd(["pdffonts", pdf])
    if rc != 0:
        return None
    bad = []
    for line in out.split("\n")[2:]:
        cols = line.split()
        if len(cols) >= 8 and cols[-5] != "yes":
            bad.append(cols[0])
    return bad


def pdf_text(pdf):
    rc, out, _ = run_cmd(["pdftotext", "-layout", pdf, "-"])
    if rc != 0:
        return None
    pages = out.split("\f")
    return pages[:-1] if pages and not pages[-1].strip() else pages


def text_findings(pages, residue):
    f = []
    for i, t in enumerate(pages, 1):
        for m in re.finditer(r"\?\?|\[\?\]", t):
            f.append({"level": "FAIL", "text": "page %d prints %r (an unresolved reference or citation)" % (i, m.group(0))})
            break
        if residue:
            for m in re.finditer(r"\b(TODO|FIXME|XXX|TBD)\b|\[VERIFY\]|[Ll]orem ipsum|\b0\.XX\b|\bXX%", t):
                f.append({"level": "FAIL", "text": "page %d prints a placeholder: %r" % (i, m.group(0))})
                break
    return f


def render_check(pdf, workdir):
    """Rasterise each page at low resolution. A page that is one flat colour is flagged."""
    if not tool("pdftoppm"):
        return None
    prefix = os.path.join(workdir, "pg")
    rc, _, err = run_cmd(["pdftoppm", "-r", "30", "-gray", pdf, prefix], timeout=300)
    if rc != 0:
        return [{"level": "FAIL", "text": "pdftoppm failed: " + err[:100]}]
    files = sorted(f for f in os.listdir(workdir) if f.startswith("pg") and f.endswith(".pgm"))
    findings = []
    for n, name in enumerate(files, 1):
        with open(os.path.join(workdir, name), "rb") as fh:
            data = fh.read()
        body = data[data.index(b"255\n") + 4:] if b"255\n" in data else data
        ink = sum(1 for b in body if b < 200)
        if ink == 0:
            findings.append({"level": "FAIL", "text": "page %d renders blank" % n})
    return findings


def images_per_page(pdf):
    if not tool("pdfimages"):
        return None
    rc, out, _ = run_cmd(["pdfimages", "-list", pdf])
    counts = {}
    for line in out.split("\n")[2:]:
        cols = line.split()
        if cols and cols[0].isdigit():
            counts[int(cols[0])] = counts.get(int(cols[0]), 0) + 1
    return counts


# ------------------------------------------------------------------- the build
def build(project, main, engine, outdir, timeout):
    cmd = [sys.executable, "-I", os.path.join(HERE, "tex_sandbox.py"), "build", "--project", project,
           "--main", main, "--engine", engine, "--outdir", outdir, "--timeout", str(timeout)]
    rc, out, err = run_cmd(cmd, timeout=timeout + 30)
    return rc, out + err


def gate(project, main, engine="pdflatex", max_pages=None, max_mb=10.0, residue=False, limit_pt=20.0, timeout=600, keep=False):
    project = os.path.realpath(project)
    g = Gates()
    outdir = os.path.join(project, "build")
    fresh = not os.path.exists(outdir)
    rc, output = build(project, main, engine, outdir, timeout)
    stem = os.path.splitext(os.path.basename(main))[0]
    pdf = os.path.join(outdir, stem + ".pdf")
    if rc == 3:
        g.add("build", "NOT_RUN", output.strip()[:200])
        for name in ("log", "pages", "fonts", "text", "render"):
            g.add(name, "NOT_RUN", "no build")
        return g, outdir, fresh
    g.add("build", "PASS" if rc == 0 and os.path.isfile(pdf) else "FAIL",
          "the sandboxed %s build %s" % (engine, "wrote " + os.path.relpath(pdf, project) if os.path.isfile(pdf) else "wrote no PDF"),
          [] if rc == 0 else [{"level": "FAIL", "text": output.strip().split("\n")[-1][:160] if output.strip() else "no output"}])
    logpath = os.path.join(outdir, stem + ".log")
    if engine == "typst":
        g.add("log", "NOT_RUN", "Typst writes no TeX log; its errors are in the build output")
    elif os.path.isfile(logpath):
        fl = check_log(read_log(logpath), limit_pt)
        g.add("log", "FAIL" if any(f["level"] == "FAIL" for f in fl) else "PASS",
              "%d finding(s)" % len(fl), fl)
    else:
        g.add("log", "NOT_RUN", "no log file")
    if not os.path.isfile(pdf):
        for name in ("pages", "fonts", "text", "render"):
            g.add(name, "NOT_RUN", "no PDF")
        return g, outdir, fresh
    n = pdf_pages(pdf)
    size_mb = os.path.getsize(pdf) / 1e6
    if n is None:
        g.add("pages", "NOT_RUN", "pdfinfo is not installed")
    else:
        bad = []
        if max_pages and n > max_pages:
            bad.append({"level": "FAIL", "text": "%d pages, limit %d" % (n, max_pages)})
        if size_mb > max_mb:
            bad.append({"level": "FAIL", "text": "%.1f MB, limit %.1f MB" % (size_mb, max_mb)})
        g.add("pages", "FAIL" if bad else "PASS", "%d page(s), %.2f MB" % (n, size_mb), bad)
    if not tool("pdffonts"):
        g.add("fonts", "NOT_RUN", "pdffonts is not installed")
    else:
        bad = pdf_fonts_unembedded(pdf)
        if bad is None:
            g.add("fonts", "NOT_RUN", "pdffonts could not read the PDF")
        else:
            g.add("fonts", "FAIL" if bad else "PASS", "%d font(s) not embedded" % len(bad),
                  [{"level": "FAIL", "text": "font not embedded: " + b} for b in bad])
    if not tool("pdftotext"):
        g.add("text", "NOT_RUN", "pdftotext is not installed")
        pages = None
    else:
        pages = pdf_text(pdf)
        if pages is None:
            g.add("text", "NOT_RUN", "pdftotext could not read the PDF")
        else:
            fl = text_findings(pages, residue)
            g.add("text", "FAIL" if fl else "PASS", "%d page(s) of text read" % len(pages), fl)
    work = tempfile.mkdtemp(prefix="gate-render-")
    try:
        fl = render_check(pdf, work)
        if fl is None:
            g.add("render", "NOT_RUN", "pdftoppm is not installed")
        else:
            imgs = images_per_page(pdf)
            per = ""
            if pages is not None:
                per = "; words per page: " + ",".join(str(len(t.split())) for t in pages)[:200]
            if imgs is not None:
                per += "; images per page: " + ",".join("%d:%d" % kv for kv in sorted(imgs.items()))
            g.add("render", "FAIL" if fl else "PASS", "every page rasterised and checked for ink" + per, fl)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return g, outdir, fresh


def self_test():
    fails = []
    log = ("(./main.tex (./sections/a.tex\nOverfull \\hbox (25.0pt too wide) in paragraph at lines 3--4\n)\n"
           "(./main.bbl\nOverfull \\hbox (30.0pt too wide) in paragraph at lines 1--2\n)\n"
           "Overfull \\hbox (0.4pt too wide) in paragraph at lines 9--9\n"
           "LaTeX Warning: Citation `k' on page 2 undefined on input line 5.\n"
           "./main.tex:12: Undefined control sequence.\n")
    f = check_log(log, 20.0)
    texts = [x["text"] for x in f]
    if not any("25.0 pt in ./sections/a.tex" in t for t in texts) or [x for x in f if "25.0" in x["text"]][0]["level"] != "FAIL":
        fails.append("body overfull 25pt should fail")
    bbl = [x for x in f if "30.0" in x["text"]]
    if not bbl or bbl[0]["level"] != "WARN":
        fails.append("bibliography overfull 30pt should only warn (limit x3 = 60)")
    if any("0.4" in t for t in texts):
        fails.append("sub-point overfull should be ignored")
    if not any("undefined citation k" in t for t in texts) or not any("Undefined control" in t for t in texts):
        fails.append("missing undefined citation or error")
    g = Gates()
    g.add("a", "PASS", "")
    g.add("b", "NOT_RUN", "")
    if g.overall() != "NOT_RUN":
        fails.append("NOT_RUN must not pass")
    g.add("c", "FAIL", "")
    if g.overall() != "FAIL":
        fails.append("FAIL must win")
    print("self-test: %s" % ("FAIL " + "; ".join(fails) if fails else "ok"))
    return 1 if fails else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sandboxed build gate")
    ap.add_argument("project", nargs="?")
    ap.add_argument("--main", default="main.tex")
    ap.add_argument("--engine", choices=["pdflatex", "xelatex", "lualatex", "typst"], default="pdflatex")
    ap.add_argument("--max-pages", type=int)
    ap.add_argument("--max-mb", type=float, default=10.0)
    ap.add_argument("--allow-overfull-pt", type=float, default=20.0)
    ap.add_argument("--residue", action="store_true", help="fail on placeholders printed in the PDF")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--keep-build", action="store_true", help="keep the build folder (it is removed when this run created it)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.project:
        ap.print_usage()
        return 2
    g, outdir, fresh = gate(args.project, args.main, args.engine, args.max_pages, args.max_mb, args.residue,
                            args.allow_overfull_pt, args.timeout)
    overall = g.overall()
    if args.json:
        print(json.dumps({"overall": overall, "gates": g.rows}, indent=1))
    else:
        for r in g.rows:
            print("%-8s %-8s %s" % (r["gate"], r["status"], r["detail"]))
            for f in r["findings"][:12]:
                print("           %s: %s" % (f["level"], f["text"]))
        print("overall: %s" % overall)
    if fresh and not args.keep_build and os.path.isdir(outdir):
        shutil.rmtree(outdir, ignore_errors=True)
    return {"PASS": 0, "FAIL": 1, "NOT_RUN": 3}[overall]


if __name__ == "__main__":
    sys.exit(main())

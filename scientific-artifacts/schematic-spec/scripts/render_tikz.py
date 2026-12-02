#!/usr/bin/env python3
"""Compile a standalone TikZ file and render it to PNG so it can be looked at.

Usage: render_tikz.py file.tex [--out DIR] [--dpi 150] [--allow-placeholders]

What it does, and nothing more:
  1. Refuses a file that asks for shell access, absolute paths or writes
     (\\write18, \\immediate\\write, \\openout, \\input or \\include of an absolute or
     parent path, \\directlua, \\usepackage{shellesc,catchfile,...}).
  2. Runs pdflatex with -no-shell-escape in a scratch folder with file reads and
     writes limited to that folder (openin_any=p, openout_any=p).
  3. Renders page 1 to PNG with pdftoppm and copies the PDF and PNG to --out.
  4. Fails when a [[PLACEHOLDER]] is still in the source, unless
     --allow-placeholders is given (the shipped skeletons keep theirs).

Exit codes: 0 compiled and rendered, 1 refused or compile failed, 2 usage,
3 a tool (pdflatex or pdftoppm) is missing, so nothing was checked.
Standard library only.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REFUSE = [
    (r"\\write\s*18", "shell escape"),
    (r"\\immediate\s*\\write", "file write"),
    (r"\\openout", "file write"),
    (r"\\openin", "file read"),
    (r"\\directlua", "Lua code"),
    (r"\\luaexec", "Lua code"),
    (r"\\usepackage(\[[^\]]*\])?\{[^}]*(shellesc|catchfile|pythontex|minted|gnuplottex|write18)[^}]*\}", "package that runs programs or reads arbitrary files"),
    (r"\\(input|include|includegraphics|InputIfFileExists)\s*(\[[^\]]*\])?\{\s*(/|~|\.\./|[A-Za-z]:)", "absolute or parent path"),
    (r"\\input\s*\|", "piped input"),
]
PLACEHOLDER = re.compile(r"\[\[[^\]]+\]\]")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tex")
    ap.add_argument("--out", default=".")
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--allow-placeholders", action="store_true")
    a = ap.parse_args()

    src = Path(a.tex)
    if not src.is_file():
        print(f"missing: {src}", file=sys.stderr)
        return 2
    text = src.read_text(encoding="utf-8", errors="replace")
    bad = [why for pat, why in REFUSE if re.search(pat, text)]
    if bad:
        print("refused: " + "; ".join(sorted(set(bad))), file=sys.stderr)
        return 1
    if not a.allow_placeholders and PLACEHOLDER.search(text):
        print("placeholders remain: " + ", ".join(sorted(set(PLACEHOLDER.findall(text)))[:10]), file=sys.stderr)
        return 1
    for tool in ("pdflatex", "pdftoppm"):
        if shutil.which(tool) is None:
            print(f"NOT RUN: {tool} is not installed", file=sys.stderr)
            return 3

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tikz-") as tmp:
        work = Path(tmp)
        shutil.copy(src, work / "fig.tex")
        env = dict(os.environ, openin_any="p", openout_any="p", TEXMFOUTPUT=str(work))
        r = subprocess.run(
            ["pdflatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", "fig.tex"],
            cwd=work, env=env, capture_output=True, text=True, timeout=120,
        )
        if r.returncode != 0 or not (work / "fig.pdf").exists():
            tail = "\n".join(r.stdout.splitlines()[-25:])
            print("compile failed:\n" + tail, file=sys.stderr)
            return 1
        warn = [l for l in r.stdout.splitlines() if "Overfull" in l or "Missing character" in l]
        r2 = subprocess.run(
            ["pdftoppm", "-png", "-r", str(a.dpi), "-singlefile", "fig.pdf", "fig"],
            cwd=work, capture_output=True, text=True, timeout=120,
        )
        if r2.returncode != 0 or not (work / "fig.png").exists():
            print("render failed: " + r2.stderr, file=sys.stderr)
            return 1
        shutil.copy(work / "fig.pdf", out / f"{src.stem}.pdf")
        shutil.copy(work / "fig.png", out / f"{src.stem}.png")
    for w in warn:
        print("warning: " + w)
    print(f"rendered: {out / (src.stem + '.pdf')} and {out / (src.stem + '.png')}")
    print("Now look at the PNG. A clean compile does not show overlaps or clipped labels.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

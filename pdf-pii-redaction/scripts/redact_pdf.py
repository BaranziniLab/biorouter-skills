#!/usr/bin/env python3
# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the pdf-pii-redaction skill for Biorouter.
"""
Removes personal identifiers from PDF files by rasterizing and burning: every page
is rendered to pixels, identifiers found in the page's text layer and by OCR of
the rendered page are painted over with opaque boxes, and a new PDF is built from
those pixels alone. The new file has no text layer, annotations, form fields,
links, bookmarks, structure tree, thumbnails, attachments, XFA, JavaScript or
metadata of the original: only one image per page.

An agent runs it on the person's files and reads only what it prints: counts,
page numbers, positions (#1, #2, ...) and file names it writes. It never prints
a value it found, a name of a file inside a folder it was given, or the text of a
page, so the chat that started it never sees the documents.

    redact_pdf.py doctor
    redact_pdf.py plan INPUT [INPUT ...] [--output-dir DIR] [--recursive] [limits]
    redact_pdf.py run  INPUT [INPUT ...] --output-dir DIR [--recursive] [--terms FILE]
                       [--color] [--dpi N] [--keep-names] [--review-copy] [--run-dir DIR] [limits]

limits: --max-file-mb N (100), --max-pages N (300 per file), --max-total-pages N (2000)

Run it with the skill's own runtime only (see runtime.py and setup_runtime.py):
<runtime>/venv/bin/python -I redact_pdf.py ... It refuses any other Python, a
pypdfium2 that differs from requirements.lock or from its install record, and a
Tesseract program or OCR model other than the ones the person approved.

plan and run parse untrusted PDFs, so they run under an operating-system sandbox
with networking denied: sandbox-exec on macOS, unshare or bubblewrap on Linux.
The script starts itself again inside it and then checks that a network
connection really fails. Where no sandbox exists (Windows), it refuses unless the
person allows a run without one (--allow-no-os-sandbox). Before anything else
runs it also replaces Python's socket entry points with a function that refuses.

Exit codes: 0 every file was written and nothing needs review; 2 refused before
any file was processed (arguments, paths, output names, limits, the sandbox); 3
the runtime is missing or changed; 4 finished, but a file was refused, withheld
by the leak check or carries a needs-review flag; 5 a file failed with an error,
or the script stopped on an unexpected one. An error is printed as its type name
only, never its message, which can carry a file's name or a page's text.

A finished run is not validated de-identification and not HIPAA
de-identification. The person checks every output page in their own viewer
before the output is shared or read by a model.
"""

from __future__ import annotations

import socket
import sys


# ---------------------------------------------------------------- no network
# A guard against accidental connections, not a sandbox (the sandbox is below).
def _network_disabled(*_args, **_kwargs):
    raise OSError("network access is disabled in redact_pdf.py")


for _name in ("create_connection", "getaddrinfo", "gethostbyname",
              "gethostbyname_ex", "gethostbyaddr", "socketpair"):
    setattr(socket, _name, _network_disabled)
for _name in ("connect", "connect_ex", "sendto", "sendmsg", "bind"):
    setattr(socket.socket, _name, _network_disabled)

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import contextlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import secrets  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
import unicodedata  # noqa: E402
import zlib  # noqa: E402
from datetime import date, datetime, timezone  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runtime as RT  # noqa: E402

SCRIPT_VERSION = "1.0.0"
SANDBOX_ENV = "PDF_PII_REDACTION_SANDBOX"
MACOS_PROFILE = "(version 1)(allow default)(deny network*)"
TEST_NET_ADDRESS = ("192.0.2.1", 9)  # TEST-NET-1 (RFC 5737); a UDP connect sends no packet

EXIT_OK, EXIT_REFUSED, EXIT_RUNTIME, EXIT_REVIEW, EXIT_ERROR = 0, 2, 3, 4, 5
DPI_RANGE = (150, 400)
MAX_PAGE_PIXELS = 80_000_000
OCR_TIMEOUT_S = 180
OCR_LOW_CONFIDENCE = 60.0
# The unread-marks check (unread_marks): ink is a grey level under 160 (0xa0); a dark run of
# half an inch or more on one pixel row is a rule, a border or a filled bar and is left out;
# the page is looked at in tiles of 2 points, and a mark is a group of touching tiles with
# ink, outside everything read, whose ink is at least 4 points tall and 4 points wide.
_INK_RUN = re.compile(rb"[\x00-\x9f]+")
MARK_RULE_INCHES = 0.5
MARK_TILE_POINTS = 2.0
MARK_MIN_POINTS = 4.0
NOT_VALIDATED = ("Not validated de-identification and not HIPAA de-identification. Unlabelled names, "
                 "handwriting, signatures, faces and photographs are not detected. The person checks every "
                 "output page in their own viewer before it is shared or read by a model.")

# Dictionary keys a rebuilt file must never hold. The writer below emits a fixed set of
# keys; check_output() asserts it, and reads the file back through PDFium as well.
FORBIDDEN_KEYS = (b"/JavaScript", b"/JS", b"/EmbeddedFile", b"/EmbeddedFiles", b"/Outlines",
                  b"/StructTreeRoot", b"/Metadata", b"/Thumb", b"/PieceInfo", b"/XFA", b"/AcroForm",
                  b"/Annots", b"/Info", b"/OpenAction", b"/AA", b"/URI", b"/Font", b"/Names")


def emit(obj: dict) -> None:
    print(json.dumps(obj, ensure_ascii=True, sort_keys=False), flush=True)


class Refusal(Exception):
    """Stops the run before any file is processed (exit 2)."""


# ---------------------------------------------------------------- the OS sandbox

def network_reachable() -> bool:
    """True when this process can still open a network connection. A UDP connect to a
    documentation address sends nothing; inside the sandbox the kernel refuses it."""
    import _socket

    s = _socket.socket(_socket.AF_INET, _socket.SOCK_DGRAM)
    try:
        s.connect(TEST_NET_ADDRESS)
        return True
    except OSError:
        return False
    finally:
        s.close()


def _works(cmd: list[str]) -> bool:
    try:
        return subprocess.run(cmd + ["/bin/true"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=20, env={"PATH": "/usr/bin:/bin"}).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def sandbox_prefix() -> tuple[str, list[str]] | None:
    """The command that runs a program with networking denied, at a fixed path."""
    if sys.platform == "darwin" and os.path.isfile("/usr/bin/sandbox-exec"):
        return "macos-sandbox-exec", ["/usr/bin/sandbox-exec", "-p", MACOS_PROFILE]
    if sys.platform.startswith("linux"):
        for path in ("/usr/bin/unshare", "/bin/unshare"):
            if os.path.isfile(path) and _works([path, "--net", "--map-root-user"]):
                return "linux-unshare", [path, "--net", "--map-root-user"]
        for path in ("/usr/bin/bwrap",):
            cmd = [path, "--dev-bind", "/", "/", "--unshare-net", "--die-with-parent"]
            if os.path.isfile(path) and _works(cmd):
                return "linux-bwrap", cmd
    return None


def enter_sandbox(args: argparse.Namespace) -> str:
    """Starts this script again inside the sandbox and exits with its code, or returns the
    name of the sandbox this process already runs in."""
    kind = os.environ.get(SANDBOX_ENV)
    if kind:
        if network_reachable():
            raise Refusal("the sandbox did not deny network access; nothing was processed")
        return kind
    if getattr(args, "allow_no_os_sandbox", False):
        return "none (the person allowed a run without one)"
    pre = sandbox_prefix()
    if pre is None:
        raise Refusal("no operating-system sandbox is available here (sandbox-exec, unshare or bubblewrap); "
                      "the person may allow a run without one with --allow-no-os-sandbox")
    kind, prefix = pre
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/"), SANDBOX_ENV: kind,
           "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8"}
    for key in ("BIOROUTER_PATH_ROOT", "XDG_DATA_HOME", "APPDATA", "TMPDIR"):
        if key in os.environ:
            env[key] = os.environ[key]
    cmd = prefix + [sys.executable, "-I", str(Path(__file__).resolve())] + sys.argv[1:]
    sys.stdout.flush()
    rc = subprocess.run(cmd, env=env).returncode
    sys.exit(rc)


# ---------------------------------------------------------------- inputs and folders

def _inside(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def collect_inputs(inputs: list[str], recursive: bool) -> tuple[list[tuple[Path, Path]], int, list[Path]]:
    """(file, root) pairs in a stable order, the number of links skipped, and the input
    folders. A file named directly is its own root."""
    files: list[tuple[Path, Path]] = []
    skipped_links = 0
    folders: list[Path] = []
    for raw in inputs:
        p = Path(raw).expanduser()
        if not p.is_absolute():
            p = Path.cwd() / p
        if p.is_symlink():
            raise Refusal(f"input {raw} is a symbolic link; name the real file or folder")
        if p.is_file():
            files.append((p.resolve(), p.resolve().parent))
        elif p.is_dir():
            root = p.resolve()
            folders.append(root)
            walker = sorted(root.rglob("*")) if recursive else sorted(root.iterdir())
            for f in walker:
                if f.is_symlink():
                    skipped_links += 1
                    continue
                if f.is_file() and f.suffix.lower() == ".pdf" and not any(part.startswith(".") for part in f.relative_to(root).parts):
                    files.append((f, root))
        else:
            raise Refusal(f"input {raw} does not exist")
    seen, unique = set(), []
    for f, root in files:
        if f not in seen:
            seen.add(f)
            unique.append((f, root))
    if not unique:
        raise Refusal("no PDF files in the inputs")
    return unique, skipped_links, folders


def check_folders(files, folders, output: Path | None, run_dir: Path | None, terms: Path | None) -> None:
    """The output and run folders sit outside every input folder (so a later run over that
    folder never reads them), and no input sits inside them."""
    for d, what in ((output, "the output folder"), (run_dir, "the run folder")):
        if d is None:
            continue
        if any(_inside(d, r) or _inside(r, d) for r in folders) or any(_inside(f, d) for f, _ in files):
            raise Refusal(f"{what} must be outside every input folder, and no input inside it")
    if output and run_dir and (_inside(run_dir, output) or _inside(output, run_dir)):
        raise Refusal("the run folder must be outside the output folder")
    if output and terms and _inside(terms, output):
        raise Refusal("the terms file must be outside the output folder")
    if output and output.exists():
        if output.is_symlink() or not output.is_dir():
            raise Refusal("the output folder is not a folder")
        if any(output.iterdir()):
            raise Refusal("the output folder is not empty; name a new or empty folder")


def output_name(pos: int, src: Path, root: Path, keep_names: bool) -> str:
    if keep_names:
        rel = src.relative_to(root)
        return str(rel.with_name(rel.stem + "-redacted.pdf"))
    return f"redacted-{pos:04d}.pdf"


def _name_key(part: str) -> str:
    """One part of an output name as a file system that ignores letter case and Unicode form
    (macOS, Windows) sees it; Windows also drops trailing dots and spaces. Stricter than any
    one file system, so a name that might collide is treated as one that does."""
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", part).casefold()).rstrip(". ")


def check_output_names(files, keep_names: bool) -> None:
    """Every output gets a name of its own. With --keep-names two sources can map to one
    name (one file name in two folders, or names that differ only in letter case), and an
    output file can take the name a folder of other outputs needs. Refused before anything
    is written, naming positions only, because a source's name can be an identifier."""
    files_at: dict[tuple[str, ...], int] = {}
    folders_at: dict[tuple[str, ...], int] = {}
    for pos, (src, root) in enumerate(files, start=1):
        key = tuple(_name_key(p) for p in Path(output_name(pos, src, root, keep_names)).parts)
        if key in files_at:
            raise Refusal(f"files #{files_at[key]} and #{pos} would get the same output name with --keep-names "
                          "(names that differ only in letter case count as the same); rename one, run them "
                          "separately, or leave out --keep-names")
        files_at[key] = pos
        for k in range(1, len(key)):
            folders_at.setdefault(key[:k], pos)
    for key, pos in files_at.items():
        if key in folders_at:
            raise Refusal(f"with --keep-names, the output of file #{pos} would take the name of a folder that the "
                          f"output of file #{folders_at[key]} needs; rename one, run them separately, or leave "
                          "out --keep-names")


# ---------------------------------------------------------------- reading a PDF

def read_input(src: Path) -> bytes:
    fd = os.open(src, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0))
    with os.fdopen(fd, "rb") as f:
        return f.read()


def open_pdf(data: bytes):
    import pypdfium2 as pdfium

    try:
        pdf = pdfium.PdfDocument(data)
    except pdfium.PdfiumError as e:
        return None, ("password_protected" if "password" in str(e).lower() else "unreadable")
    return pdf, None


def inventory(pdf) -> dict:
    import pypdfium2.raw as R

    out = {"pages": len(pdf), "attachments": pdf.count_attachments(), "file_attachment_annotations": 0,
           "javascript_actions": max(0, R.FPDFDoc_GetJavaScriptActionCount(pdf.raw)),
           "xfa": pdf.get_formtype() in (R.FORMTYPE_XFA_FULL, R.FORMTYPE_XFA_FOREGROUND),
           "form_fields": 0, "annotations": 0, "links": 0, "outline_entries": 0,
           "structure_tree": bool(pdf.is_tagged()), "thumbnails": 0,
           "metadata_fields": sum(1 for v in pdf.get_metadata_dict().values() if v),
           "pages_with_images": []}
    try:
        out["outline_entries"] = sum(1 for _ in pdf.get_toc(max_depth=64))
    except Exception:  # noqa: BLE001 - a broken outline is dropped with the rest
        out["outline_entries"] = -1
    for i in range(len(pdf)):
        page = pdf[i]
        for k in range(R.FPDFPage_GetAnnotCount(page.raw)):
            annot = R.FPDFPage_GetAnnot(page.raw, k)
            if not annot:
                continue
            sub = R.FPDFAnnot_GetSubtype(annot)
            R.FPDFPage_CloseAnnot(annot)
            if sub == R.FPDF_ANNOT_FILEATTACHMENT:
                out["file_attachment_annotations"] += 1
            elif sub == R.FPDF_ANNOT_WIDGET:
                out["form_fields"] += 1
            elif sub == R.FPDF_ANNOT_LINK:
                out["links"] += 1
            else:
                out["annotations"] += 1
        if R.FPDFPage_GetRawThumbnailData(page.raw, None, 0) > 0:
            out["thumbnails"] += 1
        if any(True for _ in page.get_objects(filter=(R.FPDF_PAGEOBJ_IMAGE,), max_depth=15)):
            out["pages_with_images"].append(i + 1)
        page.close()
    return out


def refusal_reason(inv: dict, args) -> str | None:
    if inv["attachments"] or inv["file_attachment_annotations"]:
        return "attachments"
    if inv["pages"] > args.max_pages:
        return "too_many_pages"
    if inv["pages"] == 0:
        return "no_pages"
    return None


# ---------------------------------------------------------------- rendering, OCR, boxes

class PageText:
    """The text of one page from one source, with a box in bitmap pixels for each unit
    (a character of the text layer, or an OCR word)."""

    def __init__(self, text: str, units: list[tuple[int, int, tuple[int, int, int, int] | None]],
                 unseen: set[int] | None = None):
        self.text = text
        self.units = units  # (start, end, box) per unit; box is (x0, y0, x1, y1) or None
        self.unseen = unseen or set()  # units drawn invisibly (text render mode 3 or 7)

    def boxes(self, a: int, b: int) -> list[tuple[int, int, int, int]]:
        return [box for s, e, box in self.units if box and s < b and e > a]


def render_gray(page, dpi: int):
    return page.render(scale=dpi / 72, grayscale=True, draw_annots=True, may_draw_forms=True,
                       fill_color=(255, 255, 255, 255))


def bitmap_bytes(bm) -> bytes:
    w, h, stride, n = bm.width, bm.height, bm.stride, bm.n_channels
    buf = bm.buffer
    row = w * n
    if stride == row:
        return bytes(buf[: row * h])
    return b"".join(bytes(buf[r * stride: r * stride + row]) for r in range(h))


def text_layer(page, bm) -> PageText:
    import pypdfium2.raw as R

    tp = page.get_textpage()
    n = tp.count_chars()
    pc = bm.get_posconv(page)
    chars, units, unseen = [], [], set()
    for i in range(n):
        u = R.FPDFText_GetUnicode(tp.raw, i)
        obj = R.FPDFText_GetTextObject(tp.raw, i)
        if obj and R.FPDFTextObj_GetTextRenderMode(obj) in (R.FPDF_TEXTRENDERMODE_INVISIBLE,
                                                           R.FPDF_TEXTRENDERMODE_CLIP):
            unseen.add(i)
        ch = chr(u) if 0 < u < 0x110000 and not 0xD800 <= u <= 0xDFFF else "�"
        box = None
        if not ch.isspace():
            left, bottom, right, top = tp.get_charbox(i, loose=True)
            if right > left and top > bottom:
                pts = [pc.to_bitmap(x, y) for x, y in ((left, bottom), (left, top), (right, bottom), (right, top))]
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                box = (min(xs), min(ys), max(xs), max(ys))
        chars.append(ch)
        units.append((i, i + 1, box))
    tp.close()
    return PageText("".join(chars), units, unseen)


def ocr(gray: bytes, w: int, h: int, dpi: int) -> tuple[PageText, list[float]]:
    """Words Tesseract reads in the rendered page, as a page text with one unit per word,
    and the confidence of each word."""
    tess = RT.tesseract_path()
    pgm = b"P5\n%d %d\n255\n" % (w, h) + gray
    cmd = [str(tess), "stdin", "stdout", "--tessdata-dir", str(RT.tessdata_dir()), "-l", "eng", "--psm", "3",
           "--dpi", str(dpi), "-c", "tessedit_create_tsv=1"]
    env = {"OMP_THREAD_LIMIT": "1", "PATH": "/usr/bin:/bin", "LC_ALL": "C"}
    p = subprocess.run(cmd, input=pgm, capture_output=True, env=env, timeout=OCR_TIMEOUT_S)
    if p.returncode != 0:
        raise RuntimeError("ocr_failed")
    lines: dict[tuple[int, int, int], list[tuple[str, float, tuple[int, int, int, int]]]] = {}
    for row in p.stdout.decode("utf-8", "replace").splitlines()[1:]:
        cols = row.split("\t")
        if len(cols) < 12 or cols[0] != "5" or not cols[11].strip():
            continue
        x, y, ww, hh = (int(c) for c in cols[6:10])
        key = (int(cols[2]), int(cols[3]), int(cols[4]))
        lines.setdefault(key, []).append((cols[11].strip(), float(cols[10]), (x, y, x + ww, y + hh)))
    text_parts, units, confs = [], [], []
    pos = 0
    for key in sorted(lines):
        for j, (word, conf, box) in enumerate(lines[key]):
            if j:
                text_parts.append(" ")
                pos += 1
            text_parts.append(word)
            units.append((pos, pos + len(word), box))
            confs.append(conf)
            pos += len(word)
        text_parts.append("\n")
        pos += 1
    return PageText("".join(text_parts), units), confs


def merge_boxes(boxes: list[tuple[int, int, int, int]], pad: int, w: int, h: int) -> list[tuple[int, int, int, int]]:
    """Joins boxes on one line into one rectangle and pads it, clipped to the page."""
    out: list[list[int]] = []
    for x0, y0, x1, y1 in sorted(boxes, key=lambda b: (b[1], b[0])):
        for r in out:
            hgt = max(1, min(y1 - y0, r[3] - r[1]))
            overlap = min(y1, r[3]) - max(y0, r[1])
            if overlap >= 0.5 * hgt and x0 <= r[2] + 1.5 * hgt and x1 >= r[0] - 1.5 * hgt:
                r[0], r[1], r[2], r[3] = min(r[0], x0), min(r[1], y0), max(r[2], x1), max(r[3], y1)
                break
        else:
            out.append([x0, y0, x1, y1])
    rects = []
    for x0, y0, x1, y1 in out:
        x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
        x1, y1 = min(w, x1 + pad), min(h, y1 + pad)
        if x1 > x0 and y1 > y0:
            rects.append((x0, y0, x1, y1))
    return rects


def low_confidence(confs: list[float]) -> bool:
    """True when at least one word, and at least a tenth of the words, the OCR read on a
    page has low confidence (a page with only a few words counts as well)."""
    low = sum(1 for c in confs if 0 <= c < OCR_LOW_CONFIDENCE)
    return low > 0 and low >= 0.1 * len(confs)


def read_boxes(layer: PageText, words: PageText, confs: list[float]) -> list[tuple[int, int, int, int]]:
    """Where text was read on a page: every visible character of the text layer that has a
    box and a character code, and every word the OCR read with confidence. What lies
    elsewhere was not searched for identifiers by anything. An invisible character (the
    hidden layer an OCR program lays over a page, say) does not count: what it says need
    not be what the page shows under it."""
    boxes = [box for k, (s, _e, box) in enumerate(layer.units)
             if box and layer.text[s] != "�" and k not in layer.unseen]
    boxes += [box for (_s, _e, box), conf in zip(words.units, confs) if box and conf >= OCR_LOW_CONFIDENCE]
    return boxes


def unread_marks(gray: bytes, w: int, h: int, dpi: int, boxes: list[tuple[int, int, int, int]]) -> int:
    """How many marks a rendered page shows that no read text accounts for: dark areas whose
    ink is at least 4 points tall and 4 points wide, outside every box in `boxes` (widened
    by a tile). Text drawn as shapes or that the OCR could not read, a signature, a stamp,
    a drawing, a logo or a form's tick boxes all count; such a mark was searched by nothing,
    so the page needs the person's eye. Straight rules, borders and bars (dark runs of half
    an inch or more on one row), thin lines, specks, small bullets and light ink do not."""
    t = max(2, round(dpi * MARK_TILE_POINTS / 72))
    gw, gh = -(-w // t), -(-h // t)
    covered = bytearray(gw * gh)
    for x0, y0, x1, y1 in boxes:
        a, b = max(0, int(x0) // t - 1), min(gw - 1, int(x1) // t + 1)
        if b < a:
            continue
        for ty in range(max(0, int(y0) // t - 1), min(gh - 1, int(y1) // t + 1) + 1):
            covered[ty * gw + a: ty * gw + b + 1] = b"\x01" * (b - a + 1)
    # Per tile: dark pixels (rules and bars left out) and where that ink lies, in pixels.
    ink = [0] * (gw * gh)
    left, right, top, bottom = [w] * (gw * gh), [-1] * (gw * gh), [h] * (gw * gh), [-1] * (gw * gh)
    rule = max(t, round(dpi * MARK_RULE_INCHES))
    for y in range(h):
        row, base = y * w, (y // t) * gw
        for m in _INK_RUN.finditer(gray, row, row + w):
            a, b = m.start() - row, m.end() - row
            if b - a >= rule:
                continue
            for tx in range(a // t, (b - 1) // t + 1):
                k = base + tx
                lo, hi = max(a, tx * t), min(b, (tx + 1) * t)
                ink[k] += hi - lo
                left[k], right[k] = min(left[k], lo), max(right[k], hi - 1)
                top[k], bottom[k] = min(top[k], y), max(bottom[k], y)
    unread = bytearray(gw * gh)
    starts = []
    for i, n in enumerate(ink):
        if n >= t and not covered[i]:  # at least a tile's width of dark pixels
            unread[i] = 1
            starts.append(i)
    least = dpi * MARK_MIN_POINTS / 72
    marks = 0
    for start in starts:
        if unread[start] != 1:
            continue
        unread[start] = 2
        stack, x0, x1, y0, y1 = [start], w, -1, h, -1
        while stack:
            i = stack.pop()
            x0, x1, y0, y1 = min(x0, left[i]), max(x1, right[i]), min(y0, top[i]), max(y1, bottom[i])
            x, y = i % gw, i // gw
            for ny in (y - 1, y, y + 1):
                if 0 <= ny < gh:
                    for nx in (x - 1, x, x + 1):
                        j = ny * gw + nx
                        if 0 <= nx < gw and unread[j] == 1:
                            unread[j] = 2
                            stack.append(j)
        if x1 - x0 + 1 >= least and y1 - y0 + 1 >= least:
            marks += 1
    return marks


def burn(bm, rects) -> None:
    for x0, y0, x1, y1 in rects:
        bm.fill_rect((0, 0, 0, 255), x0, y0, x1 - x0, y1 - y0)


def outline(bm, rects, width: int) -> None:
    for x0, y0, x1, y1 in rects:
        for rx, ry, rw, rh in ((x0, y0, x1 - x0, width), (x0, y1 - width, x1 - x0, width),
                               (x0, y0, width, y1 - y0), (x1 - width, y0, width, y1 - y0)):
            if rw > 0 and rh > 0:
                bm.fill_rect((0, 0, 0, 255), rx, ry, rw, rh)


# ---------------------------------------------------------------- writing the new PDF

class ImagePdfWriter:
    """A PDF of one image per page and nothing else: catalog, page tree, pages, one image
    and one content stream per page. No Info dictionary, no ID, no dates."""

    def __init__(self, fh, dpi: int):
        self.fh, self.dpi = fh, dpi
        self.offsets: dict[int, int] = {}
        self.next_id = 3
        self.kids: list[int] = []
        fh.write(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")

    def _obj(self, num: int, body: bytes) -> None:
        if any(k in body.split(b"stream\n", 1)[0] for k in FORBIDDEN_KEYS):
            raise RuntimeError("writer_emitted_forbidden_key")
        self.offsets[num] = self.fh.tell()
        self.fh.write(b"%d 0 obj\n" % num + body + b"\nendobj\n")

    def add_page(self, raw: bytes, w: int, h: int, channels: int) -> None:
        img, content, page = self.next_id, self.next_id + 1, self.next_id + 2
        self.next_id += 3
        data = zlib.compress(raw, 6)
        cs = b"/DeviceGray" if channels == 1 else b"/DeviceRGB"
        self._obj(img, b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace %s /BitsPerComponent 8 "
                       b"/Filter /FlateDecode /Length %d >>\nstream\n" % (w, h, cs, len(data)) + data + b"\nendstream")
        pw, ph = ("%.4f" % (w * 72 / self.dpi)).encode(), ("%.4f" % (h * 72 / self.dpi)).encode()
        cmd = b"q " + pw + b" 0 0 " + ph + b" 0 0 cm /Im0 Do Q"
        self._obj(content, b"<< /Length %d >>\nstream\n" % len(cmd) + cmd + b"\nendstream")
        self._obj(page, b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 " + pw + b" " + ph + b"] "
                        b"/Resources << /XObject << /Im0 %d 0 R >> >> /Contents %d 0 R >>" % (img, content))
        self.kids.append(page)

    def close(self) -> None:
        kids = b" ".join(b"%d 0 R" % k for k in self.kids)
        self._obj(2, b"<< /Type /Pages /Kids [" + kids + b"] /Count %d >>" % len(self.kids))
        self._obj(1, b"<< /Type /Catalog /Pages 2 0 R >>")
        xref = self.fh.tell()
        self.fh.write(b"xref\n0 %d\n0000000000 65535 f \n" % self.next_id)
        for i in range(1, self.next_id):
            self.fh.write(b"%010d 00000 n \n" % self.offsets[i])
        self.fh.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (self.next_id, xref))


def check_output(path: Path, pages: int) -> list[str]:
    """Reads the rebuilt file back through PDFium: right page count, and no text,
    annotation, attachment, script, form, outline or metadata anywhere."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as R

    problems = []
    pdf = pdfium.PdfDocument(path.read_bytes())
    try:
        if len(pdf) != pages:
            problems.append("page_count")
        if pdf.count_attachments() or R.FPDFDoc_GetJavaScriptActionCount(pdf.raw) > 0:
            problems.append("attachments_or_scripts")
        if pdf.get_formtype() != R.FORMTYPE_NONE or pdf.is_tagged():
            problems.append("forms_or_structure")
        if any(True for _ in pdf.get_toc()) or any(pdf.get_metadata_dict().values()):
            problems.append("outline_or_metadata")
        for i in range(len(pdf)):
            page = pdf[i]
            tp = page.get_textpage()
            if tp.count_chars() or R.FPDFPage_GetAnnotCount(page.raw):
                problems.append("text_or_annotations")
            tp.close()
            page.close()
    finally:
        pdf.close()
    return problems


# ---------------------------------------------------------------- one file

def detect_page(text: "PageText", year: int, terms_rx) -> list:
    import detect

    return detect.find_spans(text.text, year, terms_rx)


def process_file(pos: int, src: Path, root: Path, args, out_dir: Path, run_dir: Path, terms_rx, year: int) -> dict:
    import detect

    rec: dict = {"event": "file", "file": f"#{pos}"}
    size = src.stat().st_size
    if size > args.max_file_mb * 1024 * 1024:
        rec.update(status="refused", reason="too_large")
        return rec
    data = read_input(src)
    if b"%PDF-" not in data[:1024]:
        rec.update(status="refused", reason="not_a_pdf")
        return rec
    pdf, err = open_pdf(data)
    if err:
        rec.update(status="refused", reason=err)
        return rec
    try:
        pdf.init_forms()
        inv = inventory(pdf)
        rec["pages"] = inv["pages"]
        reason = refusal_reason(inv, args)
        if reason:
            rec.update(status="refused", reason=reason)
            return rec
        if args._pages_left < inv["pages"]:
            rec.update(status="refused", reason="total_page_limit")
            return rec
        args._pages_left -= inv["pages"]

        # Pass 1: find identifiers on every page, in the text layer and by OCR.
        page_texts: list[tuple[PageText, PageText]] = []
        spans_by_page: list[tuple[list, list]] = []
        flags: dict[str, list[int]] = {}
        found_layer: dict[str, int] = {}
        found_ocr: dict[str, int] = {}
        text_chars = 0
        for i in range(inv["pages"]):
            page = pdf[i]
            w0, h0 = page.get_size()
            if (w0 * args.dpi / 72) * (h0 * args.dpi / 72) > MAX_PAGE_PIXELS:
                page.close()
                rec.update(status="refused", reason="page_too_large")
                return rec
            bm = render_gray(page, args.dpi)
            layer = text_layer(page, bm)
            text_chars += sum(1 for c in layer.text if not c.isspace())
            gray = bitmap_bytes(bm)
            words, confs = ocr(gray, bm.width, bm.height, args.dpi)
            page_texts.append((layer, words))
            s_layer = detect_page(layer, year, terms_rx)
            s_words = detect_page(words, year, terms_rx)
            spans_by_page.append((s_layer, s_words))
            for sp in _distinct(s_layer):
                found_layer[sp.kind] = found_layer.get(sp.kind, 0) + 1
            for sp in _distinct(s_words):
                found_ocr[sp.kind] = found_ocr.get(sp.kind, 0) + 1
            if low_confidence(confs):
                flags.setdefault("ocr_low_confidence", []).append(i + 1)
            # Ink that neither the text layer nor a confident OCR read covers was searched by
            # nothing, and the leak check (the same OCR) cannot see it either.
            if unread_marks(gray, bm.width, bm.height, args.dpi, read_boxes(layer, words, confs)):
                flags.setdefault("marks_not_read", []).append(i + 1)
            letters = [c for c in layer.text + words.text if c.isalpha()]
            if letters and sum(1 for c in letters if ord(c) > 0x24F) >= 0.2 * len(letters):
                flags.setdefault("text_outside_latin_script", []).append(i + 1)
            bm.close()
            page.close()
        if inv["pages_with_images"]:
            flags["images_not_checked"] = inv["pages_with_images"]
        if inv["xfa"]:
            flags["xfa_form_may_not_render"] = list(range(1, inv["pages"] + 1))

        # The same value elsewhere: every value found anywhere is searched on every page.
        all_spans = [sp for pair in spans_by_page for group in pair for sp in group]
        elsewhere = detect.term_pattern(detect.propagation_terms(all_spans))
        same_value = 0
        rects_by_page = []
        pad = max(2, round(args.dpi / 72 * 1.5))
        for i, ((layer, words), (s_layer, s_words)) in enumerate(zip(page_texts, spans_by_page)):
            extra_l = detect.term_spans(layer.text, elsewhere, "same_value")
            extra_w = detect.term_spans(words.text, elsewhere, "same_value")
            known = {(s.start, s.end) for s in s_layer}
            same_value += sum(1 for s in extra_l if (s.start, s.end) not in known)
            boxes = [b for s in s_layer + extra_l for b in layer.boxes(s.start, s.end)]
            boxes += [b for s in s_words + extra_w for b in words.boxes(s.start, s.end)]
            rects_by_page.append(boxes)
        leak_values = detect.leak_values(all_spans)
        pages_with_findings = [i + 1 for i, b in enumerate(rects_by_page) if b]

        # Pass 2: render again, burn, check the burnt page, write it. The file is built at
        # the top of the output folder and moved into place only once it passed every check,
        # so a file that is withheld or fails creates no folder there.
        name = output_name(pos, src, root, args.keep_names)
        final = out_dir / name
        part = out_dir / f".redacting-{pos:04d}-{secrets.token_hex(4)}.part"
        review = run_dir / "review" / f"review-{pos:04d}.pdf" if args.review_copy else None
        leak = {"pattern_hits": 0, "value_hits": 0, "pages": []}
        placed: dict = {"folders": [], "claimed": False, "withheld": None}
        try:
            write_pages(pdf, inv["pages"], rects_by_page, pad, part, review, args, year, terms_rx, leak_values, leak)
            problems = check_output(part, inv["pages"])
            removed = {"text_layer_characters": text_chars, "annotations": inv["annotations"],
                       "form_fields": inv["form_fields"], "links": inv["links"],
                       "outline_entries": inv["outline_entries"], "javascript_actions": inv["javascript_actions"],
                       "metadata_fields": inv["metadata_fields"], "thumbnails": inv["thumbnails"],
                       "structure_tree": inv["structure_tree"], "xfa": inv["xfa"]}
            rec.update(found_in_text_layer=dict(sorted(found_layer.items())),
                       found_by_ocr=dict(sorted(found_ocr.items())),
                       pages_with_findings=pages_with_findings,
                       same_value_elsewhere=same_value,
                       leak_check=leak,
                       needs_review=[{"flag": k, "pages": v} for k, v in sorted(flags.items())], removed=removed)
            if problems:
                _discard(part, review, final, placed)
                rec.update(status="error", error="rebuilt_file_failed_its_check")
                return rec
            if leak["pages"]:
                (run_dir / "withheld").mkdir(exist_ok=True, mode=0o700)
                withheld = run_dir / "withheld" / f"withheld-{pos:04d}.pdf"
                RT.write_private(withheld, part.read_bytes())
                placed["withheld"] = withheld
                part.unlink()
                rec.update(status="withheld", withheld_in_run_folder=f"withheld/withheld-{pos:04d}.pdf")
                if review:
                    rec["review_copy_in_run_folder"] = f"review/{review.name}"
                return rec
            _make_folders(final.parent, out_dir, placed["folders"])
            # O_EXCL: claim the name, never replace a file that is already there.
            os.close(os.open(final, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600))
            placed["claimed"] = True
            os.replace(part, final)
        except BaseException:
            # Nothing half-written or unreported stays behind, in the output folder or in the run folder.
            _discard(part, review, final, placed)
            raise
        # A source's name can itself be an identifier: with --keep-names only the manifest says it.
        rec.update(status="written", output=name if not args.keep_names else "named after its source (see the manifest)")
        rec["_output_name"] = name
        if review:
            rec["review_copy_in_run_folder"] = f"review/{review.name}"
        return rec
    finally:
        pdf.close()


def _make_folders(folder: Path, top: Path, made: list[Path]) -> None:
    """Creates the folders from `top` down to `folder`, each mode 700, and records in
    `made` the ones this call created."""
    for d in reversed([folder, *folder.parents]):
        if d == top or not _inside(d, top) or d.is_dir():
            continue
        d.mkdir(mode=0o700)
        made.append(d)


def _discard(part: Path, review: Path | None, final: Path, placed: dict) -> None:
    """Removes what a file that did not finish left behind: its partial output, its review
    copy, a withheld copy, the output name it claimed and the folders it created for that name."""
    for leftover in (part, review, placed["withheld"]):
        with contextlib.suppress(FileNotFoundError):
            if leftover is not None:
                leftover.unlink()
    if placed["claimed"]:
        with contextlib.suppress(FileNotFoundError):
            final.unlink()
    for d in reversed(placed["folders"]):
        with contextlib.suppress(OSError):  # not empty: another file's output is in it
            d.rmdir()


def _create(path: Path):
    return os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
                             | getattr(os, "O_BINARY", 0), 0o600), "wb")


def write_pages(pdf, pages: int, rects_by_page, pad: int, part: Path, review: Path | None, args, year: int,
                terms_rx, leak_values: set, leak: dict) -> None:
    """Renders each page again, burns its boxes, runs the leak check on the burnt page and
    writes it to `part` (and, on request, an outlined copy to `review`)."""
    import detect

    if review is not None:
        review.parent.mkdir(exist_ok=True, mode=0o700)
    with _create(part) as fh, (_create(review) if review is not None else contextlib.nullcontext()) as rfh:
        writer = ImagePdfWriter(fh, args.dpi)
        review_writer = ImagePdfWriter(rfh, args.dpi) if rfh else None
        for i in range(pages):
            page = pdf[i]
            gray = render_gray(page, args.dpi)
            rects = merge_boxes(rects_by_page[i], pad, gray.width, gray.height)
            if review_writer:
                outlined = _outlined(page, rects, args.dpi)
                review_writer.add_page(bitmap_bytes(outlined), outlined.width, outlined.height, 1)
                outlined.close()
            burn(gray, rects)
            gray_bytes = bitmap_bytes(gray)
            words, _ = ocr(gray_bytes, gray.width, gray.height, args.dpi)
            hits = len(_distinct(detect.find_spans(words.text, year, terms_rx, lines_only=True)))
            vhits = detect.leaked_values(words.text, leak_values)
            if hits or vhits:
                leak["pages"].append(i + 1)
                leak["pattern_hits"] += hits
                leak["value_hits"] += vhits
            if args.color:
                colour = page.render(scale=args.dpi / 72, draw_annots=True, may_draw_forms=True,
                                     rev_byteorder=True, fill_color=(255, 255, 255, 255))
                burn(colour, rects)
                writer.add_page(bitmap_bytes(colour), colour.width, colour.height, colour.n_channels)
                colour.close()
            else:
                writer.add_page(gray_bytes, gray.width, gray.height, 1)
            gray.close()
            page.close()
        writer.close()
        if review_writer:
            review_writer.close()


def _distinct(spans: list) -> list:
    """One span per place: the per-line and the whole-page passes often find the same one."""
    seen, out = set(), []
    for sp in sorted(spans, key=lambda x: (x.start, -(x.end - x.start))):
        if any(a <= sp.start and sp.end <= b for a, b in seen):
            continue
        seen.add((sp.start, sp.end))
        out.append(sp)
    return out


def _outlined(page, rects, dpi: int):
    bm = render_gray(page, dpi)
    outline(bm, rects, max(2, dpi // 100))
    return bm


# ---------------------------------------------------------------- commands

def cmd_doctor(_args) -> int:
    ok = True
    checks = [("runtime_folder", RT.runtime_dir().is_dir(), str(RT.runtime_dir())),
              ("running_in_runtime", RT.in_runtime(), str(RT.venv_python()))]
    if RT.in_runtime():
        problems = RT.runtime_problems()
        checks.append(("runtime_matches_lock_and_pins", not problems, "; ".join(problems) or "ok"))
    else:
        checks.append(("runtime_matches_lock_and_pins", False, "run doctor with the runtime's Python"))
    pre = sandbox_prefix()
    checks.append(("os_sandbox", pre is not None, pre[0] if pre else "none found"))
    for name, good, detail in checks:
        ok = ok and good
        emit({"event": "check", "check": name, "ok": bool(good), "detail": detail})
    emit({"event": "doctor", "ok": ok, "script_version": SCRIPT_VERSION})
    return EXIT_OK if ok else EXIT_RUNTIME


def _common(args) -> tuple[list[tuple[Path, Path]], int, list[Path]]:
    if not DPI_RANGE[0] <= args.dpi <= DPI_RANGE[1]:
        raise Refusal(f"--dpi must be from {DPI_RANGE[0]} to {DPI_RANGE[1]}")
    if not 1 <= args.max_file_mb <= 500 or not 1 <= args.max_pages <= 2000 or not 1 <= args.max_total_pages <= 20000:
        raise Refusal("a limit is outside its allowed range")
    return collect_inputs(args.inputs, args.recursive)


def plan_file(pos: int, src: Path, root: Path, args) -> dict:
    """What run would do with one file, read inside the sandbox. Writes nothing."""
    size = src.stat().st_size
    rec = {"event": "plan", "file": f"#{pos}", "size_mb": round(size / 1048576, 2)}
    if size > args.max_file_mb * 1024 * 1024:
        rec["would_refuse"] = "too_large"
        return rec
    data = read_input(src)
    pdf, err = (None, "not_a_pdf") if b"%PDF-" not in data[:1024] else open_pdf(data)
    if err:
        rec["would_refuse"] = err
        return rec
    try:
        pdf.init_forms()
        inv = inventory(pdf)
    finally:
        pdf.close()
    rec.update(inv)
    reason = refusal_reason(inv, args)
    if reason:
        rec["would_refuse"] = reason
    else:
        rec["output"] = output_name(pos, src, root, False) if not args.keep_names else "named after its source"
    return rec


def cmd_plan(args) -> int:
    files, skipped_links, folders = _common(args)
    out = Path(args.output_dir).expanduser().resolve() if args.output_dir else None
    check_folders(files, folders, out, None, None)
    check_output_names(files, args.keep_names)
    total_pages = refused = 0
    for pos, (src, root) in enumerate(files, start=1):
        try:
            rec = plan_file(pos, src, root, args)
        except Exception as e:  # noqa: BLE001 - its message can carry a file's name or document text
            rec = {"event": "plan", "file": f"#{pos}", "would_refuse": "error", "error": type(e).__name__}
        if "would_refuse" in rec:
            refused += 1
        else:
            total_pages += rec["pages"]
        emit(rec)
    emit({"event": "plan_summary", "files": len(files), "would_refuse": refused, "pages": total_pages,
          "over_total_page_limit": total_pages > args.max_total_pages, "symbolic_links_skipped": skipped_links,
          "estimated_minutes": round(total_pages * 4 * (args.dpi / 300) ** 2 / 60, 1),
          "settings": {"dpi": args.dpi, "color": args.color, "ocr": "always, English", "replacement": "blank box"},
          "note": NOT_VALIDATED})
    return EXIT_REVIEW if refused else EXIT_OK


def cmd_run(args) -> int:
    files, skipped_links, folders = _common(args)
    out_dir = Path(args.output_dir).expanduser()
    out_dir = (out_dir if out_dir.is_absolute() else Path.cwd() / out_dir).resolve()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = Path(args.run_dir).expanduser().resolve() if args.run_dir else RT.runs_dir() / f"{stamp}-{secrets.token_hex(4)}"
    terms_path = Path(args.terms).expanduser().resolve() if args.terms else None
    check_folders(files, folders, out_dir, run_dir, terms_path)
    check_output_names(files, args.keep_names)
    terms_rx = None
    if terms_path:
        import detect

        try:
            terms = terms_path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            raise Refusal("the terms file cannot be read as UTF-8 text")
        terms_rx = detect.term_pattern([t for t in terms if t.strip() and not t.lstrip().startswith("#")])
    out_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    run_dir.mkdir(parents=True, exist_ok=False, mode=0o700)
    args._pages_left = args.max_total_pages
    year = date.today().year
    counts = {"written": 0, "withheld": 0, "refused": 0, "error": 0}
    manifest_files = []
    needs_review = 0
    started = time.time()
    for pos, (src, root) in enumerate(files, start=1):
        try:
            rec = process_file(pos, src, root, args, out_dir, run_dir, terms_rx, year)
        except Exception as e:  # noqa: BLE001 - never print a message that could carry document text
            rec = {"event": "file", "file": f"#{pos}", "status": "error", "error": type(e).__name__}
        counts[rec["status"]] += 1
        needs_review += bool(rec.get("needs_review"))
        output_name_for_manifest = rec.pop("_output_name", None)
        emit(rec)
        manifest_files.append({"file": rec["file"], "source": str(src.relative_to(root)),
                               **{k: v for k, v in rec.items() if k not in ("event", "file")},
                               **({"output": output_name_for_manifest} if output_name_for_manifest else {})})
    manifest = {"skill": "pdf-pii-redaction", "script_version": SCRIPT_VERSION, "run": run_dir.name,
                "settings": {"dpi": args.dpi, "color": args.color, "keep_names": args.keep_names,
                             "ocr": "always, English (tessdata_fast 4.1.0)", "replacement": "blank box",
                             "listed_terms": bool(terms_rx), "os_sandbox": args._sandbox},
                "runtime": {"pypdfium2": RT.locked_version(), "tesseract_sha256": (RT.read_runtime_json() or {}).get("tesseract", {}).get("sha256"),
                            "eng_traineddata_sha256": RT.TESSDATA_ENG_SHA256},
                "output_folder": str(out_dir), "files": manifest_files, "note": NOT_VALIDATED}
    RT.write_private(run_dir / "manifest.json", json.dumps(manifest, indent=2).encode())
    if counts["error"]:
        code = EXIT_ERROR
    elif counts["withheld"] or counts["refused"] or needs_review:
        code = EXIT_REVIEW
    else:
        code = EXIT_OK
    emit({"event": "summary", "files": len(files), **counts, "files_needing_review": needs_review,
          "symbolic_links_skipped": skipped_links, "output_folder": str(out_dir), "run_folder": str(run_dir),
          "manifest": "manifest.json in the run folder (for the person; it names the source files)",
          "seconds": round(time.time() - started, 1), "os_sandbox": args._sandbox, "exit": code,
          "note": NOT_VALIDATED})
    return code


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="redact_pdf.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="check the runtime and the sandbox")
    for name in ("plan", "run"):
        p = sub.add_parser(name)
        p.add_argument("inputs", nargs="+")
        p.add_argument("--output-dir", required=(name == "run"))
        p.add_argument("--recursive", action="store_true")
        p.add_argument("--dpi", type=int, default=300)
        p.add_argument("--color", action="store_true", help="keep colour in the output (larger files)")
        p.add_argument("--keep-names", action="store_true", help="name outputs after their sources")
        p.add_argument("--max-file-mb", type=int, default=100)
        p.add_argument("--max-pages", type=int, default=300)
        p.add_argument("--max-total-pages", type=int, default=2000)
        p.add_argument("--allow-no-os-sandbox", action="store_true", help=argparse.SUPPRESS)
        if name == "run":
            p.add_argument("--terms", help="a file of names or numbers to remove, one a line (the person's)")
            p.add_argument("--review-copy", action="store_true",
                           help="write a copy with outlined boxes to the run folder, for the person only")
            p.add_argument("--run-dir", help="the private run folder (default: inside the runtime folder)")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "doctor":
            return cmd_doctor(args)
        problems = RT.runtime_problems()
        if problems:
            emit({"event": "runtime", "ok": False, "problems": problems})
            return EXIT_RUNTIME
        args._sandbox = enter_sandbox(args)
        return cmd_plan(args) if args.command == "plan" else cmd_run(args)
    except Refusal as e:
        emit({"event": "refused", "reason": str(e)})
        return EXIT_REFUSED
    except Exception as e:  # noqa: BLE001 - a message or traceback can carry a file's name or document text
        emit({"event": "error", "error": type(e).__name__})
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())

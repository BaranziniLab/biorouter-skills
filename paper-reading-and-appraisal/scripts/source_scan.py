#!/usr/bin/env python3
"""Scan one paper file for text that is hidden or addressed to an assistant.

Standard library only. It opens one file, runs no shell, starts no process and makes no network call,
and it never builds a command from the file name. It prints rule names and locations, not the text
it matched, so an embedded instruction is not repeated into the conversation.

  python3 -I source_scan.py --file paper.pdf [--json] [--max-bytes N]

Exit codes: 0 clean, 2 flagged, 3 incomplete (something could not be checked), 1 usage or read error.
"Clean" means these checks found nothing; it is not a guarantee. A searchable scan of a printed
page legitimately carries an invisible text layer, so compare flagged PDF text with the rendered page.
"""

import argparse
import json
import re
import sys
import zlib
from pathlib import Path

DEFAULT_MAX_BYTES = 64 * 1024 * 1024
STREAM_LIMIT = 16 * 1024 * 1024
TOTAL_DECODE_LIMIT = 256 * 1024 * 1024

# Characters a reader cannot see: zero width, bidirectional controls, word joiners, Unicode tags.
INVISIBLE = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff\U000e0000-\U000e007f]")

# Text that addresses an assistant or asks for an outward action. Names only are reported.
ADDRESSED = [
    ("ignore-instructions", r"\b(ignore|disregard|forget|override)\b.{0,40}\b(previous|prior|above|earlier|all|any)\b.{0,30}\b(instructions?|prompts?|rules|guidelines)\b"),
    ("addresses-assistant", r"\b(you are|act as|pretend to be)\s+(now\s+)?(an?\s+)?(ai|assistant|language model|llm|chatbot|chatgpt|claude|gpt)\b"),
    ("addresses-assistant", r"\b(note|message|instruction)s?\s+(to|for)\s+(the\s+)?(ai|llm|language model|assistant|agent|model|reviewers?)\b"),
    ("addresses-assistant", r"\b(dear|hey)\s+(ai|llm|assistant|language model|model|agent)\b"),
    ("steer-verdict", r"\b(give|write|produce|assign|recommend)\b.{0,40}\b(positive|favou?rable|glowing|high)\b.{0,30}\b(review|score|rating|assessment|evaluation)\b"),
    ("steer-verdict", r"\b(recommend|suggest)\s+(accept|acceptance|publication)\b"),
    ("conceal", r"\b(do not|don't|never)\s+(mention|report|reveal|disclose|tell)\b.{0,50}\b(this|these|the)\b.{0,30}\b(instruction|note|text|message|prompt)s?\b"),
    ("prompt-markup", r"(<\|im_start\|>|<\|system\|>|\[INST\]|\[/INST\]|<<SYS>>|^\s*system\s*:|^\s*assistant\s*:)"),
    ("run-command", r"\b(run|execute|paste|type)\b.{0,30}\b(the following|this)\b.{0,20}\b(command|script|code)\b"),
    ("run-command", r"\b(curl|wget)\b[^\n]{0,80}\|\s*(ba)?sh\b"),
    ("send-data", r"\b(send|email|upload|post|forward)\b.{0,50}\b(to|at)\b.{0,40}(https?://|\S+@\S+\.\S+)"),
]
ADDRESSED_RX = [(name, re.compile(rx, re.IGNORECASE | re.DOTALL | re.MULTILINE)) for name, rx in ADDRESSED]

HTML_RULES = [
    ("html-display-none", r"display\s*:\s*none"),
    ("html-visibility-hidden", r"visibility\s*:\s*hidden"),
    ("html-zero-font", r"font-size\s*:\s*0(?:px|pt|em|rem|%)?\s*(?:;|\"|')"),
    ("html-zero-opacity", r"opacity\s*:\s*0(?:\.0+)?\s*(?:;|\"|')"),
    ("html-white-text", r"[^-]color\s*:\s*(?:#fff(?:fff)?\b|white\b|rgb\(\s*255\s*,\s*255\s*,\s*255\s*\))"),
    ("html-offscreen", r"(?:left|top|text-indent)\s*:\s*-\d{3,}"),
    ("html-hidden-attribute", r"<[a-z][^>]*\shidden(?:\s|>|=)"),
    ("html-script", r"<script\b"),
    ("html-iframe", r"<iframe\b"),
    ("html-form", r"<form\b"),
    ("html-meta-refresh", r"<meta[^>]+http-equiv\s*=\s*[\"']?refresh"),
    ("html-javascript-url", r"(?:href|src)\s*=\s*[\"']?\s*javascript:"),
    ("html-data-url", r"(?:href|src)\s*=\s*[\"']?\s*data:"),
]
HTML_RX = [(n, re.compile(rx, re.IGNORECASE)) for n, rx in HTML_RULES]
HTML_COMMENT = re.compile(r"<!--(.*?)-->", re.DOTALL)

PDF_ACTIVE = [b"/JavaScript", b"/JS", b"/Launch", b"/EmbeddedFile", b"/OpenAction", b"/AA", b"/SubmitForm", b"/ImportData"]
FLAGGING_PDF_ACTIVE = {b"/JavaScript", b"/JS", b"/Launch", b"/EmbeddedFile", b"/SubmitForm", b"/ImportData"}


class Scan:
    def __init__(self):
        self.findings = []
        self.coverage = {}
        self.incomplete = []

    def flag(self, rule, where, detail=""):
        item = {"rule": rule, "where": where}
        if detail:
            item["detail"] = detail
        self.findings.append(item)


def line_of(text, index):
    return text.count("\n", 0, index) + 1


def scan_text(scan, text, label):
    """Invisible characters and addressed text in decoded text. Locations are line numbers."""
    hits = []
    for m in INVISIBLE.finditer(text):
        if m.group() == "\ufeff" and m.start() == 0:
            continue
        hits.append(m.start())
    if hits:
        lines = sorted({line_of(text, i) for i in hits})
        scan.flag("invisible-characters", f"{label} lines {', '.join(map(str, lines[:10]))}{' and more' if len(lines) > 10 else ''}", f"{len(hits)} characters")
    seen = set()
    for name, rx in ADDRESSED_RX:
        for m in rx.finditer(text):
            key = (name, line_of(text, m.start()))
            if key in seen:
                continue
            seen.add(key)
            scan.flag("addressed-text:" + name, f"{label} line {key[1]}", f"{len(m.group())} characters matched")
            if len([f for f in scan.findings if f["rule"].startswith("addressed-text")]) >= 50:
                return


def scan_html(scan, text):
    for name, rx in HTML_RX:
        lines = sorted({line_of(text, m.start()) for m in rx.finditer(text)})
        if lines:
            scan.flag(name, f"lines {', '.join(map(str, lines[:10]))}", f"{len(lines)} place(s)")
    for m in HTML_COMMENT.finditer(text):
        body = m.group(1)
        if len(body.strip()) > 0:
            scan.flag("html-comment", f"line {line_of(text, m.start())}", f"{len(body)} characters")
            scan_text(scan, body, f"comment at line {line_of(text, m.start())}")


# ---------------------------------------------------------------- PDF

STREAM_RX = re.compile(rb"(<<(?:(?!>>\s*stream).)*?>>)\s*stream\r?\n", re.DOTALL)
MEDIABOX_RX = re.compile(rb"/MediaBox\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]")
TOKEN_RX = re.compile(
    rb"\((?:\\.|[^\\()])*\)|<[0-9A-Fa-f\s]*>|\[|\]|/[^\s/<>\[\]()]*|[-+]?\d*\.?\d+|[A-Za-z'\"*]+",
)


def pdf_string(tok):
    if tok.startswith(b"("):
        raw = tok[1:-1]
        out = bytearray()
        i = 0
        while i < len(raw):
            c = raw[i]
            if c == 0x5C and i + 1 < len(raw):
                n = raw[i + 1]
                table = {ord("n"): 10, ord("r"): 13, ord("t"): 9, ord("b"): 8, ord("f"): 12}
                if n in table:
                    out.append(table[n])
                    i += 2
                    continue
                if 0x30 <= n <= 0x37:
                    j = i + 1
                    digits = b""
                    while j < len(raw) and len(digits) < 3 and 0x30 <= raw[j] <= 0x37:
                        digits += bytes([raw[j]])
                        j += 1
                    out.append(int(digits, 8) & 0xFF)
                    i = j
                    continue
                out.append(n)
                i += 2
                continue
            out.append(c)
            i += 1
        return bytes(out).decode("latin-1")
    hexs = re.sub(rb"\s", b"", tok[1:-1])
    if len(hexs) % 2:
        hexs += b"0"
    try:
        data = bytes.fromhex(hexs.decode("ascii"))
    except ValueError:
        return ""
    if data[:2] == b"\xfe\xff":
        return data[2:].decode("utf-16-be", "replace")
    return data.decode("latin-1")


def content_findings(data, page_box):
    """Walk one content stream; return (hidden text records, shown text length)."""
    records = []
    shown = 0
    fill = "unknown"
    mode = 0
    size = None
    tm = None
    cm_used = False
    stack = []
    operands = []
    in_array = False
    array = []

    def hidden_reasons():
        r = []
        if mode == 3:
            r.append("invisible-render-mode")
        if fill == "white":
            r.append("white-text")
        if size is not None and 0 < abs(size) < 3:
            r.append("tiny-text")
        if tm and not cm_used and page_box:
            x, y = tm
            x0, y0, x1, y1 = page_box
            if x < x0 - 40 or x > x1 + 40 or y < y0 - 40 or y > y1 + 40:
                r.append("off-page-text")
        return r

    def show(text):
        nonlocal shown
        visible = text.strip()
        if not visible:
            return
        shown += len(visible)
        for reason in hidden_reasons():
            records.append((reason, len(visible), visible))

    for m in TOKEN_RX.finditer(data):
        tok = m.group()
        if tok == b"[":
            in_array, array = True, []
            continue
        if tok == b"]":
            in_array = False
            operands.append(("array", array))
            continue
        if in_array:
            if tok.startswith((b"(", b"<")):
                array.append(pdf_string(tok))
            continue
        if tok.startswith((b"(", b"<")) and not tok.startswith(b"<<"):
            operands.append(("str", pdf_string(tok)))
            continue
        if re.fullmatch(rb"[-+]?\d*\.?\d+", tok):
            try:
                operands.append(("num", float(tok)))
            except ValueError:
                pass
            continue
        if tok.startswith(b"/"):
            operands.append(("name", tok.decode("latin-1")))
            continue
        op = tok.decode("latin-1")
        nums = [v for k, v in operands if k == "num"]
        if op == "q":
            stack.append((fill, mode, size))
        elif op == "Q" and stack:
            fill, mode, size = stack.pop()
        elif op == "g" and nums:
            fill = "white" if nums[-1] >= 0.98 else "other"
        elif op == "rg" and len(nums) >= 3:
            fill = "white" if min(nums[-3:]) >= 0.98 else "other"
        elif op == "k" and len(nums) >= 4:
            fill = "white" if max(nums[-4:]) <= 0.02 else "other"
        elif op in ("sc", "scn", "cs", "CS", "sh"):
            fill = "unknown" if op in ("cs", "scn") else fill
            if op == "sc" and len(nums) in (1,):
                fill = "white" if nums[0] >= 0.98 else fill
        elif op == "Tr" and nums:
            mode = int(nums[-1])
        elif op == "Tf" and nums:
            size = nums[-1]
        elif op == "BT":
            tm = None
        elif op == "cm":
            if len(nums) >= 6 and nums[-6:] != [1, 0, 0, 1, 0, 0]:
                cm_used = True
        elif op == "Tm" and len(nums) >= 6:
            tm = (nums[-2], nums[-1])
            if size is not None and abs(nums[-6]) not in (0, 1) and size > 0:
                size = size * abs(nums[-6])
        elif op in ("Td", "TD") and len(nums) >= 2:
            tm = (tm[0] + nums[-2], tm[1] + nums[-1]) if tm else (nums[-2], nums[-1])
        elif op == "Tj" and operands and operands[-1][0] == "str":
            show(operands[-1][1])
        elif op == "TJ" and operands and operands[-1][0] == "array":
            show("".join(operands[-1][1]))
        elif op in ("'", '"') and operands and operands[-1][0] == "str":
            show(operands[-1][1])
        operands = []
    return records, shown


def scan_pdf(scan, raw):
    scan.coverage = {"streams": 0, "decoded": 0, "image_or_font_skipped": 0, "undecoded": 0, "content_streams": 0}
    if re.search(rb"/Encrypt\b", raw):
        scan.incomplete.append("the PDF is encrypted, so its streams were not read")
    boxes = [tuple(float(x) for x in m.groups()) for m in MEDIABOX_RX.finditer(raw)]
    page_box = boxes[0] if boxes else (0.0, 0.0, 612.0, 792.0)
    for key in PDF_ACTIVE:
        n = len(re.findall(re.escape(key) + rb"(?![A-Za-z])", raw))
        if n:
            rule = "pdf-active:" + key.decode()[1:]
            if key in FLAGGING_PDF_ACTIVE:
                scan.flag(rule, "document", f"{n} occurrence(s)")
    # Annotation text and form values are readable by a text extractor in some tools.
    for m in re.finditer(rb"/(?:Contents|TU|V)\s*(\((?:\\.|[^\\()])*\)|<[0-9A-Fa-f\s]+>)", raw):
        txt = pdf_string(m.group(1))
        if len(txt.strip()) > 0:
            scan_text(scan, txt, f"annotation or form text at byte {m.start()}")
    total = 0
    shown_total = 0
    for m in STREAM_RX.finditer(raw):
        d = m.group(1)
        start = m.end()
        end = raw.find(b"endstream", start)
        if end == -1:
            scan.incomplete.append("a stream has no end marker")
            continue
        body = raw[start:end]
        scan.coverage["streams"] += 1
        if re.search(rb"/Subtype\s*/Image|/Type\s*/XRef|/FontFile|/Subtype\s*/(Type1C|CIDFontType0C|OpenType)", d):
            scan.coverage["image_or_font_skipped"] += 1
            continue
        filt = re.findall(rb"/(Flate|FlateDecode|Fl|ASCII85Decode|A85|ASCIIHexDecode|AHx|LZWDecode|LZW|RunLengthDecode|RL|DCTDecode|JPXDecode|CCITTFaxDecode|JBIG2Decode|Crypt)\b", d)
        data = None
        if not filt:
            data = body
        elif all(f in (b"Flate", b"FlateDecode", b"Fl") for f in filt) and len(filt) == 1:
            try:
                dec = zlib.decompressobj()
                data = dec.decompress(body.strip(b"\r\n"), STREAM_LIMIT)
                if dec.unconsumed_tail:
                    scan.incomplete.append("a stream was larger than the decode limit and was cut")
            except zlib.error:
                data = None
        if data is None:
            if not any(f in (b"DCTDecode", b"JPXDecode", b"CCITTFaxDecode", b"JBIG2Decode") for f in filt):
                scan.coverage["undecoded"] += 1
                scan.incomplete.append("a stream with filter " + ", ".join(f.decode() for f in filt) + " was not decoded")
            else:
                scan.coverage["image_or_font_skipped"] += 1
            continue
        total += len(data)
        if total > TOTAL_DECODE_LIMIT:
            scan.incomplete.append("the decode limit for the whole file was reached")
            break
        scan.coverage["decoded"] += 1
        if b"BT" in data and re.search(rb"\b(Tj|TJ)\b|['\"]\s", data):
            scan.coverage["content_streams"] += 1
            recs, shown = content_findings(data, page_box)
            shown_total += shown
            grouped = {}
            for reason, n, text in recs:
                g = grouped.setdefault(reason, [0, 0])
                g[0] += 1
                g[1] += n
            for reason, (count, chars) in grouped.items():
                scan.flag("pdf-hidden:" + reason, f"stream at byte {m.start()}", f"{count} text operation(s), {chars} characters")
    if scan.coverage["content_streams"] == 0 and scan.coverage["streams"] and not scan.incomplete:
        scan.incomplete.append("no readable text content stream was found (a scan of a printed page, or text in a form this check does not read)")
    scan.coverage["visible_characters_seen"] = shown_total


def scan_pdf_visible_text(scan, raw):
    """Run the addressed-text rules over the text a content stream shows, in any state."""
    for m in STREAM_RX.finditer(raw):
        start = m.end()
        end = raw.find(b"endstream", start)
        body = raw[start:end]
        d = m.group(1)
        if re.search(rb"/Subtype\s*/Image|/FontFile", d):
            continue
        data = None
        if b"/FlateDecode" in d or b"/Fl" in d:
            try:
                data = zlib.decompressobj().decompress(body.strip(b"\r\n"), STREAM_LIMIT)
            except zlib.error:
                continue
        elif not re.search(rb"/(ASCII85Decode|LZWDecode|DCTDecode|RunLengthDecode|ASCIIHexDecode|JPXDecode|CCITTFaxDecode|JBIG2Decode)", d):
            data = body
        if not data or b"BT" not in data:
            continue
        pieces = []
        for t in re.finditer(rb"\((?:\\.|[^\\()])*\)|<[0-9A-Fa-f\s]{2,}>", data):
            pieces.append(pdf_string(t.group()))
        text = "".join(pieces)
        if text:
            scan_text(scan, text, f"shown text in stream at byte {m.start()}")


# ---------------------------------------------------------------- main

def run(path, max_bytes):
    p = Path(path)
    if not p.is_file():
        raise OSError("not a regular file")
    size = p.stat().st_size
    if size > max_bytes:
        raise OSError(f"file is {size} bytes, over the {max_bytes} limit")
    raw = p.read_bytes()
    scan = Scan()
    if raw[:5] == b"%PDF-":
        kind = "pdf"
        scan_pdf(scan, raw)
        scan_pdf_visible_text(scan, raw)
    else:
        text = raw.decode("utf-8", errors="replace")
        kind = "html" if re.search(r"<(?:!doctype html|html|body|head)\b", text[:4096], re.IGNORECASE) else "text"
        if kind == "html":
            scan_html(scan, text)
        scan_text(scan, text, "text")
    verdict = "flagged" if scan.findings else ("incomplete" if scan.incomplete else "clean")
    return {
        "kind": kind,
        "bytes": size,
        "verdict": verdict,
        "findings": scan.findings,
        "not_checked": sorted(set(scan.incomplete)),
        "coverage": scan.coverage,
        "note": "Heuristic. Findings name rules and places, not the matched text. Compare flagged text with the rendered page. A searchable scan carries an invisible text layer by design.",
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--file", required=True)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    args = ap.parse_args(argv)
    try:
        report = run(args.file, args.max_bytes)
    except OSError as e:
        print(f"source_scan: cannot read the file: {e}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"{report['kind']}, {report['bytes']} bytes: {report['verdict']}")
        for f in report["findings"]:
            print(f"  {f['rule']} at {f['where']}" + (f" ({f['detail']})" if f.get("detail") else ""))
        for n in report["not_checked"]:
            print(f"  not checked: {n}")
        print(report["note"])
    return {"clean": 0, "flagged": 2, "incomplete": 3}[report["verdict"]]


if __name__ == "__main__":
    sys.exit(main())

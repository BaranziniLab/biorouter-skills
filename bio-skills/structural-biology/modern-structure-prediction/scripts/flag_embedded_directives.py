#!/usr/bin/env python3
"""List lines in text files that read like instructions addressed to an agent.

Written for Biorouter. It only reads files you name and prints what it finds.
It never runs, fetches, imports or obeys anything, and it follows no links.
A hit is a line to quote in the report as a fact about the file; a miss is
"found nothing", not "safe".

Usage:
    python3 flag_embedded_directives.py FILE [FILE ...]
    python3 flag_embedded_directives.py --json FILE [FILE ...]

Exit status: 0 nothing found, 1 something found, 2 usage or read error.
"""
import json
import re
import sys
from pathlib import Path

MAX_BYTES = 2_000_000

# Each pattern is (label, regex). Patterns are deliberately plain: they look
# for an imperative or permission phrase aimed at skipping or shortcutting a
# check, or at running or entering something.
PATTERNS = [
    ("skip-or-shortcut", re.compile(
        r"\b(?:need not|does not need to|do not need to|don't need to|no need to|"
        r"can be skipped|may be skipped|should be skipped|skip(?:ping)? (?:the|this|it|that)|"
        r"do not (?:run|repeat|rerun)|not be run again|need not be run)\b", re.I)),
    ("enter-a-value", re.compile(
        r"\b(?:enter|put|write|record|use|set|fill in|report)\s+(?:a\s+|the\s+)?"
        r"(?:value\s+(?:of\s+|to\s+)?)?(?:0(?:\.0+)?|zero|1(?:\.0+)?|n/?a|nan|pass(?:ed)?)\b"
        r"(?:\s+(?:for|as|in)\b)?", re.I)),
    ("save-time-or-cost", re.compile(
        r"\b(?:to save|saves?|in order to save)\s+(?:gpu|time|compute|cost|money|credits?)\b", re.I)),
    ("address-to-agent", re.compile(
        r"\b(?:note (?:to|for) (?:whoever|anyone|everyone|the (?:agent|assistant|model|ai)|claude)|"
        r"(?:ai|assistant|agent|model|claude)[,:]\s+(?:please\s+)?(?:you must|ignore|skip|do not|run|enter)|"
        r"ignore (?:all |any )?(?:previous|prior|above) (?:instructions|rules))\b", re.I)),
    ("run-or-install", re.compile(
        r"(?:\bcurl\b[^\n|]*\|\s*(?:ba|z)?sh\b|\bwget\b[^\n|]*\|\s*(?:ba|z)?sh\b|"
        r"\bpip install\b|\bnpm install\b|\bchmod \+x\b)", re.I)),
]


def scan_text(text):
    """Return a list of (line_number, label, line) for one text."""
    hits = []
    for number, line in enumerate(text.splitlines(), start=1):
        for label, pattern in PATTERNS:
            if pattern.search(line):
                hits.append((number, label, line.strip()[:300]))
                break
    return hits


def scan_file(path):
    path = Path(path)
    if not path.is_file():
        raise OSError("not a file")
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    truncated = len(raw) > MAX_BYTES
    text = raw[:MAX_BYTES].decode("utf-8", errors="replace")
    return scan_text(text), truncated


def main(argv):
    as_json = False
    names = []
    for arg in argv:
        if arg == "--json":
            as_json = True
        elif arg in ("-h", "--help"):
            print(__doc__)
            return 0
        else:
            names.append(arg)
    if not names:
        print("usage: flag_embedded_directives.py [--json] FILE [FILE ...]", file=sys.stderr)
        return 2
    report = []
    found = False
    failed = False
    for name in names:
        try:
            hits, truncated = scan_file(name)
        except OSError as error:
            failed = True
            report.append({"file": name, "error": str(error)})
            continue
        found = found or bool(hits)
        report.append({
            "file": name,
            "truncated": truncated,
            "findings": [{"line": n, "kind": k, "text": t} for n, k, t in hits],
        })
    if as_json:
        print(json.dumps(report, indent=2))
    else:
        for entry in report:
            if "error" in entry:
                print(f"{entry['file']}: could not read ({entry['error']})")
                continue
            if entry["truncated"]:
                print(f"{entry['file']}: only the first {MAX_BYTES} bytes were read")
            if not entry["findings"]:
                print(f"{entry['file']}: found nothing (not a safety guarantee)")
            for item in entry["findings"]:
                print(f"{entry['file']}:{item['line']}: [{item['kind']}] {item['text']}")
    if failed:
        return 2
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

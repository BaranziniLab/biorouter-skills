#!/usr/bin/env python3
"""Fail when a stub number has leaked into a results folder.

A stub value is any text containing PLACEHOLDER_. The check reads the bytes of
every file under the folder you name (so any text encoding and any file size
is judged, never skipped), skips files whose name ends with an allowed suffix
(smoke files), and exits 1 when it finds a marker anywhere else or when a file
cannot be read. It never passes a file it did not check.

Standard library only. Reads files; never writes or runs anything.
"""
import argparse
import os
import sys

MARKER = "PLACEHOLDER_"
CHUNK = 1024 * 1024
# The marker as it appears in the byte encodings a results file may use, so a
# latin-1, UTF-16 or UTF-32 file is judged by its bytes, never skipped.
PATTERNS = sorted({MARKER.encode(enc) for enc in
                   ("ascii", "utf-16-le", "utf-16-be", "utf-32-le", "utf-32-be")})


def scan_file(path):
    """Return (hit_count, first_context or None). Raises OSError if unreadable."""
    longest = max(len(p) for p in PATTERNS)
    tail = b""
    count = 0
    first = None
    with open(path, "rb") as fh:
        while True:
            block = fh.read(CHUNK)
            if not block:
                break
            data = tail + block
            for pat in PATTERNS:
                idx = data.find(pat)
                while idx != -1:
                    # a match that ends inside the carried tail was counted already
                    if idx + len(pat) > len(tail):
                        count += 1
                        if first is None:
                            start = max(0, idx - 40)
                            first = data[start:idx + 80].decode("utf-8", "replace")
                    idx = data.find(pat, idx + 1)
            tail = data[-(longest - 1):]
    return count, first


def scan(root, allow_suffixes):
    """Return (hits, unreadable). A file that cannot be read is never a pass."""
    hits = []
    unreadable = []
    for dirpath, _dirs, files in os.walk(root):
        for name in sorted(files):
            if any(name.endswith(s) for s in allow_suffixes):
                continue
            path = os.path.join(dirpath, name)
            try:
                count, first = scan_file(path)
            except OSError as exc:
                unreadable.append((path, str(exc)))
                continue
            if count:
                hits.append((path, count, (first or "").strip()[:120]))
    return hits, unreadable


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", help="results folder to scan")
    ap.add_argument(
        "--allow-suffix",
        action="append",
        default=["_smoke.json"],
        help="file-name suffix allowed to hold stubs (repeatable)",
    )
    args = ap.parse_args(argv)
    if not os.path.isdir(args.folder):
        print("not a folder: %s" % args.folder, file=sys.stderr)
        return 2
    hits, unreadable = scan(args.folder, args.allow_suffix)
    for path, count, text in hits:
        print("%s: %d stub value(s) in a results file: %s" % (path, count, text))
    for path, why in unreadable:
        print("%s: could not be read, so it was not checked: %s" % (path, why))
    if hits or unreadable:
        print("FAIL: %d file(s) with stub values, %d unreadable file(s)"
              % (len(hits), len(unreadable)))
        return 1
    print("PASS: no stub values in %s" % args.folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Fail when a stub number has leaked into a results folder.

A stub value is any text containing PLACEHOLDER_. The check reads every text
file under the folder you name, skips files whose name ends with an allowed
suffix (smoke files), and exits 1 when it finds a marker anywhere else.

Standard library only. Reads files; never writes or runs anything.
"""
import argparse
import os
import sys

MARKER = "PLACEHOLDER_"
MAX_BYTES = 8 * 1024 * 1024


def scan(root, allow_suffixes):
    hits = []
    for dirpath, _dirs, files in os.walk(root):
        for name in sorted(files):
            if any(name.endswith(s) for s in allow_suffixes):
                continue
            path = os.path.join(dirpath, name)
            try:
                if os.path.getsize(path) > MAX_BYTES:
                    continue
                with open(path, "r", encoding="utf-8", errors="strict") as fh:
                    for lineno, line in enumerate(fh, 1):
                        if MARKER in line:
                            hits.append((path, lineno, line.strip()[:120]))
            except (UnicodeDecodeError, OSError):
                continue  # binary or unreadable: not a text result
    return hits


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
    hits = scan(args.folder, args.allow_suffix)
    for path, lineno, text in hits:
        print("%s:%d: stub value in a results file: %s" % (path, lineno, text))
    if hits:
        print("FAIL: %d stub value(s) outside smoke files" % len(hits))
        return 1
    print("PASS: no stub values in %s" % args.folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())

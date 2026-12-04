#!/usr/bin/env python3
"""Print the DuckDB sandbox prelude for one run.

The prelude confines DuckDB to the folders and files you name and then locks
its configuration, so a later statement cannot widen anything. This script
only writes text: it opens no database, reads no data file and runs no SQL.

DuckDB lets a query read AND write every folder and file it is allowed, so the
input folders are writable to DuckDB itself. run_locked.py adds the write lock
that keeps them read-only; sql_guard.py refuses such writes as well.

Usage:
  make_prelude.py --read DIR_OR_FILE [--read ...] [--write-dir DIR]
                  [--memory-limit 4GB] [--threads 4] [--temp-dir DIR]
                  [--load excel] [--client cli|python]

Leave out --write-dir for a read-only query. Without --temp-dir, spilling to
disk is switched off (temp_directory is set to ''), because DuckDB would
otherwise allow a .tmp folder in the folder it runs from. --client cli (the
default) ends with the command-line tool's .safe_mode, which switches off its
dot commands; --client python leaves that line out.
"""

import argparse
import os
import re
import sys
from pathlib import Path

ALLOWED_EXTENSIONS = ("excel",)
CREDENTIAL_PARTS = {".ssh", ".aws", ".gnupg", ".kube", ".docker", ".netrc", ".pgpass"}
LIMIT_PATTERN = re.compile(r"^[0-9]{1,6}(\.[0-9]{1,2})?(KB|MB|GB|TB|KiB|MiB|GiB|TiB)$")
EXIT_REFUSED = 3
CLIENTS = ("cli", "python")


class Refused(Exception):
    pass


def quote(text):
    """A SQL string literal: single quotes doubled, nothing else changed."""
    return "'" + text.replace("'", "''") + "'"


def clean_path(raw, what):
    if not raw or any(ord(c) < 32 or ord(c) == 127 for c in raw):
        raise Refused(f"{what}: the path is empty or holds a control character")
    if any(c in raw for c in "*?[]{}"):
        raise Refused(f"{what}: wildcards are not allowed; name a folder instead")
    if not os.path.isabs(raw):
        raise Refused(f"{what}: the path must be absolute")
    resolved = Path(os.path.realpath(raw))
    if resolved == Path(resolved.anchor):
        raise Refused(f"{what}: the filesystem root is not allowed")
    if resolved == Path.home().resolve():
        raise Refused(f"{what}: the home folder itself is not allowed; name a project folder")
    parts = {p.lower() for p in resolved.parts}
    if parts & CREDENTIAL_PARTS:
        raise Refused(f"{what}: a credential folder is not allowed")
    return resolved


def inside(child, parent):
    return child == parent or parent in child.parents


def overlaps(folder, read):
    """True when a folder DuckDB may write shares ground with an input: one holds the
    other, or, for a single input file, the folder is the file's own folder.

    A folder below a single input file's own folder (in/results beside in/a.csv) does
    not overlap and is accepted: the file sits beside that folder, not in it, so neither
    DuckDB's allowed folder nor the write lock's writable folder reaches the file."""
    if read.is_dir():
        return inside(folder, read) or inside(read, folder)
    return folder == read.parent or inside(read, folder)


def build(args):
    reads = [clean_path(p, "--read") for p in args.read]
    if not reads:
        raise Refused("name at least one --read folder or file")
    write_dir = clean_path(args.write_dir, "--write-dir") if args.write_dir else None
    temp_dir = clean_path(args.temp_dir, "--temp-dir") if args.temp_dir else None

    for r in reads:
        if not r.exists():
            raise Refused(f"--read does not exist: {r}")
    if write_dir is not None:
        if not write_dir.is_dir():
            raise Refused(f"--write-dir must be an existing folder: {write_dir}")
        if any(overlaps(write_dir, r) for r in reads):
            raise Refused("the output folder and an input overlap; use a separate output folder")
    if temp_dir is not None:
        if not temp_dir.is_dir():
            raise Refused(f"--temp-dir must be an existing folder: {temp_dir}")
        # DuckDB may write the spill folder, so it follows the output folder's rule.
        if any(overlaps(temp_dir, r) for r in reads):
            raise Refused("the spill folder and an input overlap; use a separate --temp-dir")
        if write_dir is not None and (inside(temp_dir, write_dir) or inside(write_dir, temp_dir)):
            raise Refused("the spill folder and the output folder overlap; use a separate --temp-dir")
    client = getattr(args, "client", "cli")
    if client not in CLIENTS:
        raise Refused(f"--client must be one of: {', '.join(CLIENTS)}")

    if not LIMIT_PATTERN.match(args.memory_limit):
        raise Refused("--memory-limit must look like 4GB or 512MB")
    if not 1 <= args.threads <= 256:
        raise Refused("--threads must be between 1 and 256")
    for ext in args.load:
        if ext not in ALLOWED_EXTENSIONS:
            raise Refused(f"--load allows only: {', '.join(ALLOWED_EXTENSIONS)}")

    dirs = [r for r in reads if r.is_dir()]
    files = [r for r in reads if not r.is_dir()]
    allowed_dirs = list(dirs)
    for extra in (write_dir, temp_dir):
        if extra is not None:
            allowed_dirs.append(extra)

    lines = [
        "-- Sandbox prelude written by make_prelude.py. Read it before you run it.",
    ]
    for ext in args.load:
        lines.append(f"LOAD {ext};")
    lines.append(f"SET memory_limit = {quote(args.memory_limit)};")
    lines.append(f"SET threads = {args.threads};")
    # Always set: left alone, an in-memory database spills to .tmp in the folder DuckDB
    # runs from, and switching external access off allows that folder.
    lines.append(f"SET temp_directory = {quote(str(temp_dir)) if temp_dir is not None else quote('')};")
    lines.append("SET allow_persistent_secrets = false;")
    lines.append("SET autoinstall_known_extensions = false;")
    lines.append("SET autoload_known_extensions = false;")
    if allowed_dirs:
        lines.append("SET allowed_directories = [" + ", ".join(quote(str(d)) for d in allowed_dirs) + "];")
    if files:
        lines.append("SET allowed_paths = [" + ", ".join(quote(str(f)) for f in files) + "];")
    lines.append("SET enable_external_access = false;")
    lines.append("SET lock_configuration = true;")
    if client == "cli":
        # The command-line tool's own switch for its dot commands (.shell, .output, .read
        # and the rest). It also tries to set the two settings above again, which the
        # lock refuses with two error lines on stderr; the dot commands still go off.
        lines.append(".safe_mode")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--read", action="append", default=[], help="input folder or file (repeat)")
    parser.add_argument("--write-dir", help="one existing folder results may be written to")
    parser.add_argument("--temp-dir", help="an existing folder DuckDB may spill to")
    parser.add_argument("--memory-limit", default="4GB")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--load", action="append", default=[], help="extension to load first (excel)")
    parser.add_argument("--client", default="cli", help="cli (the duckdb command-line tool) or python")
    args = parser.parse_args(argv)
    try:
        sys.stdout.write(build(args))
    except Refused as err:
        sys.stderr.write(f"refused: {err}\n")
        return EXIT_REFUSED
    return 0


if __name__ == "__main__":
    sys.exit(main())

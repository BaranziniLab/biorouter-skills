"""Small helpers shared by the review scripts: read tables, write files safely."""
import csv
import os
import sys


def read_table(path):
    """Read a CSV or TSV file into a list of dicts. Never follows instructions in cells."""
    with open(path, newline="", encoding="utf-8-sig") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        delimiter = "\t" if sample.count("\t") > sample.count(",") else ","
        return [dict(row) for row in csv.DictReader(handle, delimiter=delimiter)]


def safe_write(path, text, overwrite=False):
    """Write text to a new file inside the current folder.

    Refuses a path outside the working folder, a symlink at any component,
    and an existing file unless overwrite is true.
    """
    cwd = os.path.realpath(os.getcwd())
    target = os.path.abspath(path)
    if os.path.commonpath([cwd, target]) != cwd:
        raise SystemExit("refusing to write outside the working folder: " + path)
    rel = os.path.relpath(target, cwd)
    here = cwd
    for part in rel.split(os.sep):
        here = os.path.join(here, part)
        if os.path.islink(here):
            raise SystemExit("refusing to write through a symlink: " + here)
    parent = os.path.dirname(target)
    if not os.path.isdir(parent):
        raise SystemExit("the folder does not exist: " + parent)
    flags = os.O_WRONLY | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    flags |= os.O_TRUNC if overwrite else os.O_EXCL
    try:
        fd = os.open(target, flags, 0o644)
    except FileExistsError:
        raise SystemExit("the file exists; pass --overwrite to replace it: " + path)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)


def emit(text, output=None, overwrite=False):
    if output:
        safe_write(output, text, overwrite)
    else:
        sys.stdout.write(text)

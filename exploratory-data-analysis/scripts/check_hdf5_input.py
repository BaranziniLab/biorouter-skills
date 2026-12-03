#!/usr/bin/env python3
"""Refuse an untrusted HDF5 file (.h5ad, .h5mu, .loom, 10x .h5) that reads other files.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF).

An HDF5 file can point outside itself in three ways, and a reader such as
anndata, scanpy or Seurat follows them without asking:

- an external link: a group member that is an object in another HDF5 file;
- external storage: a dataset whose bytes live in other files, any path;
- a virtual dataset: a dataset assembled from datasets in other files.

So a received .h5ad can make the reader load local files into the matrix or
metadata. This check walks every link of the file without following any of
them and without reading dataset values, and refuses the file if it finds one
of the three, an unknown link type, or more objects than it can check.

Run it before reading any HDF5 file you did not create:

    python3 -I check_hdf5_input.py FILE

Exit status: 0 the file reads nothing outside itself; 1 refused or unreadable;
2 usage error. Object names in the report come from the file and are data.
Needs h5py; makes no network calls.
"""

from __future__ import annotations

import argparse
import json
import os
import stat
import sys

MAX_LINKS = 2_000_000
MAX_DEPTH = 64
MAX_LISTED = 20


def shown(path: str) -> str:
    return path if len(path) <= 120 else path[:117] + "..."


def walk(handle, h5py) -> tuple[int, list[dict[str, str]]]:
    """Every link from the root, children before siblings; problems found."""

    problems: list[dict[str, str]] = []
    seen_groups = {handle.id}
    stack = [("", handle, 0)]
    links = 0
    while stack:
        prefix, group, depth = stack.pop()
        for name in group:
            path = f"{prefix}/{name}"
            links += 1
            if links > MAX_LINKS:
                raise OverflowError
            try:
                link = group.get(name, getlink=True)
            except (TypeError, KeyError, OSError, RuntimeError):
                link = None
            if isinstance(link, h5py.ExternalLink):
                problems.append({"kind": "external_link", "object": shown(path)})
                continue
            if isinstance(link, h5py.SoftLink):
                # Resolves inside this file; its target is checked where it lives.
                continue
            if not isinstance(link, h5py.HardLink):
                problems.append({"kind": "unsupported_link", "object": shown(path)})
                continue
            child = group[name]
            if isinstance(child, h5py.Group):
                if child.id in seen_groups:
                    continue
                seen_groups.add(child.id)
                if depth + 1 >= MAX_DEPTH:
                    raise OverflowError
                stack.append((path, child, depth + 1))
            elif isinstance(child, h5py.Dataset):
                if child.is_virtual:
                    problems.append({"kind": "virtual_dataset", "object": shown(path)})
                if child.external:
                    problems.append({"kind": "external_storage", "object": shown(path)})
    return links, problems


def check(path: str) -> tuple[int, dict[str, object]]:
    name = os.path.basename(path)
    try:
        info = os.stat(path)
    except OSError:
        return 1, {"status": "refused", "file": name, "reason": "the file does not exist or cannot be read"}
    if not stat.S_ISREG(info.st_mode):
        return 1, {"status": "refused", "file": name, "reason": "not a regular file"}
    try:
        import h5py
    except ImportError:
        return 1, {"status": "refused", "file": name, "reason": "h5py is not installed, so the file could not be checked"}
    try:
        with h5py.File(path, "r") as handle:
            links, problems = walk(handle, h5py)
    except OverflowError:
        return 1, {"status": "refused", "file": name, "reason": f"more than {MAX_LINKS} links or {MAX_DEPTH} levels to check"}
    except (OSError, RuntimeError, ValueError, KeyError, TypeError):
        return 1, {"status": "refused", "file": name, "reason": "not a readable HDF5 file"}
    report: dict[str, object] = {"file": name, "links_checked": links}
    if problems:
        report.update(
            status="refused",
            reason="the file reads data from other files; do not open it with anndata, scanpy, Seurat or h5py",
            problem_count=len(problems),
            problems=problems[:MAX_LISTED],
        )
        return 1, report
    report["status"] = "ok"
    return 0, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("file", help="the HDF5 file to check (.h5ad, .h5mu, .loom, .h5)")
    args = parser.parse_args(argv)
    code, report = check(args.file)
    print(json.dumps(report, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Check that a project's release files agree on the version and the date.

    python3 -I check_release_files.py PROJECT_DIR

Reads, never writes:
  pyproject.toml   the [project] version (or notes that it is dynamic)
  CHANGELOG.md     the newest dated section, "## [X.Y.Z] - YYYY-MM-DD"
  CITATION.cff     the top-level version: and date-released: lines

Exit code 0 when every value found agrees, 1 when they disagree or a file is
unusable, 2 for a usage error. It prints only text that matches a version or a
date pattern, never other file content, and it refuses a file that is not inside
PROJECT_DIR once symbolic links are resolved, or is larger than 1 MiB.
Standard library only, no network.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

MAX_BYTES = 1024 * 1024
SEMVER = r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?"
DATE = r"\d{4}-\d{2}-\d{2}"
# What a static pyproject version may look like to be shown and compared: a
# PEP 440 style string such as 1.2, 1.2.0rc1 or 1.2.0.post1. Nothing else is printed.
LOOSE_VERSION = r"\d+(?:\.\d+)*(?:[-._]?(?:a|b|rc|alpha|beta|c|pre|preview|post|rev|r|dev)[-._]?\d*)*(?:\+[0-9A-Za-z.]+)?"


def read_inside(root: Path, name: str) -> str | None:
    """Return the text of root/name, None when it is absent, or raise ValueError."""
    path = root / name
    if not path.exists():
        return None
    real = Path(os.path.realpath(path))
    if root != real and root not in real.parents:
        raise ValueError(f"{name} resolves outside the project folder; not read")
    if not real.is_file():
        raise ValueError(f"{name} is not a regular file")
    if real.stat().st_size > MAX_BYTES:
        raise ValueError(f"{name} is larger than 1 MiB; not read")
    return real.read_text(encoding="utf-8", errors="replace")


def pyproject_version(text: str) -> tuple[str | None, str]:
    """Return (version or None, note) from the [project] table."""
    try:
        import tomllib  # Python 3.11 and later

        project = tomllib.loads(text).get("project", {})
        if "version" in project:
            value = str(project["version"])
            if re.fullmatch(SEMVER, value):
                return value, "static"
            if re.fullmatch(LOOSE_VERSION, value):
                return value, "static, not a semantic version"
            return None, "unreadable version"
        if "version" in project.get("dynamic", []):
            return None, "dynamic (the tag is the version)"
        return None, "no version in [project]"
    except ImportError:  # older Python: a narrow text search of the [project] table
        table = re.search(r"^\[project\]\s*$(.*?)(?=^\[|\Z)", text, re.S | re.M)
        body = table.group(1) if table else ""
        found = re.search(rf'^version\s*=\s*"({LOOSE_VERSION})"\s*$', body, re.M)
        if found:
            ok = re.fullmatch(SEMVER, found.group(1))
            return found.group(1), "static" if ok else "static, not a semantic version"
        if re.search(r"^version\s*=", body, re.M):
            return None, "unreadable version"
        if re.search(r"^dynamic\s*=.*\bversion\b", body, re.M):
            return None, "dynamic (the tag is the version)"
        return None, "no version in [project]"


def changelog_newest(text: str) -> tuple[str, str] | None:
    """The first dated release heading, skipping [Unreleased]."""
    found = re.search(rf"^##\s*\[?v?({SEMVER})\]?\s*-\s*({DATE})\s*$", text, re.M)
    return (found.group(1), found.group(2)) if found else None


def citation_fields(text: str) -> tuple[str | None, str | None]:
    version = re.search(rf'^version:\s*["\']?v?({SEMVER})["\']?\s*$', text, re.M)
    date = re.search(rf'^date-released:\s*["\']?({DATE})["\']?\s*$', text, re.M)
    return (version.group(1) if version else None, date.group(1) if date else None)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: check_release_files.py PROJECT_DIR", file=sys.stderr)
        return 2
    root = Path(os.path.realpath(argv[1]))
    if not root.is_dir():
        print(f"not a folder: {argv[1]}", file=sys.stderr)
        return 2

    problems: list[str] = []
    versions: dict[str, str] = {}
    dates: dict[str, str] = {}

    try:
        text = read_inside(root, "pyproject.toml")
        if text is None:
            print("pyproject.toml: absent")
        else:
            value, note = pyproject_version(text)
            print(f"pyproject.toml: {value or '-'} ({note})")
            if value:
                versions["pyproject.toml"] = value
            if "not a semantic" in note:
                problems.append(f"pyproject.toml: version {value} is not X.Y.Z; write it as Semantic Versioning (for example 1.2.0 or 1.2.0-rc.1) so the files can agree")
            elif note == "unreadable version":
                problems.append("pyproject.toml: [project] version is present but unreadable")
    except ValueError as error:
        problems.append(str(error))

    try:
        text = read_inside(root, "CHANGELOG.md")
        if text is None:
            problems.append("CHANGELOG.md: absent")
        else:
            newest = changelog_newest(text)
            if newest is None:
                problems.append("CHANGELOG.md: no dated release heading like '## [1.2.3] - 2026-01-31'")
            else:
                print(f"CHANGELOG.md: {newest[0]} released {newest[1]}")
                versions["CHANGELOG.md"], dates["CHANGELOG.md"] = newest
    except ValueError as error:
        problems.append(str(error))

    try:
        text = read_inside(root, "CITATION.cff")
        if text is None:
            problems.append("CITATION.cff: absent")
        else:
            version, date = citation_fields(text)
            print(f"CITATION.cff: {version or '-'} released {date or '-'}")
            if version:
                versions["CITATION.cff"] = version
            else:
                problems.append("CITATION.cff: no top-level version")
            if date:
                dates["CITATION.cff"] = date
            else:
                problems.append("CITATION.cff: no top-level date-released")
    except ValueError as error:
        problems.append(str(error))

    if len(set(versions.values())) > 1:
        problems.append("versions disagree: " + ", ".join(f"{k} {v}" for k, v in sorted(versions.items())))
    if len(set(dates.values())) > 1:
        problems.append("release dates disagree: " + ", ".join(f"{k} {v}" for k, v in sorted(dates.items())))

    for line in problems:
        print(f"PROBLEM {line}")
    print("ok" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

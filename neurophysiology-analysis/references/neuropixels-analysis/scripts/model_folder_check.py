#!/usr/bin/env python3
"""Record and check the SHA-256 manifest of a local curation model folder.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF).

A SpikeInterface classifier is a .skops file, and loading one can run code
the file names. This tool lets a model folder be loaded only as the exact
bytes a person reviewed:

  record  hashes every file of a new, absolute, local model folder once, with
          its source (a Hugging Face repository at a 40-character commit, or a
          model the person trained) and the object types the person approved;
  check   confirms, right before each load, that the folder still holds
          exactly those files and bytes, and prints the approved types.

Standard library only; no network access; nothing is loaded or executed. Run
it as: python3 -I model_folder_check.py {record,check} MODEL_DIR --manifest PATH
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from datetime import date
from pathlib import Path

FORMAT = "biorouter-model-folder-manifest/1"
# huggingface_hub keeps download metadata in this subfolder of a local_dir;
# SpikeInterface reads only the folder's top-level files.
IGNORED_DIRECTORY = ".cache"
MAX_FILES = 64
MAX_TOTAL_BYTES = 4 * 1024**3
REPO_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}/[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
TYPE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)+$")


class CheckError(Exception):
    """A refusal with a message that names no file content."""


def shown(name: str) -> str:
    """A file name as printable, bounded text (names come from a download)."""

    return json.dumps(name[:120])


def model_folder(raw: str) -> Path:
    path = Path(raw)
    if not path.is_absolute():
        raise CheckError("the model folder must be an absolute path")
    if ".." in path.parts:
        raise CheckError("the model folder path must not contain '..'")
    try:
        info = path.lstat()
    except OSError:
        raise CheckError("the model folder does not exist") from None
    if stat.S_ISLNK(info.st_mode):
        raise CheckError("the model folder must not be a symbolic link")
    if not stat.S_ISDIR(info.st_mode):
        raise CheckError("the model folder is not a directory")
    return path


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def scan(folder: Path) -> list[dict[str, object]]:
    """Every top-level regular file with its size and SHA-256, refusing anything else."""

    files: list[dict[str, object]] = []
    total = 0
    try:
        listing = sorted(os.scandir(folder), key=lambda e: e.name)
    except OSError:
        raise CheckError("the model folder could not be listed") from None
    for entry in listing:
        if entry.is_symlink():
            raise CheckError(f"{shown(entry.name)} is a symbolic link")
        if entry.is_dir(follow_symlinks=False):
            if entry.name == IGNORED_DIRECTORY:
                continue
            raise CheckError(f"{shown(entry.name)} is a subfolder; a model folder holds files only")
        if not entry.is_file(follow_symlinks=False):
            raise CheckError(f"{shown(entry.name)} is not a regular file")
        size = entry.stat(follow_symlinks=False).st_size
        total += size
        if len(files) >= MAX_FILES or total > MAX_TOTAL_BYTES:
            raise CheckError("the model folder holds too many files or bytes")
        try:
            digest = sha256_of(Path(entry.path))
        except OSError:
            raise CheckError(f"{shown(entry.name)} could not be read") from None
        files.append({"name": entry.name, "bytes": size, "sha256": digest})
    names = [str(f["name"]) for f in files]
    if not any(name.endswith(".skops") for name in names):
        raise CheckError("the model folder holds no .skops file")
    if "model_info.json" not in names:
        raise CheckError("the model folder holds no model_info.json")
    return files


def manifest_path(raw: str, folder: Path) -> Path:
    path = Path(raw)
    if not path.is_absolute():
        raise CheckError("the manifest must be an absolute path")
    if folder.resolve() in path.resolve().parents:
        raise CheckError("keep the manifest outside the model folder")
    return path


def record(args: argparse.Namespace) -> dict[str, object]:
    folder = model_folder(args.model_folder)
    target = manifest_path(args.manifest, folder)
    if args.source == "local":
        if args.revision is not None:
            raise CheckError("a locally trained model has no revision; omit --revision")
    elif REPO_ID.fullmatch(args.source):
        if args.revision is None or not COMMIT.fullmatch(args.revision):
            raise CheckError("a Hugging Face model needs --revision, the 40-character commit it was downloaded at")
    else:
        raise CheckError("--source must be 'local' or a Hugging Face repository id such as owner/name")
    trusted = sorted(set(args.trusted or []))
    for name in trusted:
        if not TYPE_NAME.fullmatch(name):
            raise CheckError("each --trusted value must be a dotted type name such as numpy.dtype")
    manifest = {
        "format": FORMAT,
        "source": args.source,
        "revision": args.revision,
        "recorded": date.today().isoformat(),
        "trusted_types": trusted,
        "files": scan(folder),
    }
    try:
        with open(target, "x", encoding="utf-8") as handle:
            json.dump(manifest, handle, indent=2)
            handle.write("\n")
    except FileExistsError:
        raise CheckError("the manifest already exists; a recorded manifest is never replaced") from None
    except OSError:
        raise CheckError("the manifest could not be written") from None
    return {"status": "recorded", "manifest": str(target), "files": len(manifest["files"])}


def check(args: argparse.Namespace) -> dict[str, object]:
    folder = model_folder(args.model_folder)
    target = manifest_path(args.manifest, folder)
    try:
        manifest = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        raise CheckError("the manifest could not be read as JSON") from None
    if not isinstance(manifest, dict) or manifest.get("format") != FORMAT:
        raise CheckError(f"the manifest is not a {FORMAT} record")
    expected = manifest.get("files")
    if not isinstance(expected, list) or not expected:
        raise CheckError("the manifest lists no files")
    trusted = manifest.get("trusted_types")
    if not isinstance(trusted, list) or not all(isinstance(t, str) and TYPE_NAME.fullmatch(t) for t in trusted):
        raise CheckError("the manifest's trusted_types is not a list of dotted type names")
    actual = {str(f["name"]): f for f in scan(folder)}
    wanted = {}
    for entry in expected:
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
            raise CheckError("the manifest has a malformed file entry")
        wanted[entry["name"]] = entry
    problems = []
    for name in sorted(set(wanted) - set(actual)):
        problems.append(f"{shown(name)} is missing")
    for name in sorted(set(actual) - set(wanted)):
        problems.append(f"{shown(name)} was not recorded")
    for name in sorted(set(wanted) & set(actual)):
        if (wanted[name].get("bytes"), wanted[name].get("sha256")) != (actual[name]["bytes"], actual[name]["sha256"]):
            problems.append(f"{shown(name)} changed")
    if problems:
        raise CheckError("the model folder does not match its manifest: " + "; ".join(problems))
    return {
        "status": "match",
        "model_folder": str(folder),
        "source": manifest.get("source"),
        "revision": manifest.get("revision"),
        "skops_files": sorted(name for name in actual if name.endswith(".skops")),
        "trusted_types": trusted,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    rec = commands.add_parser("record", help="hash a reviewed model folder once")
    rec.add_argument("model_folder", help="absolute path of the local model folder")
    rec.add_argument("--manifest", required=True, help="absolute path of the new manifest, outside the folder")
    rec.add_argument("--source", required=True, help="'local' or the Hugging Face repository id (owner/name)")
    rec.add_argument("--revision", help="the 40-character commit the files were downloaded at")
    rec.add_argument("--trusted", action="append", help="an object type the person approved; repeat as needed")
    chk = commands.add_parser("check", help="confirm the folder still matches its manifest")
    chk.add_argument("model_folder", help="absolute path of the local model folder")
    chk.add_argument("--manifest", required=True, help="absolute path of the recorded manifest")
    args = parser.parse_args(argv)
    try:
        result = record(args) if args.command == "record" else check(args)
    except CheckError as exc:
        print(json.dumps({"status": "refused", "reason": str(exc)}, indent=2))
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

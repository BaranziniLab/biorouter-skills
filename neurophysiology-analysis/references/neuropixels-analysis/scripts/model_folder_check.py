#!/usr/bin/env python3
"""Record and check the SHA-256 manifest of a local curation model folder.

Written for Biorouter. Made by the Baranzini Lab (Wanjun Gu, UCSF).

A SpikeInterface classifier is a .skops file, and loading one can run code
the file names. This tool lets a model folder be loaded only as the exact
bytes a person reviewed:

  record  hashes every file of a new, absolute, local model folder once, with
          its source (a Hugging Face repository at a 40-character commit, or a
          model the person trained) and the object types the person approved,
          and prints the SHA-256 of the manifest it wrote;
  check   confirms that the manifest still has that SHA-256 and that the
          folder still holds exactly the recorded files and bytes;
  stage   does what check does while copying each file into a new private
          folder, so the bytes that were hashed are the bytes a loader reads,
          and prints that folder with the approved types from the manifest.

Load a model only from the folder stage prints, with the types it prints, in
the same step that runs stage. Standard library only; no network access;
nothing is loaded or executed. Run it as:
  python3 -I model_folder_check.py record MODEL_DIR --manifest PATH --source ...
  python3 -I model_folder_check.py {check,stage} MODEL_DIR --manifest PATH --manifest-sha256 HEX
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tempfile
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
DIGEST = re.compile(r"^[0-9a-f]{64}$")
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


def sha256_of(path: Path, size: int, copy_to: Path | None = None) -> str:
    """The SHA-256 of a file of a known size, read once.

    With copy_to, the same bytes are written to a new file there. A file whose
    length differs from size changed while it was read, and is refused.
    """

    digest = hashlib.sha256()
    read = 0
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    # O_NONBLOCK keeps a file swapped for a FIFO from blocking the open.
    fd = os.open(path, os.O_RDONLY | nofollow | getattr(os, "O_NONBLOCK", 0))
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise CheckError(f"{shown(path.name)} is not a regular file")
    with os.fdopen(fd, "rb") as handle:
        out = None
        if copy_to is not None:
            out_fd = os.open(copy_to, os.O_WRONLY | os.O_CREAT | os.O_EXCL | nofollow, 0o600)
            out = os.fdopen(out_fd, "wb")
        try:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                read += len(chunk)
                if read > size:
                    break
                digest.update(chunk)
                if out is not None:
                    out.write(chunk)
        finally:
            if out is not None:
                out.close()
    if read != size:
        raise CheckError(f"{shown(path.name)} changed while it was read")
    return digest.hexdigest()


def scan(folder: Path, copy_into: Path | None = None) -> list[dict[str, object]]:
    """Every top-level regular file with its size and SHA-256, refusing anything else.

    With copy_into, each file's hashed bytes are also written into that folder.
    """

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
            digest = sha256_of(Path(entry.path), size, None if copy_into is None else copy_into / entry.name)
        except OSError:
            raise CheckError(f"{shown(entry.name)} could not be read or copied") from None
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
    data = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    try:
        with open(target, "xb") as handle:
            handle.write(data)
    except FileExistsError:
        raise CheckError("the manifest already exists; a recorded manifest is never replaced") from None
    except OSError:
        raise CheckError("the manifest could not be written") from None
    return {
        "status": "recorded",
        "manifest": str(target),
        "manifest_sha256": hashlib.sha256(data).hexdigest(),
        "files": len(manifest["files"]),
    }


def pinned_manifest(raw: str, folder: Path, expected_sha256: str) -> dict[str, object]:
    """The manifest, read once and accepted only when its bytes have the SHA-256 record printed."""

    if not DIGEST.fullmatch(expected_sha256):
        raise CheckError("--manifest-sha256 must be the 64-character lowercase hex SHA-256 that record printed")
    target = manifest_path(raw, folder)
    try:
        data = target.read_bytes()
    except OSError:
        raise CheckError("the manifest could not be read") from None
    if hashlib.sha256(data).hexdigest() != expected_sha256:
        raise CheckError("the manifest's SHA-256 is not the one recorded; it was changed or replaced")
    try:
        manifest = json.loads(data.decode("utf-8"))
    except (UnicodeError, ValueError):
        raise CheckError("the manifest could not be read as JSON") from None
    if not isinstance(manifest, dict) or manifest.get("format") != FORMAT:
        raise CheckError(f"the manifest is not a {FORMAT} record")
    expected = manifest.get("files")
    if not isinstance(expected, list) or not expected:
        raise CheckError("the manifest lists no files")
    trusted = manifest.get("trusted_types")
    if not isinstance(trusted, list) or not all(isinstance(t, str) and TYPE_NAME.fullmatch(t) for t in trusted):
        raise CheckError("the manifest's trusted_types is not a list of dotted type names")
    return manifest


def compare(manifest: dict[str, object], files: list[dict[str, object]]) -> dict[str, dict[str, object]]:
    """The scanned files by name, when they are exactly the manifest's files and bytes."""

    actual = {str(f["name"]): f for f in files}
    wanted = {}
    expected = manifest["files"]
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
    return actual


def report(manifest: dict[str, object], folder: Path, actual: dict[str, dict[str, object]]) -> dict[str, object]:
    return {
        "status": "match",
        "model_folder": str(folder),
        "source": manifest.get("source"),
        "revision": manifest.get("revision"),
        "skops_files": sorted(name for name in actual if name.endswith(".skops")),
        "trusted_types": manifest["trusted_types"],
    }


def check(args: argparse.Namespace) -> dict[str, object]:
    folder = model_folder(args.model_folder)
    manifest = pinned_manifest(args.manifest, folder, args.manifest_sha256)
    return report(manifest, folder, compare(manifest, scan(folder)))


def stage(args: argparse.Namespace) -> dict[str, object]:
    folder = model_folder(args.model_folder)
    manifest = pinned_manifest(args.manifest, folder, args.manifest_sha256)
    try:
        private = Path(tempfile.mkdtemp(prefix="checked-model-"))
    except OSError:
        raise CheckError("a private folder for the checked copy could not be made") from None
    try:
        compare(manifest, scan(folder, copy_into=private))
        # The copy is read back, so a short write or a change in the private folder is refused too.
        actual = compare(manifest, scan(private))
    except BaseException:
        shutil.rmtree(private, ignore_errors=True)
        raise
    result = report(manifest, private, actual)
    result["checked_folder"] = str(folder)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    rec = commands.add_parser("record", help="hash a reviewed model folder once")
    rec.add_argument("model_folder", help="absolute path of the local model folder")
    rec.add_argument("--manifest", required=True, help="absolute path of the new manifest, outside the folder")
    rec.add_argument("--source", required=True, help="'local' or the Hugging Face repository id (owner/name)")
    rec.add_argument("--revision", help="the 40-character commit the files were downloaded at")
    rec.add_argument("--trusted", action="append", help="an object type the person approved; repeat as needed")
    for name, text in (
        ("check", "confirm the manifest and the folder are unchanged"),
        ("stage", "check, and copy the checked bytes into a new private folder to load from"),
    ):
        verify = commands.add_parser(name, help=text)
        verify.add_argument("model_folder", help="absolute path of the local model folder")
        verify.add_argument("--manifest", required=True, help="absolute path of the recorded manifest")
        verify.add_argument("--manifest-sha256", required=True, help="the manifest SHA-256 that record printed")
    args = parser.parse_args(argv)
    try:
        result = {"record": record, "check": check, "stage": stage}[args.command](args)
    except CheckError as exc:
        print(json.dumps({"status": "refused", "reason": str(exc)}, indent=2))
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

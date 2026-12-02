# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the pdf-pii-redaction skill for Biorouter.
"""
Where the skill's own runtime lives, what it must contain, and the checks that
it still does. Shared by setup_runtime.py (run with any Python 3.10 or later)
and redact_pdf.py (run only with the runtime's own Python).

The runtime is a folder Biorouter owns, never the person's other Python
environments and never a program found on PATH:

    <Biorouter data folder>/skill-runtimes/pdf-pii-redaction/
        venv/            pypdfium2 from requirements.lock, installed with pip
                         --require-hashes --only-binary :all: --no-deps --isolated
        tessdata/        eng.traineddata, the pinned English OCR model
        runtime.json     the Tesseract program the person approved: its resolved
                         path and SHA-256, and the model's SHA-256
        runs/            one private folder per run: manifest, withheld files,
                         review copies (never inside the output folder)

The Biorouter data folder is <BIOROUTER_PATH_ROOT>/data when that variable is
set, %APPDATA%\\UCSF\\biorouter\\data on Windows, and $XDG_DATA_HOME/biorouter
(by default ~/.local/share/biorouter) elsewhere.
"""

from __future__ import annotations

import base64
import contextlib
import csv
import hashlib
import io
import json
import os
import re
import sys
from pathlib import Path

SKILL = "pdf-pii-redaction"
SCRIPTS = Path(__file__).resolve().parent
LOCK_FILE = SCRIPTS / "requirements.lock"

# The English OCR model: eng.traineddata of tesseract-ocr/tessdata_fast at tag 4.1.0
# (commit 65727574dfcd264acbb0c3e07860e4e9e9b22185), Apache-2.0, 4,113,088 bytes.
TESSDATA_ENG_SHA256 = "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"
TESSDATA_ENG_SIZE = 4113088
TESSDATA_ENG_URL = "https://github.com/tesseract-ocr/tessdata_fast/raw/4.1.0/eng.traineddata"

# Fixed places the setup looks for Tesseract. PATH is never searched.
TESSERACT_CANDIDATES = {
    "darwin": ["/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract", "/opt/local/bin/tesseract"],
    "linux": ["/usr/bin/tesseract", "/usr/local/bin/tesseract"],
    "win32": [r"C:\Program Files\Tesseract-OCR\tesseract.exe"],
}
TESSDATA_CANDIDATES = [
    "../share/tessdata", "../share/tesseract-ocr/5/tessdata", "../share/tesseract-ocr/4.00/tessdata",
    "/usr/share/tesseract-ocr/5/tessdata", "/usr/share/tesseract-ocr/4.00/tessdata", "/usr/share/tessdata",
    "tessdata",
]


def data_dir() -> Path:
    root = os.environ.get("BIOROUTER_PATH_ROOT")
    if root:
        return Path(root) / "data"
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "UCSF" / "biorouter" / "data"
    xdg = os.environ.get("XDG_DATA_HOME")
    return (Path(xdg) if xdg and Path(xdg).is_absolute() else Path.home() / ".local" / "share") / "biorouter"


def runtime_dir() -> Path:
    return data_dir() / "skill-runtimes" / SKILL


def venv_dir() -> Path:
    return runtime_dir() / "venv"


def venv_python() -> Path:
    v = venv_dir()
    return v / "Scripts" / "python.exe" if sys.platform == "win32" else v / "bin" / "python"


def runtime_json() -> Path:
    return runtime_dir() / "runtime.json"


def tessdata_dir() -> Path:
    return runtime_dir() / "tessdata"


def runs_dir() -> Path:
    return runtime_dir() / "runs"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def locked_version(package: str = "pypdfium2") -> str | None:
    """The version requirements.lock pins for `package`."""
    m = re.search(r"(?m)^" + re.escape(package) + r"==([0-9][0-9A-Za-z.]*)", LOCK_FILE.read_text(encoding="utf-8"))
    return m.group(1) if m else None


def lock_sha256() -> str:
    return sha256_file(LOCK_FILE)


def write_private(path: Path, data: bytes) -> None:
    """Write a new file readable by its owner only; never follow a link, never overwrite.
    A write that fails removes the file it created, so nothing half-written stays."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags, 0o600)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(path)  # O_EXCL created it, so it is this call's own
        raise


def read_runtime_json() -> dict | None:
    try:
        return json.loads(runtime_json().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------- checks run inside the runtime

def in_runtime() -> bool:
    try:
        return Path(sys.prefix).resolve() == venv_dir().resolve()
    except OSError:
        return False


def venv_isolated() -> bool:
    """The runtime does not see the system's site-packages."""
    try:
        cfg = (venv_dir() / "pyvenv.cfg").read_text(encoding="utf-8")
    except OSError:
        return False
    m = re.search(r"(?mi)^\s*include-system-site-packages\s*=\s*(\S+)", cfg)
    return not (m and m.group(1).lower() == "true")


def record_problems(dist_name: str = "pypdfium2") -> list[str]:
    """Compares every file the installed distribution's RECORD lists with its recorded
    SHA-256. Returns what differs, nothing when it all matches."""
    import importlib.metadata as md

    try:
        dist = md.distribution(dist_name)
    except md.PackageNotFoundError:
        return [f"{dist_name} is not installed in the runtime"]
    record = dist.read_text("RECORD")
    if not record:
        return [f"{dist_name} has no RECORD file"]
    base = Path(dist.locate_file(""))
    problems = []
    checked = 0
    for row in csv.reader(io.StringIO(record)):
        if len(row) < 2 or not row[1]:
            continue
        algo, _, digest = row[1].partition("=")
        if algo != "sha256":
            problems.append(f"{row[0]}: unsupported hash {algo}")
            continue
        path = base / row[0]
        try:
            got = base64.urlsafe_b64encode(hashlib.sha256(path.read_bytes()).digest()).rstrip(b"=").decode()
        except OSError:
            problems.append(f"{row[0]}: missing")
            continue
        checked += 1
        if got != digest:
            problems.append(f"{row[0]}: changed since install")
    if not checked:
        problems.append(f"{dist_name}: RECORD lists no hashed file")
    return problems


def runtime_problems() -> list[str]:
    """Everything that stops a run, in the order a person would fix it. Empty when the
    runtime is the one the person approved."""
    problems: list[str] = []
    if not in_runtime():
        problems.append(f"not running in the skill's runtime; run with {venv_python()} -I")
        return problems
    if not venv_isolated():
        problems.append("the runtime sees the system's site-packages; set it up again with setup_runtime.py")
    import importlib.metadata as md

    want = locked_version()
    try:
        have = md.version("pypdfium2")
    except md.PackageNotFoundError:
        have = None
    if have != want:
        problems.append(f"pypdfium2 is {have or 'missing'}, requirements.lock pins {want}")
    else:
        problems.extend(record_problems("pypdfium2"))
        try:
            import pypdfium2

            if not Path(pypdfium2.__file__).resolve().is_relative_to(venv_dir().resolve()):
                problems.append("pypdfium2 is loaded from outside the runtime")
        except Exception as e:  # noqa: BLE001 - only the kind of failure is reported
            problems.append(f"pypdfium2 does not load ({type(e).__name__})")
    problems.extend(tesseract_problems())
    return problems


def tesseract_problems() -> list[str]:
    rt = read_runtime_json()
    if not rt:
        return ["no runtime.json: run setup_runtime.py pin-tesseract after the person's yes"]
    problems = []
    tess = rt.get("tesseract") or {}
    path = Path(tess.get("path") or "")
    if not path.is_absolute() or not path.is_file():
        problems.append("the approved Tesseract program is missing; pin it again")
    elif sha256_file(path) != tess.get("sha256"):
        problems.append("the Tesseract program changed since the person approved it; pin it again")
    model = tessdata_dir() / "eng.traineddata"
    if not model.is_file() or sha256_file(model) != TESSDATA_ENG_SHA256:
        problems.append("tessdata/eng.traineddata is missing or is not the pinned model")
    if rt.get("lock_sha256") and rt.get("lock_sha256") != lock_sha256():
        problems.append("requirements.lock changed since the runtime was set up; set it up again")
    return problems


def tesseract_path() -> Path:
    return Path((read_runtime_json() or {}).get("tesseract", {}).get("path", ""))

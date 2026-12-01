#!/usr/bin/env python3
# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the pdf-pii-redaction skill for Biorouter.
"""
Sets up the skill's own runtime (see runtime.py) and nothing else. Run it with any
Python 3.10 or later: python3 -I setup_runtime.py <command>.

    plan                     print what is installed and what is missing; changes nothing
    install --yes            create the runtime's Python environment and install the
                             packages of requirements.lock, hash-checked, wheels only
    pin-tesseract --yes [--tesseract PATH] [--tessdata FILE]
                             record the Tesseract program the person approved and copy
                             the pinned English model into the runtime

install and pin-tesseract change the computer, so they run only with --yes, which the
agent passes only after the person said yes in the chat. Nothing here installs a
system package, runs a package manager, edits a shell profile or uses sudo: where
Tesseract or the model is missing, plan prints the command for the person to run.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import runtime as RT  # noqa: E402

INDEX_URL = "https://pypi.org/simple"


def say(**kw) -> None:
    print(json.dumps(kw, ensure_ascii=True), flush=True)


def pip_command() -> list[str]:
    return [str(RT.venv_python()), "-I", "-m", "pip", "install", "--isolated", "--no-input",
            "--disable-pip-version-check", "--no-cache-dir", "--require-hashes", "--only-binary", ":all:",
            "--no-deps", "--index-url", INDEX_URL, "-r", str(RT.LOCK_FILE)]


def tesseract_install_hint() -> str:
    if sys.platform == "darwin":
        return "HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_ANALYTICS=1 brew install tesseract"
    if sys.platform.startswith("linux"):
        return "sudo apt-get install tesseract-ocr tesseract-ocr-eng  (or: sudo dnf install tesseract tesseract-langpack-eng)"
    return "install Tesseract from https://github.com/UB-Mannheim/tesseract/wiki (the installer the Tesseract project links)"


def find_tesseract(explicit: str | None) -> Path | None:
    if explicit:
        p = Path(explicit)
        return p.resolve() if p.is_absolute() and p.is_file() else None
    for c in RT.TESSERACT_CANDIDATES.get(sys.platform if sys.platform in RT.TESSERACT_CANDIDATES else
                                         ("linux" if sys.platform.startswith("linux") else ""), []):
        p = Path(c)
        if p.is_file():
            return p.resolve()
    return None


def find_model(tess: Path | None, explicit: str | None) -> Path | None:
    """An eng.traineddata whose SHA-256 is the pinned one."""
    cands = [Path(explicit)] if explicit else []
    if not explicit:
        cands.append(RT.tessdata_dir() / "eng.traineddata")
        for rel in RT.TESSDATA_CANDIDATES:
            base = Path(rel) if Path(rel).is_absolute() else ((tess.parent / rel) if tess else None)
            if base:
                cands.append(base / "eng.traineddata")
    for c in cands:
        try:
            if c.is_file() and c.stat().st_size == RT.TESSDATA_ENG_SIZE and RT.sha256_file(c) == RT.TESSDATA_ENG_SHA256:
                return c.resolve()
        except OSError:
            continue
    return None


def update_runtime_json(**fields) -> None:
    rt = RT.read_runtime_json() or {"format": 1, "skill": RT.SKILL}
    rt.update(fields)
    tmp = RT.runtime_json().with_name("runtime.json.new")
    if tmp.exists():
        tmp.unlink()
    RT.write_private(tmp, json.dumps(rt, indent=2).encode())
    os.replace(tmp, RT.runtime_json())


def cmd_plan(args) -> int:
    venv_ok = RT.venv_python().is_file()
    say(step="runtime_folder", path=str(RT.runtime_dir()), exists=RT.runtime_dir().is_dir())
    say(step="python_environment", path=str(RT.venv_dir()), python=str(RT.venv_python()), exists=venv_ok,
        action=None if venv_ok else "install --yes creates it and runs: " + " ".join(pip_command()))
    tess = find_tesseract(args.tesseract)
    say(step="tesseract", found=str(tess) if tess else None,
        action=None if tess else "the person installs Tesseract: " + tesseract_install_hint())
    model = find_model(tess, args.tessdata)
    say(step="english_ocr_model", pinned_sha256=RT.TESSDATA_ENG_SHA256, found=str(model) if model else None,
        action=None if model else f"the person downloads the pinned model: mkdir -p '{RT.tessdata_dir()}' && "
                                  f"curl -L -o '{RT.tessdata_dir() / 'eng.traineddata'}' {RT.TESSDATA_ENG_URL}")
    pinned = not RT.tesseract_problems()
    say(step="pinned", ok=pinned, action=None if pinned else "pin-tesseract --yes, after the person's yes")
    return 0


def cmd_install(args) -> int:
    if not args.yes:
        say(refused="install changes the computer; run it with --yes after the person said yes")
        return 2
    RT.runtime_dir().mkdir(parents=True, exist_ok=True, mode=0o700)
    if RT.venv_dir().exists():
        say(refused=f"{RT.venv_dir()} exists; remove it first to install again")
        return 2
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
    rc = subprocess.run([sys.executable, "-I", "-m", "venv", str(RT.venv_dir())], env=env).returncode
    if rc != 0:
        say(failed="creating the Python environment")
        return 5
    rc = subprocess.run(pip_command(), env=env).returncode
    if rc != 0:
        shutil.rmtree(RT.venv_dir(), ignore_errors=True)
        say(failed="pip refused or failed; nothing was kept", command=" ".join(pip_command()))
        return 5
    update_runtime_json(lock_sha256=RT.lock_sha256(),
                        installed=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    say(done="installed", python=str(RT.venv_python()), pypdfium2=RT.locked_version())
    return 0


def cmd_pin(args) -> int:
    if not args.yes:
        say(refused="pin-tesseract records a program the skill will run; use --yes after the person said yes")
        return 2
    tess = find_tesseract(args.tesseract)
    if not tess:
        say(refused="Tesseract not found at a fixed place; give --tesseract with its absolute path",
            install=tesseract_install_hint())
        return 2
    model = find_model(tess, args.tessdata)
    if not model:
        say(refused="no eng.traineddata with the pinned SHA-256", pinned_sha256=RT.TESSDATA_ENG_SHA256,
            download=RT.TESSDATA_ENG_URL)
        return 2
    try:
        version = subprocess.run([str(tess), "--version"], capture_output=True, timeout=30,
                                 env={"PATH": "/usr/bin:/bin"}).stdout.decode("utf-8", "replace").splitlines()[0]
    except (OSError, subprocess.SubprocessError, IndexError):
        say(refused="the Tesseract program did not run")
        return 2
    RT.tessdata_dir().mkdir(parents=True, exist_ok=True, mode=0o700)
    dest = RT.tessdata_dir() / "eng.traineddata"
    if dest.resolve() != model:
        if dest.exists():
            dest.unlink()
        RT.write_private(dest, model.read_bytes())
    if RT.sha256_file(dest) != RT.TESSDATA_ENG_SHA256:
        dest.unlink()
        say(refused="the copied model does not match the pin")
        return 2
    update_runtime_json(tesseract={"path": str(tess), "sha256": RT.sha256_file(tess), "version": version},
                        tessdata={"dir": str(RT.tessdata_dir()), "eng_sha256": RT.TESSDATA_ENG_SHA256},
                        pinned=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    say(done="pinned", tesseract=str(tess), version=version)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="setup_runtime.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--tesseract")
    p.add_argument("--tessdata")
    i = sub.add_parser("install")
    i.add_argument("--yes", action="store_true")
    t = sub.add_parser("pin-tesseract")
    t.add_argument("--yes", action="store_true")
    t.add_argument("--tesseract", help="absolute path of the tesseract program")
    t.add_argument("--tessdata", help="path of an eng.traineddata with the pinned SHA-256")
    args = ap.parse_args(argv)
    return {"plan": cmd_plan, "install": cmd_install, "pin-tesseract": cmd_pin}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())

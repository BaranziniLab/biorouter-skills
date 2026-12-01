#!/usr/bin/env python3
# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the pdf-pii-redaction skill for Biorouter. For the tests only.
"""
Builds a throwaway runtime for the tests without the network, under
BIOROUTER_PATH_ROOT (which run_tests.sh points at a temporary folder; this script
refuses to run without it, so it never touches the person's own runtime):

    python3 -I build_test_runtime.py PYTHON SITE_PACKAGES

PYTHON makes the runtime's environment (python -I -m venv --without-pip), and the
files an existing pypdfium2 install lists in its RECORD are copied from
SITE_PACKAGES into it, unchanged. redact_pdf.py then checks that copy as it checks
a real install: the version requirements.lock pins, and every file's SHA-256
against the RECORD. The person's real runtime is made by setup_runtime.py install,
which downloads the hash-locked wheel instead.
"""

from __future__ import annotations

import csv
import io
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True


def main() -> int:
    if not os.environ.get("BIOROUTER_PATH_ROOT"):
        print("build_test_runtime.py: set BIOROUTER_PATH_ROOT to a temporary folder", file=sys.stderr)
        return 2
    python, site = sys.argv[1], Path(sys.argv[2])
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import runtime as RT

    venv = RT.venv_dir()
    if venv.exists():
        print(f"build_test_runtime.py: {venv} exists", file=sys.stderr)
        return 2
    venv.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([python, "-I", "-m", "venv", "--without-pip", str(venv)], check=True)
    dest = next((venv / "lib").glob("python3*/site-packages"), None) or venv / "Lib" / "site-packages"
    want = RT.locked_version()
    dists = [d for d in site.glob("pypdfium2-*.dist-info") if d.name == f"pypdfium2-{want}.dist-info"]
    if not dists:
        print(f"build_test_runtime.py: no pypdfium2 {want} in {site}", file=sys.stderr)
        return 2
    for row in csv.reader(io.StringIO((dists[0] / "RECORD").read_text(encoding="utf-8"))):
        if not row:
            continue
        src = Path(os.path.normpath(site / row[0]))
        dst = Path(os.path.normpath(dest / row[0]))
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    print(RT.venv_python())
    return 0


if __name__ == "__main__":
    sys.exit(main())

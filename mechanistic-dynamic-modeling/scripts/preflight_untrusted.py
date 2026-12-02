# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Read a folder of downloaded model material and list what would run code, before anything runs.

Written for Biorouter. Published model code is untrusted: ModelDB archives, benchmark
repositories, paper supplements and shared notebooks are programs. This script only reads
text, never imports or executes anything it scans, and prints where it found each risk.
Exit status: 0 nothing flagged, 1 something flagged, 2 unusable input.

    python3 -I preflight_untrusted.py path/to/unpacked-folder
    python3 -I preflight_untrusted.py path/to/unpacked-folder --brian2     # also answer the Brian2 question

It looks for: Brian2 preferences files (Brian2 evaluates a preferences file from the working
folder when it is imported); serialised objects that execute code when loaded (pickle,
joblib, cloudpickle, torch checkpoints, numpy with allow_pickle); raw C, C++ or Cython in
model definitions (NMODL VERBATIM blocks, Brian2 user functions); shell, network and
process calls; build hooks (setup.py, conftest.py, Makefile, shell scripts); and a
distributed ABC or Redis sampler. It does not read .git, __pycache__, node_modules, .venv or venv, and
it does not follow symbolic links; each such folder or link is reported as "unscanned" or "symlink" so the
gap is visible and the exit status is 1. A clean result does not make a folder safe; it means these
patterns were absent. Read the files the run will execute either way.
"""

from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))

import argparse
import hashlib
import os
import re
import sys

MAX_BYTES = 2_000_000
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv"}

BRIAN_PREFS = re.compile(r"^brian_preferences$")
BRIAN_PREFS_WHY = "a Brian2 preferences file: Brian2 evaluates its values with eval() when it is imported"

BY_NAME = [
    (BRIAN_PREFS, "refuse-brian2", BRIAN_PREFS_WHY),
    (re.compile(r"^(setup\.py|setup\.cfg|conftest\.py|Makefile|makefile|install\.sh|run\.sh|build\.sh)$"), "build-hook",
     "a file that runs on install, test collection or build"),
    (re.compile(r"\.(pkl|pickle|joblib|dill)$"), "serialised-code",
     "a serialised object; loading it can run code"),
    (re.compile(r"\.(pt|pth|ckpt)$"), "serialised-code",
     "a PyTorch checkpoint; it is a pickle unless loaded with weights_only=True"),
    (re.compile(r"\.(so|dylib|dll|exe|pyd|o)$"), "binary", "a compiled binary"),
    (re.compile(r"\.mod$"), "nmodl", "an NMODL file: nrnivmodl compiles it, and a VERBATIM block is raw C"),
    (re.compile(r"\.(sh|bash|zsh|command|bat|ps1)$"), "build-hook", "a shell or batch script"),
]

BY_TEXT = [
    (re.compile(r"\b(import|from)\s+brian2\b|\bbrian2\."), "brian2", "imports Brian2"),
    (re.compile(r"\bVERBATIM\b"), "raw-code", "an NMODL VERBATIM block (raw C)"),
    (re.compile(r"@implementation\s*\(|\bcython\b.*\bcode\b|%%cython|cpp_standalone|\bset_device\s*\("), "raw-code",
     "raw C++ or Cython, or a standalone build device"),
    (re.compile(r"\bmake_cmd_unix\b|\bextra_make_args\b"), "refuse-brian2",
     "a Brian2 build-command preference, which is run through a shell"),
    (re.compile(r"\b(pickle|cPickle|cloudpickle|dill|joblib)\.(load|loads)\b|\btorch\.load\s*\((?![^)]*weights_only\s*=\s*True)"),
     "serialised-code", "loads a serialised object that can run code"),
    (re.compile(r"allow_pickle\s*=\s*True"), "serialised-code", "numpy load with allow_pickle=True"),
    (re.compile(r"\byaml\.load\s*\((?![^)]*SafeLoader)"), "serialised-code", "yaml.load without the safe loader"),
    (re.compile(r"\b(os\.system|os\.popen|subprocess\.|pexpect|commands\.getoutput)\b"), "process", "runs another program"),
    (re.compile(r"(?<![\w.])(eval|exec|compile|__import__)\s*\("), "dynamic-code", "evaluates text as code"),
    (re.compile(r"\bhoc\.|\bh\.system\s*\(|\bsystem\s*\(\s*\""), "process", "calls the NEURON hoc interpreter or system()"),
    (re.compile(r"\b(requests|urllib|http\.client|socket|ftplib|paramiko|boto3)\b"), "network", "uses the network"),
    (re.compile(r"\bcurl\b|\bwget\b|\bgit\s+clone\b|\bpip\s+install\b|\bconda\s+install\b|\bsudo\b"), "install", "downloads or installs software"),
    (re.compile(r"RedisEvalParallelSampler|abc-redis|redis\b.*(sampler|worker)|DaskDistributedSampler|MulticoreEvalParallelSampler|MappingSampler"),
     "sampler", "a pyABC sampler other than the single-core one"),
]


def scan(root: _Path) -> list[tuple[str, str, str, int]]:
    hits: list[tuple[str, str, str, int]] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        keep = []
        for d in dirnames:
            sub = _Path(dirpath) / d
            rel_d = str(sub.relative_to(root))
            if sub.is_symlink():
                hits.append((rel_d, "symlink", "a symbolic link to a folder; it was not followed", 0))
                if BRIAN_PREFS.search(d):
                    hits.append((rel_d, "refuse-brian2", BRIAN_PREFS_WHY, 0))
            elif d in SKIP_DIRS:
                hits.append((rel_d, "unscanned", "a folder this script does not read (git hooks and config, "
                             "compiled .pyc files and installed packages can run code); inspect it yourself", 0))
            else:
                keep.append(d)
        dirnames[:] = keep
        for name in filenames:
            path = _Path(dirpath) / name
            rel = str(path.relative_to(root))
            if path.is_symlink():
                hits.append((rel, "symlink", "a symbolic link; it was not followed", 0))
                if BRIAN_PREFS.search(name):
                    hits.append((rel, "refuse-brian2", BRIAN_PREFS_WHY, 0))
                continue
            for pat, kind, why in BY_NAME:
                if pat.search(name):
                    hits.append((rel, kind, why, 0))
            try:
                if path.stat().st_size > MAX_BYTES:
                    hits.append((rel, "unread", f"larger than {MAX_BYTES} bytes, so it was not read", 0))
                    continue
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                hits.append((rel, "unread", "could not be read", 0))
                continue
            if "\x00" in text[:4096]:
                continue  # binary content; the name rules above already had their say
            for lineno, line in enumerate(text.splitlines(), start=1):
                for pat, kind, why in BY_TEXT:
                    if pat.search(line):
                        hits.append((rel, kind, why, lineno))
    return hits


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("folder", type=_Path)
    p.add_argument("--brian2", action="store_true", help="also check the folders Brian2 reads preferences from")
    args = p.parse_args(argv)
    if not args.folder.is_dir():
        print(f"error: {args.folder} is not a folder", file=sys.stderr)
        return 2
    root = args.folder.resolve()
    hits = scan(root)
    refuse_brian2 = any(k == "refuse-brian2" for _, k, _, _ in hits)
    if args.brian2:
        home_prefs = _Path.home() / ".brian" / "user_preferences"
        if home_prefs.exists():
            digest = hashlib.sha256(home_prefs.read_bytes()).hexdigest()[:16]
            hits.append((str(home_prefs), "brian2-home-preferences",
                         f"exists (sha256 {digest}); Brian2 evaluates it on every import, so read it and "
                         "confirm the project wrote it before importing", 0))
            refuse_brian2 = True
        cwd_prefs = _Path.cwd() / "brian_preferences"
        if cwd_prefs.exists() and cwd_prefs.resolve().parent != root:
            hits.append((str(cwd_prefs), "refuse-brian2", "a brian_preferences file in the working folder", 0))
            refuse_brian2 = True
    seen = set()
    for rel, kind, why, line in sorted(hits, key=lambda h: (h[0], h[3], h[1])):
        key = (rel, kind, line)
        if key in seen:
            continue
        seen.add(key)
        print(f"{rel}{':' + str(line) if line else ''}\t{kind}\t{why}")
    if args.brian2 and refuse_brian2:
        print("VERDICT: refuse to import Brian2 here; move needed settings into the script and remove or "
              "review the preferences files first", file=sys.stderr)
    elif args.brian2:
        print("VERDICT: no Brian2 preferences or build-command settings found; still read the model code "
              "the run will execute", file=sys.stderr)
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())

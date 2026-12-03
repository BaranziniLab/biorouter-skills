#!/usr/bin/env python3
"""Read-only probe of a research project's environment files.

Usage:  python3 -I env_probe.py <project-folder> [--json] [--strict]

It reads small text files and reports what is recorded and what is missing.
It never runs project code, never installs anything, never opens the network,
and does not follow symbolic links. Exit status: 0 normally, 1 with --strict
when any WARN is reported, 2 for a usage error.
"""
import json
import os
import re
import sys

SKIP_DIRS = {".git", ".hg", ".svn", "node_modules", ".venv", "venv", ".pixi", "target", "__pycache__",
             ".ipynb_checkpoints", "library", "site-library", ".Rproj.user", ".julia", "dist", "build"}
MAX_DEPTH = 3
MAX_BYTES = 1_000_000
SNAPSHOT = re.compile(r"^https?://(packagemanager\.posit\.co|p3m\.dev)/(cran|bioconductor)/(__linux__/[a-z0-9]+/)?\d{4}-\d{2}-\d{2}/?$")


def read_text(path):
    try:
        if os.path.islink(path) or os.path.getsize(path) > MAX_BYTES:
            return None
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def walk(root):
    root = os.path.abspath(root)
    for current, dirs, files in os.walk(root, followlinks=False):
        depth = current[len(root):].count(os.sep)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not os.path.islink(os.path.join(current, d)))
        if depth >= MAX_DEPTH:
            dirs[:] = []
        yield current, set(files)


def add(findings, level, code, folder, root, message):
    rel = os.path.relpath(folder, root)
    findings.append({"level": level, "code": code, "where": "." if rel == "." else rel, "message": message})


def check_requirements(findings, root, folder, name):
    text = read_text(os.path.join(folder, name))
    if text is None:
        return
    loose = 0
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        if "==" not in line and "@" not in line and "===" not in line:
            loose += 1
    hashed = "--hash=" in text
    if loose and not hashed:
        add(findings, "WARN", "PY001", folder, root,
            f"{name} has {loose} requirement line(s) with no exact version; pin them (uv, pixi or pip-compile with hashes)")


def check_python(findings, root, folder, files):
    has_uv, has_pixi = "uv.lock" in files, "pixi.lock" in files
    lockers = [n for n in ("poetry.lock", "pdm.lock", "uv.lock", "pixi.lock", "conda-lock.yml") if n in files]
    pyproject = read_text(os.path.join(folder, "pyproject.toml")) if "pyproject.toml" in files else None
    if pyproject is not None and re.search(r"^\[project\]", pyproject, re.M) and not lockers:
        add(findings, "WARN", "PY002", folder, root, "pyproject.toml declares a project but no lockfile is committed")
    if has_uv and has_pixi:
        add(findings, "WARN", "PY003", folder, root, "uv.lock and pixi.lock are both present; pick one owner for the Python dependencies")
    for name in sorted(files):
        if re.fullmatch(r"requirements[\w.-]*\.txt", name):
            check_requirements(findings, root, folder, name)
    for name in ("environment.yml", "environment.yaml"):
        if name in files:
            text = read_text(os.path.join(folder, name)) or ""
            if re.search(r"^\s*-\s*defaults\s*$", text, re.M):
                add(findings, "WARN", "PY004", folder, root, f"{name} lists the defaults channel; use conda-forge (and bioconda) with strict priority")
            deps = [l.strip()[2:].strip() for l in text.splitlines() if re.match(r"^\s+-\s+[A-Za-z0-9_.-]+", l) and ":" not in l]
            loose = [d for d in deps if not re.search(r"[=<>]", d)]
            if loose:
                add(findings, "INFO", "PY005", folder, root, f"{name} has {len(loose)} dependency line(s) with no version")
            if not any(n in files for n in ("conda-lock.yml", "pixi.lock")) and not any(n.startswith("conda-") and n.endswith(".lock") for n in files):
                add(findings, "WARN", "PY006", folder, root, f"{name} has no lock (conda-lock.yml or pixi.lock) beside it")


def check_r(findings, root, folder, files):
    uses_r = "DESCRIPTION" in files or any(n.endswith((".R", ".Rmd", ".qmd")) for n in files)
    if "renv.lock" not in files:
        if uses_r and "pixi.lock" not in files:
            add(findings, "INFO", "R001", folder, root, "R code found and no renv.lock; renv::init() records the package versions")
        return
    text = read_text(os.path.join(folder, "renv.lock"))
    try:
        lock = json.loads(text) if text else {}
    except ValueError:
        add(findings, "WARN", "R002", folder, root, "renv.lock is not valid JSON")
        return
    r = lock.get("R", {}) if isinstance(lock, dict) else {}
    if not r.get("Version"):
        add(findings, "WARN", "R003", folder, root, "renv.lock records no R version")
    repos = r.get("Repositories", []) if isinstance(r, dict) else []
    for repo in repos if isinstance(repos, list) else []:
        url = str(repo.get("URL", "")) if isinstance(repo, dict) else ""
        if not SNAPSHOT.match(url):
            add(findings, "WARN", "R004", folder, root,
                f"renv.lock repository {repo.get('Name', '?')} is {url or 'empty'}, which moves over time; use a dated Posit Package Manager snapshot")
    packages = lock.get("Packages", {}) if isinstance(lock, dict) else {}
    unpinned = [n for n, p in packages.items() if isinstance(p, dict) and p.get("Source") == "GitHub" and not p.get("RemoteSha")]
    if unpinned:
        add(findings, "WARN", "R005", folder, root, f"GitHub package(s) with no commit recorded: {', '.join(sorted(unpinned)[:5])}")


def check_julia(findings, root, folder, files):
    if "Project.toml" not in files:
        return
    text = read_text(os.path.join(folder, "Project.toml")) or ""
    if not re.search(r"^\[deps\]", text, re.M):
        return
    manifest = "Manifest.toml" in files or any(re.fullmatch(r"Manifest-v[\d.]+\.toml", n) for n in files)
    if not manifest:
        add(findings, "INFO", "JL001", folder, root, "Project.toml has dependencies and no Manifest.toml; commit one if this is an analysis or application (not a library)")
    if not re.search(r"^\[compat\]", text, re.M):
        add(findings, "WARN", "JL002", folder, root, "Project.toml has no [compat] section")


def check_containers(findings, root, folder, files):
    for name in sorted(files):
        if name == "Dockerfile" or name.endswith((".Dockerfile", ".dockerfile")) or name.endswith(".def"):
            add(findings, "INFO", "CT001", folder, root, f"{name} found; audit it with research-containers scripts/dockerfile_audit.py")


def probe(root):
    findings = []
    seen = []
    for folder, files in walk(root):
        for checker in (check_python, check_r, check_julia, check_containers):
            checker(findings, os.path.abspath(root), folder, files)
        if files & {"pyproject.toml", "uv.lock", "pixi.toml", "pixi.lock", "environment.yml", "renv.lock", "Project.toml", "Manifest.toml", "DESCRIPTION"}:
            seen.append(os.path.relpath(folder, root))
    return findings, seen


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    flags = {a for a in argv[1:] if a.startswith("--")}
    if len(args) != 1 or not flags <= {"--json", "--strict"} or not os.path.isdir(args[0]):
        print("usage: env_probe.py <project-folder> [--json] [--strict]", file=sys.stderr)
        return 2
    findings, seen = probe(args[0])
    if "--json" in flags:
        print(json.dumps({"folders_with_environment_files": seen, "findings": findings}, indent=2))
    else:
        print(f"environment files found in: {', '.join(seen) if seen else 'no folder'}")
        for f in findings:
            print(f"{f['level']} {f['code']} {f['where']}: {f['message']}")
        print(f"{sum(f['level'] == 'WARN' for f in findings)} warning(s), {sum(f['level'] == 'INFO' for f in findings)} note(s)")
    return 1 if "--strict" in flags and any(f["level"] == "WARN" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

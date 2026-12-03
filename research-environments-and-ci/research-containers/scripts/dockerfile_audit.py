#!/usr/bin/env python3
"""Read-only audit of a Dockerfile, an Apptainer definition file, or any text with docker run lines.

Usage:  python3 -I dockerfile_audit.py <file> [--json]

Rules (see references/failure-checklist.md):
  A1 base image not pinned     A2 unpinned package install   A3 download piped into a shell
  A4 ADD of a URL              A5 secret in the file         A6 remote-access software installed
  A7 runs as root              A8 risky run flags            A9 weak .dockerignore
  A10 apt habits

The file is read as text. Nothing is built, run or fetched. Exit status 1 when any FAIL is reported,
0 otherwise, 2 for a usage error.
"""
import json
import os
import re
import sys

SECRET_NAME = re.compile(r"(TOKEN|PASSWORD|PASSWD|SECRET|API_?KEY|ACCESS_?KEY|PRIVATE_?KEY|CREDENTIAL)", re.I)
URL_CREDENTIAL = re.compile(r"[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@", re.I)
PIPE_TO_SHELL = re.compile(r"\b(curl|wget)\b[^|;&]*\|\s*(sudo\s+)?(ba|z|da|k)?sh\b")
REMOTE_ACCESS = re.compile(r"\b(openssh-server|sudo|x11vnc|tigervnc[\w-]*|vnc4server|xrdp)\b")
MAX_BYTES = 1_000_000


def logical_lines(text, definition_file):
    """Yield (line number, text) with backslash continuations joined and comments dropped."""
    out, buf, start = [], "", 0
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not buf and (not line.strip() or line.lstrip().startswith("#")):
            continue
        if line.lstrip().startswith("#") and buf:
            continue
        if not buf:
            start = number
        if line.endswith("\\"):
            buf += line[:-1] + " "
            continue
        buf += line
        out.append((start, buf.strip()))
        buf = ""
    if buf:
        out.append((start, buf.strip()))
    return out


def finding(findings, level, rule, line, message):
    findings.append({"level": level, "rule": rule, "line": line, "message": message})


def check_from(findings, line, ref, stages):
    ref = ref.strip()
    if not ref or ref.lower() == "scratch" or ref in stages or ref.startswith("$"):
        return
    if "@sha256:" in ref:
        return
    name = ref.rsplit("/", 1)[-1]
    if ":" not in name:
        finding(findings, "FAIL", "A1", line, f"base image {ref} has no tag; pin a tag and a digest")
    elif name.endswith(":latest"):
        finding(findings, "FAIL", "A1", line, f"base image {ref} uses latest; pin a tag and a digest")
    else:
        finding(findings, "WARN", "A1", line, f"base image {ref} is pinned by tag only; add its digest (@sha256:...)")


def check_command(findings, line, command):
    if PIPE_TO_SHELL.search(command):
        finding(findings, "FAIL", "A3", line, "a download is piped into a shell; download, verify a checksum, then run")
    if URL_CREDENTIAL.search(command):
        finding(findings, "FAIL", "A5", line, "a URL carries a user name and password or token; use a credential helper or a build secret")
    if re.search(r"\b(apt-get|apt)\b[^;&|]*\binstall\b", command):
        if "--no-install-recommends" not in command:
            finding(findings, "WARN", "A10", line, "apt-get install without --no-install-recommends")
        if "apt-get update" in command and "rm -rf /var/lib/apt/lists" not in command:
            finding(findings, "WARN", "A10", line, "apt lists are not removed in the same step as apt-get update")
        if REMOTE_ACCESS.search(command):
            finding(findings, "WARN", "A6", line, "installs " + REMOTE_ACCESS.search(command).group(1) + "; remove it unless the job needs it")
    for match in re.finditer(r"\b(?:uv\s+)?pip3?\s+install\b([^;&|]*)", command):
        args = match.group(1)
        tokens = args.split()
        if "--require-hashes" in tokens or any(t.startswith(("-r", "--requirement", "-c", "--constraint")) for t in tokens):
            continue
        if re.search(r"--extra-index-url|--index-url=?http://", args):
            finding(findings, "WARN", "A2", line, "an extra package index is added; a second index can supply a same-named package")
        skip = False
        for token in tokens:
            if skip:
                skip = False
                continue
            if token in ("--index-url", "-i", "--extra-index-url", "--find-links", "-f", "--target", "-t", "--prefix", "--python", "--constraint"):
                skip = True
                continue
            if token.startswith("-") or token in (".", "..") or token.startswith((".", "/")):
                continue
            if re.match(r"^[\w.\-\[\],]+$", token) and not re.search(r"(==|===|@|~=)", token):
                if token in ("uv", "pip", "setuptools", "wheel") and "==" not in token:
                    finding(findings, "WARN", "A2", line, f"{token} is installed without a version")
                else:
                    finding(findings, "WARN", "A2", line, f"package {token} is installed without an exact version; install from the lockfile")
    if re.search(r"\b(install\.packages|BiocManager::install|remotes::install_github|devtools::install_github)\b", command):
        finding(findings, "WARN", "A2", line, "R packages installed by name; restore from renv.lock instead")


def check_run_flags(findings, line, text):
    if re.search(r"--privileged\b", text):
        finding(findings, "FAIL", "A8", line, "--privileged gives the container the host's devices")
    if re.search(r"--(userns|pid|net|network|ipc)[= ]host\b", text):
        finding(findings, "FAIL", "A8", line, "a host namespace is shared with the container")
    if "docker.sock" in text:
        finding(findings, "FAIL", "A8", line, "the Docker socket is root on the host; do not mount it")
    if re.search(r"--restart[= ](always|unless-stopped|on-failure)", text):
        finding(findings, "WARN", "A8", line, "a restart policy brings a sandbox back after a reboot; leave it off unless asked")
    if re.search(r"--user[= ]root\b|-u[= ]root\b", text):
        finding(findings, "FAIL", "A7", line, "the container runs as root")
    for match in re.finditer(r"(?:^|\s)(?:-p|--publish)[= ]\s*([^\s]+)", text):
        spec = match.group(1).strip("\"'")
        if spec.startswith("127.0.0.1:") or spec.startswith("[::1]:"):
            continue
        finding(findings, "WARN", "A8", line, f"port {spec} is published on every host interface and bypasses host firewalls; bind it to 127.0.0.1")


def audit_dockerfile(text):
    findings, stages, user_by_stage, current = [], set(), {}, None
    saw_from = False
    for number, line in logical_lines(text, False):
        word, _, rest = line.partition(" ")
        keyword = word.upper()
        if keyword == "FROM":
            parts = rest.split()
            parts = [p for p in parts if not p.startswith("--")]
            if parts:
                check_from(findings, number, parts[0], stages)
                if len(parts) >= 3 and parts[1].upper() == "AS":
                    stages.add(parts[2])
                    current = parts[2]
                else:
                    current = f"stage@{number}"
                user_by_stage[current] = None
                saw_from = True
        elif keyword == "USER":
            if current is not None:
                user_by_stage[current] = rest.split(":")[0].strip()
        elif keyword == "RUN":
            check_command(findings, number, rest)
            check_run_flags(findings, number, rest)
        elif keyword in ("ENV", "ARG"):
            pairs = re.findall(r"([A-Za-z_][A-Za-z0-9_]*)(?:=(\"[^\"]*\"|'[^']*'|\S*))?", rest) if "=" in rest else [(rest.split()[0], " ".join(rest.split()[1:]))] if rest.split() else []
            for name, value in pairs:
                if SECRET_NAME.search(name):
                    value = (value or "").strip("\"'")
                    if value and not value.startswith("$"):
                        finding(findings, "FAIL", "A5", number, f"{keyword} {name} holds a literal value; it stays in the image history")
                    elif keyword == "ARG":
                        finding(findings, "WARN", "A5", number, f"ARG {name} is visible in the image history; use a build secret mount")
            if URL_CREDENTIAL.search(rest):
                finding(findings, "FAIL", "A5", number, "a URL carries a user name and password or token")
        elif keyword == "ADD":
            args = [a for a in rest.split() if not a.startswith("--")]
            if args and re.match(r"https?://", args[0]):
                finding(findings, "FAIL", "A4", number, "ADD of a URL; download with a checksum check in a RUN step, or COPY a verified file")
            else:
                finding(findings, "WARN", "A4", number, "ADD also unpacks archives and fetches URLs; use COPY unless you need that")
    if not saw_from:
        finding(findings, "FAIL", "A1", 0, "no FROM line found")
    elif current is not None:
        user = user_by_stage.get(current)
        if user is None or user.lower() in ("root", "0"):
            finding(findings, "FAIL", "A7", 0, "the final stage runs as root; add USER 1001 (a numeric non-root user)")
    return findings


def audit_definition(text):
    findings, section = [], None
    for number, line in logical_lines(text, True):
        stripped = line.strip()
        if stripped.startswith("%"):
            section = stripped.split()[0].lower()
            continue
        if section is None:
            key, _, value = stripped.partition(":")
            if key.strip().lower() == "from":
                check_from(findings, number, value, set())
            continue
        if section in ("%post", "%setup", "%test"):
            check_command(findings, number, stripped)
            check_run_flags(findings, number, stripped)
        if section in ("%post", "%environment") and re.match(r"^(export\s+)?[A-Z_]*(" + SECRET_NAME.pattern + r")[A-Z_]*=\S+", stripped):
            finding(findings, "FAIL", "A5", number, "a secret is set to a literal value inside the definition file")
    return findings


def audit_dockerignore(path, text):
    findings = []
    if not re.search(r"^\s*(COPY|ADD)\s+(--\S+\s+)*\.{1,2}/?\s", text, re.M | re.I):
        return findings
    ignore = os.path.join(os.path.dirname(os.path.abspath(path)), ".dockerignore")
    try:
        content = open(ignore, "r", encoding="utf-8", errors="replace").read() if os.path.isfile(ignore) else None
    except OSError:
        content = None
    if content is None:
        finding(findings, "WARN", "A9", 0, "COPY . with no .dockerignore beside it; the whole folder, including data and credentials, is sent to the build")
    else:
        lines = {l.strip().rstrip("/") for l in content.splitlines()}
        missing = [name for name in (".git", ".env") if name not in lines]
        if missing:
            finding(findings, "WARN", "A9", 0, f".dockerignore does not exclude {', '.join(missing)}")
    return findings


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    flags = {a for a in argv[1:] if a.startswith("--")}
    if len(args) != 1 or not flags <= {"--json"} or not os.path.isfile(args[0]) or os.path.islink(args[0]):
        print("usage: dockerfile_audit.py <file> [--json]", file=sys.stderr)
        return 2
    path = args[0]
    if os.path.getsize(path) > MAX_BYTES:
        print("file is too large to audit", file=sys.stderr)
        return 2
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    base = os.path.basename(path)
    if base.endswith(".def") or re.search(r"^\s*Bootstrap:", text, re.M):
        findings = audit_definition(text)
    elif re.search(r"^\s*FROM\s", text, re.M | re.I):
        findings = audit_dockerfile(text) + audit_dockerignore(path, text)
    else:
        findings = []
        for number, line in logical_lines(text, False):
            check_run_flags(findings, number, line)
    findings.sort(key=lambda f: (f["line"], f["rule"]))
    if "--json" in flags:
        print(json.dumps({"file": path, "findings": findings}, indent=2))
    else:
        for f in findings:
            where = f"{base}:{f['line']}" if f["line"] else base
            print(f"{f['level']} {f['rule']} {where}: {f['message']}")
        print(f"{sum(f['level'] == 'FAIL' for f in findings)} FAIL, {sum(f['level'] == 'WARN' for f in findings)} WARN")
    return 1 if any(f["level"] == "FAIL" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

#!/usr/bin/env python3
"""Read-only audit of GitHub Actions workflow files.

Usage:  python3 -I workflow_audit.py <workflow.yml | folder> [--json]

It reads workflow files as text and never runs, installs or fetches anything. It is a line-based
reader for ordinary block-style workflows, not a full YAML parser: a construct it cannot read
(flow-style jobs, anchors, heavy templating) is reported as WARN W0 and not guessed at.

Rules (see references/hardened-workflows.md):
  W1 action not pinned to a full commit SHA        W2 permissions missing or too wide
  W3 untrusted trigger with pull request code      W4 untrusted expression inside a shell step
  W5 long-lived publish secret                     W6 checkout keeps the token
  W7 id-token in a job that also builds or tests   W8 publish job without an environment
  W9 installs that run scripts or skip the lock    W10 agent action arguments
  W11 agent job that sends repository content to a hosted model

Exit status: 1 when any FAIL is reported, 0 otherwise, 2 for a usage error.
"""
import json
import os
import re
import sys

MAX_BYTES = 1_000_000
UNTRUSTED = re.compile(
    r"\$\{\{[^}]*\b(github\.event\.(issue\.(title|body)|pull_request\.(title|body|head\.(ref|label|repo\.full_name))|"
    r"comment\.body|review\.body|review_comment\.body|discussion\.(title|body)|head_commit\.(message|author\.(name|email))|"
    r"commits\b[^}]*\.(message|author\.(name|email))|pages\b[^}]*\.page_name|workflow_run\.(head_branch|display_title|head_commit\.message))|"
    r"github\.head_ref)[^}]*\}\}")
SHA = re.compile(r"^[0-9a-f]{40}$")
BUILD_WORDS = re.compile(r"\b(pip|uv|npm|pnpm|yarn|pixi|conda|make|pytest|cargo|R CMD|Rscript|julia|docker build|python -m build|go build|mvn|gradle)\b")


def indent_of(line):
    return len(line) - len(line.lstrip(" "))


def strip_comment(value):
    return re.sub(r"\s+#.*$", "", value).strip()


def parse(text):
    lines = text.splitlines()
    wf = {"triggers": [], "permissions": None, "perm_line": 0, "jobs": [], "unreadable": False}
    top = None
    jobs_indent = None
    job = None
    steps_dash = None
    steps_key_indent = None
    step = None
    i = 0
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        n = i + 1
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        ind = indent_of(raw)
        if "\t" in raw[:ind + 1]:
            wf["unreadable"] = True
        if ind == 0:
            m = re.match(r"^(\"?on\"?|permissions|jobs|env|concurrency|defaults|name|run-name)\s*:\s*(.*)$", stripped)
            top = m.group(1).strip('"') if m else None
            job = step = None
            if m and top == "on":
                value = strip_comment(m.group(2))
                if value:
                    wf["triggers"] += re.findall(r"[a-z_]+", value)
            if m and top == "permissions":
                value = strip_comment(m.group(2))
                wf["permissions"] = value or "{block}"
                wf["perm_line"] = n
            if m and top == "jobs":
                jobs_indent = None
            i += 1
            continue
        if top == "on":
            m = re.match(r"^([a-z_]+)\s*:", stripped) or re.match(r"^-\s*([a-z_]+)\s*$", stripped)
            if m:
                wf["triggers"].append(m.group(1))
        elif top == "permissions" and wf["permissions"] == "{block}":
            pass
        elif top == "jobs":
            if jobs_indent is None:
                jobs_indent = ind
            if ind == jobs_indent:
                m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", stripped)
                if m:
                    job = {"id": m.group(1), "line": n, "permissions": None, "perm_line": n, "environment": False,
                           "steps": [], "uses_workflow": None}
                    wf["jobs"].append(job)
                    step = None
                    steps_dash = None
                else:
                    wf["unreadable"] = True
            elif job is not None:
                if ind == jobs_indent + 2:
                    m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", stripped)
                    if m:
                        key, value = m.group(1), strip_comment(m.group(2))
                        if key == "permissions":
                            job["permissions"] = value or "{block}"
                            job["perm_line"] = n
                        elif key == "environment":
                            job["environment"] = True
                        elif key == "uses":
                            job["uses_workflow"] = value
                        if key == "steps":
                            steps_key_indent = ind
                            steps_dash = None
                            step = None
                        elif key != "steps":
                            steps_dash = None if ind <= (steps_key_indent or 0) else steps_dash
                elif job["permissions"] == "{block}" and ind > jobs_indent + 2 and steps_dash is None and step is None:
                    job.setdefault("perm_items", []).append(stripped)
                if steps_key_indent is not None and ind > jobs_indent + 2:
                    if steps_dash is None and stripped.startswith("-") and ind > steps_key_indent:
                        steps_dash = ind
                    if steps_dash is not None and ind == steps_dash and stripped.startswith("-"):
                        step = {"line": n, "uses": None, "run": "", "run_line": 0, "with": {}, "with_lines": {}}
                        job["steps"].append(step)
                        stripped = stripped[1:].strip()
                        ind_body = ind + 2
                    else:
                        ind_body = ind
                    if step is not None and steps_dash is not None and ind >= steps_dash:
                        m = re.match(r"^uses\s*:\s*(\S+)", stripped)
                        if m:
                            step["uses"] = strip_comment(m.group(1)).strip("'\"")
                        m = re.match(r"^run\s*:\s*(.*)$", stripped)
                        if m:
                            value = strip_comment(m.group(1)) if not m.group(1).strip().startswith(("|", ">")) else ""
                            step["run_line"] = n
                            if m.group(1).strip().startswith(("|", ">")):
                                block = []
                                j = i + 1
                                while j < len(lines) and (not lines[j].strip() or indent_of(lines[j]) > ind_body):
                                    block.append(lines[j])
                                    j += 1
                                step["run"] = "\n".join(block)
                                i = j - 1
                            else:
                                step["run"] = m.group(1)
                        m = re.match(r"^with\s*:\s*$", stripped)
                        if m:
                            j = i + 1
                            while j < len(lines) and (not lines[j].strip() or indent_of(lines[j]) > ind_body):
                                mm = re.match(r"^\s*([A-Za-z0-9_.-]+)\s*:\s*(.*)$", lines[j])
                                if mm:
                                    step["with"][mm.group(1)] = strip_comment(mm.group(2)).strip("'\"") if not mm.group(2).strip().startswith(("|", ">")) else ""
                                    step["with_lines"][mm.group(1)] = j + 1
                                    if mm.group(2).strip().startswith(("|", ">")):
                                        k = j + 1
                                        buf = []
                                        while k < len(lines) and (not lines[k].strip() or indent_of(lines[k]) > indent_of(lines[j])):
                                            buf.append(lines[k])
                                            k += 1
                                        step["with"][mm.group(1)] = "\n".join(buf)
                                        j = k - 1
                                j += 1
                            i = j - 1
        i += 1
    return wf


def audit(text):
    findings = []

    def add(level, rule, line, message):
        findings.append({"level": level, "rule": rule, "line": line, "message": message})

    wf = parse(text)
    if wf["unreadable"] or not wf["jobs"]:
        add("WARN", "W0", 0, "this file is not in the block style the reader understands; read it by hand")
    triggers = set(wf["triggers"])
    wide = {"write-all", "read-all"}
    if wf["permissions"] is None:
        add("WARN", "W2", 0, "no top-level permissions: key; add `permissions: {}` and grant each job what it needs")
    elif wf["permissions"] == "write-all":
        add("FAIL", "W2", wf["perm_line"], "permissions: write-all gives every job a write token")
    for job in wf["jobs"]:
        if job["permissions"] == "write-all":
            add("FAIL", "W2", job["perm_line"], f"job {job['id']} has permissions: write-all")
        if job["permissions"] is None and wf["permissions"] is None:
            add("WARN", "W2", job["line"], f"job {job['id']} sets no permissions, so it gets the repository default token")
        perm_text = " ".join(job.get("perm_items", [])) + " " + (job["permissions"] or "")
        has_idtoken = bool(re.search(r"id-token\s*:\s*write", perm_text))
        run_text = " ".join(s["run"] for s in job["steps"])
        if has_idtoken and BUILD_WORDS.search(run_text):
            add("WARN", "W7", job["perm_line"], f"job {job['id']} holds id-token: write and also installs, builds or tests; split a publish-only job")
        if has_idtoken and not job["environment"]:
            add("WARN", "W8", job["perm_line"], f"job {job['id']} holds id-token: write with no environment: (add required reviewers there)")
        for step in job["steps"]:
            uses = step["uses"]
            if uses and not uses.startswith("./") and not uses.startswith("docker://"):
                ref = uses.split("@", 1)[1] if "@" in uses else ""
                if not SHA.match(ref):
                    add("FAIL", "W1", step["line"], f"{uses} is not pinned to a 40-character commit SHA")
            if uses and uses.startswith("docker://") and "@sha256:" not in uses:
                add("FAIL", "W1", step["line"], f"{uses} is not pinned by digest")
            if uses and uses.split("@")[0].startswith("actions/checkout"):
                if str(step["with"].get("persist-credentials", "")).lower() != "false":
                    add("WARN", "W6", step["line"], "checkout keeps the token in .git/config; add persist-credentials: false")
                ref_value = step["with"].get("ref", "")
                if "pull_request" in ref_value and "head" in ref_value:
                    if triggers & {"pull_request_target", "workflow_run"}:
                        add("FAIL", "W3", step["line"], "checks out pull request code under a trigger that has secrets and a write token")
                if str(step["with"].get("allow-unsafe-pr-checkout", "")).lower() == "true":
                    add("FAIL", "W3", step["line"], "allow-unsafe-pr-checkout runs fork code with the base repository's credentials")
            if UNTRUSTED.search(step["run"]):
                add("FAIL", "W4", step["run_line"] or step["line"], "an untrusted value is expanded inside a shell step; pass it through env: and quote it")
            for key, value in step["with"].items():
                if re.search(r"(token|password)$", key, re.I) and re.search(r"secrets\.(PYPI|NPM|TWINE|CRAN|DOCKER|GHCR)[A-Z_]*", value):
                    add("WARN", "W5", step["with_lines"].get(key, step["line"]), "a long-lived publish secret; use trusted publishing (OIDC) and delete the secret")
            run = step["run"]
            if re.search(r"\bnpm\s+(ci|install|publish)\b", run) and "--ignore-scripts" not in run:
                add("WARN", "W9", step["run_line"] or step["line"], "npm runs package scripts; add --ignore-scripts and rebuild only what needs it")
            if re.search(r"\buv\s+sync\b", run) and not re.search(r"--locked", run):
                note = "--frozen skips the staleness check" if "--frozen" in run else "no --locked"
                add("WARN", "W9", step["run_line"] or step["line"], f"uv sync with {note}; use --locked")
            if re.search(r"\bpixi\s+install\b", run) and "--locked" not in run:
                add("WARN", "W9", step["run_line"] or step["line"], "pixi install without --locked can rewrite pixi.lock; use --locked")
            if re.search(r"\b(conda|mamba|micromamba)\s+(install|update|create)\b[^\n]*(--no-deps|--no-pin|--force-reinstall)", run):
                add("WARN", "W9", step["run_line"] or step["line"], "a conda install flag bypasses the solver and the lock")
            if uses and re.search(r"(claude|codex|copilot|gemini)[-\w]*(action|agent)", uses.split("@")[0], re.I):
                add("WARN", "W11", step["line"], "an agent step sends repository content to a hosted model; keep PHI, private data and unpublished work out of this job")
                for key, value in step["with"].items():
                    if (key.endswith("args") or key.endswith("_args")) and "${{" in value:
                        add("FAIL", "W10", step["with_lines"].get(key, step["line"]), f"an expression is expanded inside {key}; a runtime value can add flags")
                    if re.search(r"dangerously-skip-permissions|bypassPermissions", value):
                        add("FAIL", "W10", step["with_lines"].get(key, step["line"]), "the agent runs with permission checks off")
    for trigger in sorted(triggers & {"pull_request_target", "workflow_run"}):
        add("WARN", "W3", 0, f"trigger {trigger} runs with secrets and a write token; never check out or run pull request code under it")
    return findings


def files_in(path):
    if os.path.isfile(path):
        return [path]
    out = []
    for name in sorted(os.listdir(path)):
        full = os.path.join(path, name)
        if name.endswith((".yml", ".yaml")) and os.path.isfile(full) and not os.path.islink(full):
            out.append(full)
    return out


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    flags = {a for a in argv[1:] if a.startswith("--")}
    if len(args) != 1 or not flags <= {"--json"} or not os.path.exists(args[0]) or os.path.islink(args[0]):
        print("usage: workflow_audit.py <workflow.yml | folder> [--json]", file=sys.stderr)
        return 2
    results = []
    for path in files_in(args[0]):
        if os.path.getsize(path) > MAX_BYTES:
            continue
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            for f in audit(handle.read()):
                results.append(dict(f, file=path))
    results.sort(key=lambda f: (f["file"], f["line"], f["rule"]))
    if "--json" in flags:
        print(json.dumps({"findings": results}, indent=2))
    else:
        for f in results:
            where = f"{os.path.basename(f['file'])}:{f['line']}" if f["line"] else os.path.basename(f["file"])
            print(f"{f['level']} {f['rule']} {where}: {f['message']}")
        print(f"{sum(f['level'] == 'FAIL' for f in results)} FAIL, {sum(f['level'] == 'WARN' for f in results)} WARN")
    return 1 if any(f["level"] == "FAIL" for f in results) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

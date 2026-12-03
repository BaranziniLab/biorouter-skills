"""Tests for workflow_audit.py on invented workflows. Run: python3 -I tests/test_workflow_audit.py"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "scripts", "workflow_audit.py")
ASSETS = os.path.join(os.path.dirname(HERE), "assets")
SHA = "0123456789abcdef0123456789abcdef01234567"


def audit(text, name="wf.yml"):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        done = subprocess.run([sys.executable, "-I", SCRIPT, path, "--json"], capture_output=True, text=True)
        return done.returncode, {(f["level"], f["rule"]) for f in json.loads(done.stdout)["findings"]}


BAD = f"""name: bad
on:
  pull_request_target:
    types: [opened]
permissions: write-all
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          ref: ${{{{ github.event.pull_request.head.sha }}}}
          allow-unsafe-pr-checkout: true
      - run: echo "${{{{ github.event.pull_request.title }}}}"
      - name: install
        run: |
          npm ci
          uv sync --frozen
          pixi install
      - uses: anthropics/claude-code-action@v1
        with:
          claude_args: --model ${{{{ vars.MODEL }}}} --dangerously-skip-permissions
  publish:
    runs-on: ubuntu-latest
    permissions:
      id-token: write
    steps:
      - run: pip install build && python -m build
      - uses: pypa/gh-action-pypi-publish@release/v1
        with:
          password: ${{{{ secrets.PYPI_TOKEN }}}}
"""

GOOD = f"""name: good
on:
  pull_request:
permissions: {{}}
jobs:
  test:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@{SHA}  # v7
        with:
          persist-credentials: false
      - uses: ./.github/actions/local
      - name: title through env
        env:
          TITLE: ${{{{ github.event.pull_request.title }}}}
        run: echo "$TITLE"
      - run: uv sync --locked
"""


def main():
    code, got = audit(BAD)
    assert code == 1
    for expected in [("FAIL", "W1"), ("FAIL", "W2"), ("FAIL", "W3"), ("WARN", "W3"), ("FAIL", "W4"), ("WARN", "W5"),
                     ("WARN", "W6"), ("WARN", "W7"), ("WARN", "W8"), ("WARN", "W9"), ("FAIL", "W10"), ("WARN", "W11")]:
        assert expected in got, (expected, got)

    code, got = audit(GOOD)
    assert code == 0 and not got, got

    # a missing permissions key is a warning and a job without one is reported too
    code, got = audit(GOOD.replace("permissions: {}\n", "").replace("    permissions:\n      contents: read\n", ""))
    assert ("WARN", "W2") in got and code == 0

    # a short SHA is not a pin
    code, got = audit(GOOD.replace(SHA, "0123456"))
    assert ("FAIL", "W1") in got

    # expression injection through github.head_ref and a comment body, and a safe env hand-off
    injected = GOOD.replace('run: echo "$TITLE"', 'run: echo "${{ github.head_ref }} ${{ github.event.comment.body }}"')
    assert ("FAIL", "W4") in audit(injected)[1]
    assert ("FAIL", "W4") not in audit(GOOD)[1]

    # a secret-free expression such as the matrix is fine
    assert ("FAIL", "W4") not in audit(GOOD.replace("uv sync --locked", "echo ${{ matrix.python-version }}"))[1]

    # a flow-style file is reported, not guessed at
    assert ("WARN", "W0") in audit("name: x\non: push\njobs: {a: {runs-on: x}}\n")[1]

    # the shipped recipes pass their own audit with nothing to report
    for name in sorted(os.listdir(ASSETS)):
        if name.endswith(".yml"):
            done = subprocess.run([sys.executable, "-I", SCRIPT, os.path.join(ASSETS, name)], capture_output=True, text=True)
            assert done.returncode == 0 and "0 FAIL, 0 WARN" in done.stdout, (name, done.stdout)

    assert subprocess.run([sys.executable, "-I", SCRIPT], capture_output=True).returncode == 2
    assert subprocess.run([sys.executable, "-I", SCRIPT, "/no/such/file"], capture_output=True).returncode == 2
    print("workflow_audit: all tests passed")


if __name__ == "__main__":
    main()

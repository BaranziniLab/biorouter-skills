"""Tests for dockerfile_audit.py on invented files. Run: python3 -I tests/test_dockerfile_audit.py"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "scripts", "dockerfile_audit.py")
ASSETS = os.path.join(os.path.dirname(HERE), "assets")


def audit(name, text, extra=None):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        for other, content in (extra or {}).items():
            with open(os.path.join(tmp, other), "w", encoding="utf-8") as handle:
                handle.write(content)
        done = subprocess.run([sys.executable, "-I", SCRIPT, path, "--json"], capture_output=True, text=True)
        return done.returncode, {(f["level"], f["rule"]) for f in json.loads(done.stdout)["findings"]}


BAD = """FROM python:latest
ENV API_TOKEN=abc123
ARG DB_PASSWORD
ADD https://example.org/tool.tar.gz /opt/
RUN curl -sSL https://example.org/install.sh | bash
RUN git clone https://user:tok3n@example.org/repo.git
RUN apt-get update && apt-get install -y openssh-server
RUN pip install numpy pandas==2.2.0
COPY . /app
"""

GOOD = """FROM python:3.12-slim@sha256:0000000000000000000000000000000000000000000000000000000000000000
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.lock /tmp/requirements.lock
RUN pip install --no-cache-dir --require-hashes -r /tmp/requirements.lock
COPY src/ /app/src/
USER 1001
ENTRYPOINT ["python", "-m", "demo"]
"""


def main():
    code, got = audit("Dockerfile", BAD, {})
    assert code == 1
    for expected in [("FAIL", "A1"), ("FAIL", "A5"), ("WARN", "A5"), ("FAIL", "A4"), ("FAIL", "A3"), ("WARN", "A6"),
                     ("WARN", "A2"), ("FAIL", "A7"), ("WARN", "A9"), ("WARN", "A10")]:
        assert expected in got, (expected, got)

    code, got = audit("Dockerfile", GOOD)
    assert code == 0 and not got, got

    # tag without digest is a warning; a stage reference and scratch are not flagged
    code, got = audit("Dockerfile", "FROM golang:1.22 AS build\nRUN true\nFROM scratch\nCOPY --from=build /x /x\nUSER 1001\n")
    assert ("WARN", "A1") in got and ("FAIL", "A1") not in got, got
    code, got = audit("Dockerfile", "FROM golang:1.22 AS build\nRUN true\nFROM build\nUSER 1001\n")
    assert ("FAIL", "A7") not in got, got

    # USER root as the last user, and a user set in an earlier stage only
    code, got = audit("Dockerfile", "FROM a:1@sha256:" + "0" * 64 + "\nUSER 1001\nUSER root\n")
    assert ("FAIL", "A7") in got
    code, got = audit("Dockerfile", "FROM a:1@sha256:" + "0" * 64 + " AS one\nUSER 1001\nFROM b:1@sha256:" + "0" * 64 + "\n")
    assert ("FAIL", "A7") in got

    # .dockerignore present and good versus missing .git
    text = GOOD + "COPY . /app\n"
    assert ("WARN", "A9") in audit("Dockerfile", text)[1]
    assert ("WARN", "A9") not in audit("Dockerfile", text, {".dockerignore": ".git\n.env\n"})[1]
    assert ("WARN", "A9") in audit("Dockerfile", text, {".dockerignore": ".git\n"})[1]

    # run flags in a shell script
    script = "docker run --privileged --restart unless-stopped -p 8000:8000 -v /var/run/docker.sock:/var/run/docker.sock --user root x\n"
    code, got = audit("run.sh", script)
    assert code == 1 and {("FAIL", "A8"), ("WARN", "A8"), ("FAIL", "A7")} <= got, got
    assert audit("run.sh", "docker run -p 127.0.0.1:8000:8000 x\n")[1] == set()

    # definition file
    definition = ("Bootstrap: docker\nFrom: ubuntu:latest\n%post\n    pip install requests\n"
                  "    curl -s https://example.org/x | sh\n    export API_KEY=abcdef\n")
    code, got = audit("bad.def", definition)
    assert code == 1 and {("FAIL", "A1"), ("WARN", "A2"), ("FAIL", "A3"), ("FAIL", "A5")} <= got, got

    # the shipped starter files pass their own audit
    for name in ("python.Dockerfile", "r.Dockerfile", "gpu.Dockerfile", "research.def", "gpu.def"):
        done = subprocess.run([sys.executable, "-I", SCRIPT, os.path.join(ASSETS, name)], capture_output=True, text=True)
        assert done.returncode == 0 and "0 WARN" in done.stdout, (name, done.stdout)

    # usage errors
    assert subprocess.run([sys.executable, "-I", SCRIPT], capture_output=True).returncode == 2
    assert subprocess.run([sys.executable, "-I", SCRIPT, "/no/such/file"], capture_output=True).returncode == 2
    print("dockerfile_audit: all tests passed")


if __name__ == "__main__":
    main()

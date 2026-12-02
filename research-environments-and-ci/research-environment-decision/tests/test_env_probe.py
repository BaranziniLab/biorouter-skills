"""Tests for env_probe.py on invented projects. Run: python3 -I tests/test_env_probe.py"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "scripts", "env_probe.py")


def write(root, name, text):
    path = os.path.join(root, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def run(root, *flags):
    return subprocess.run([sys.executable, "-I", SCRIPT, root, "--json", *flags], capture_output=True, text=True)


def codes(root):
    return {f["code"] for f in json.loads(run(root).stdout)["findings"]}


def main():
    with tempfile.TemporaryDirectory() as tmp:
        write(tmp, "pyproject.toml", "[project]\nname = 'demo'\n")
        write(tmp, "requirements.txt", "numpy\npandas==2.2.0\n# comment\n-r other.txt\n")
        write(tmp, "environment.yml", "channels:\n  - defaults\ndependencies:\n  - samtools\n  - numpy=2.1\n")
        assert {"PY001", "PY002", "PY004", "PY005", "PY006"} <= codes(tmp), codes(tmp)

    with tempfile.TemporaryDirectory() as tmp:
        write(tmp, "pyproject.toml", "[project]\nname = 'demo'\n")
        write(tmp, "uv.lock", "version = 1\n")
        write(tmp, "pixi.lock", "version: 6\n")
        got = codes(tmp)
        assert "PY003" in got and "PY002" not in got, got

    with tempfile.TemporaryDirectory() as tmp:
        lock = {"R": {"Version": "4.4.1", "Repositories": [{"Name": "CRAN", "URL": "https://cloud.r-project.org"}]},
                "Packages": {"mypkg": {"Package": "mypkg", "Source": "GitHub"}}}
        write(tmp, "renv.lock", json.dumps(lock))
        assert {"R004", "R005"} <= codes(tmp)
        lock["R"]["Repositories"][0]["URL"] = "https://packagemanager.posit.co/cran/2026-11-15"
        lock["Packages"] = {}
        write(tmp, "renv.lock", json.dumps(lock))
        assert not codes(tmp) & {"R003", "R004", "R005"}
        write(tmp, "renv.lock", "not json")
        assert "R002" in codes(tmp)

    with tempfile.TemporaryDirectory() as tmp:
        write(tmp, "analysis.R", "x <- 1\n")
        assert "R001" in codes(tmp)

    with tempfile.TemporaryDirectory() as tmp:
        write(tmp, "Project.toml", "name = \"Demo\"\n[deps]\nJSON = \"682c06a0-de6a-54ab-a142-c8b1cf79cde6\"\n")
        write(tmp, "Dockerfile", "FROM scratch\n")
        got = codes(tmp)
        assert {"JL001", "JL002", "CT001"} <= got, got
        write(tmp, "Manifest.toml", "julia_version = \"1.11.0\"\n")
        assert "JL001" not in codes(tmp)

    # strict exit code, missing folder, symlink and skipped folders
    with tempfile.TemporaryDirectory() as tmp:
        write(tmp, "pyproject.toml", "[project]\nname = 'demo'\n")
        assert run(tmp, "--strict").returncode == 1
        assert run(tmp).returncode == 0
        write(tmp, ".venv/requirements.txt", "numpy\n")
        assert "PY001" not in codes(tmp)
        outside = tempfile.mkdtemp()
        write(outside, "requirements.txt", "numpy\n")
        os.symlink(outside, os.path.join(tmp, "linked"))
        assert "PY001" not in codes(tmp)
    assert subprocess.run([sys.executable, "-I", SCRIPT, "/no/such/folder"], capture_output=True).returncode == 2
    print("env_probe: all tests passed")


if __name__ == "__main__":
    main()

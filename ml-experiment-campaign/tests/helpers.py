"""Shared helpers: run a script in isolated mode and load a script as a module."""
import importlib.util
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SCRIPTS = os.path.join(SKILL, "scripts")
EXAMPLES = os.path.join(SKILL, "examples")


def run(script, *args, **kw):
    return subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, script), *map(str, args)],
                          capture_output=True, text=True, **kw)


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

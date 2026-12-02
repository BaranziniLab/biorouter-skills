---
name: python-scripting
description: "Python house style: uv projects with a lockfile, a project-local environment, pathlib, logging, type hints at public boundaries, a package-name check before installing a package you chose, and minimal comments; routes packaging, testing, documentation, plotting and code-hardening work to their own skills. Apply whenever writing, editing or reviewing Python code."
license: Apache-2.0
user-invocable: false
metadata:
  version: "1.2.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from awesome-copilot (package check) (GitHub, Inc.)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# Python Scripting Conventions

Always follow these rules when writing any Python code. Inside an existing project, the project's own conventions come first: match its formatter, its test layout and its settings in `pyproject.toml`, and do not reformat code you are not changing.

## Package management

Always use `uv` for package management unless it is genuinely infeasible (for example system-level installs, or a CI environment that does not support it).

- Start a new project with `uv init`. Add a dependency with `uv add <pkg>`, which updates `pyproject.toml` and `uv.lock` together. Run code with `uv run <script>` and restore an environment from the lockfile with `uv sync`.
- Commit `uv.lock` with the project. Pin the Python version in `pyproject.toml` or `.python-version`.
- For a single script with no project, create the environment with `uv venv .venv` and install with `uv pip install <pkg>`.
- Place the `.venv` inside the project or study-specific folder, never in a shared location.
- Use `uv` when it is available. Follow the installation instructions in `ucsf-hpc` for existing CoreHPC Miniforge environments, including `python -m pip` inside the activated environment.

## Before you install a package you chose

Check a package name before installing it when you picked it, not when the person named it. A name that language models invent can be registered by someone else on purpose, so existing is not the same as safe. Use only the official registry (PyPI for Python), never a third-party "package oracle".

1. Confirm that the name exists on PyPI and that it is the package you mean (spelling, and the dash or underscore form).
2. Look at its project links (do they point at the repository you expect), its first release date, how many releases it has and who maintains it. A very new package with no repository, or with a name one letter from a well-known one, is reported to the person and not installed.
3. Pin the version you reviewed with `uv add "<pkg>==<version>"`.
4. In a private chat, never send an internal or unpublished package name to any outside service. Check only public names.

`scripts/package_facts.py` summarises a saved PyPI response for step 2. Save the registry's answer to a file first (`curl -s https://pypi.org/pypi/<name>/json -o facts.json`), then run `python3 -I scripts/package_facts.py facts.json`. The script only reads that file.

## Code habits

- Build paths with `pathlib.Path`, not string concatenation. Read and write text with an explicit `encoding="utf-8"`.
- Use the `logging` module for diagnostics and progress, with a module-level `logger = logging.getLogger(__name__)`. Reserve `print` for the output a script exists to produce.
- Put type hints on the functions that other modules call (public boundaries) and on dataclasses and return values. Internal helpers can go without, unless the project's type checker requires them.
- Set random seeds where a result depends on them, and write them down next to the result.

## Comments

- Keep comments minimal: one short inline comment at most per logical block
- Only add a comment if the logic is genuinely non-obvious; omit otherwise
- Do not write block comments or multi-line comment headers

## Where other Python work goes

- Packaging, testing and documenting a Python project (`pyproject.toml`, pytest, linters and type checkers, Sphinx or MkDocs, pixi): load `scientific-python-development`.
- Scientific plots with matplotlib or seaborn: load `python-visualization`.
- Hardening analysis code for others to run (input checks, tests on real data, determinism): load `research-code-hardening`.

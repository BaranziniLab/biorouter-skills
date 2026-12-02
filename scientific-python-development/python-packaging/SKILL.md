---
name: python-packaging
description: "Create and publish distributable scientific Python packages following Scientific Python community best practices. Covers pyproject.toml, src layout, Hatchling, metadata, CLI entry points, and PyPI publishing. Use when the user wants to create a new Python package, set up pyproject.toml, configure Hatchling, publish to PyPI, or follow Scientific Python packaging standards."
license: Apache-2.0 AND BSD-3-Clause AND MIT
user-invocable: true
metadata:
  version: "1.1.0"
  origin: "third-party"
  upstream: "uw-ssec/savvy/plugins/scientific-python-development/skills/python-packaging@e1084bba4ef18cfe9ce16a459e69df1ebe5018b0"
  credit: "From savvy by UW-SSEC, University of Washington (BSD-3-Clause) and 1 more, packaged for Biorouter by the Baranzini Lab."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from uw-ssec/savvy (plugins/scientific-python-development/skills/python-packaging, commit e1084bba4ef1), BSD-3-Clause. Changes: frontmatter rewritten for Biorouter (name, licence, version metadata); maintenance edits of 2026-12-01 by the Baranzini Lab: one Python 3.12 floor with current NumPy and SciPy floors, pinned GitHub Actions, uv build and publish, and a Sphinx extension list that no longer enables napoleon beside numpydoc. See LICENSE-UPSTREAM. Changes in 1.1.0: the TestPyPI install step installs only the package itself, with --no-deps, in a fresh environment; pointers to python-release and python-agent-cli added; references/choosing-a-name.md added, adapted in part from glebis/claude-skills (name-audition, commit 6ad40256007c), MIT, and see LICENSE-UPSTREAM. -->

# Scientific Python Packaging

## Package Structure

```
my-sci-package/
├── pyproject.toml
├── README.md
├── LICENSE
├── src/
│   └── my_sci_package/
│       ├── __init__.py
│       └── analysis.py
└── tests/
    └── test_analysis.py
```

Use `src/` layout — prevents accidental import of uninstalled code, required for Hatchling auto-discovery.

## Minimal pyproject.toml

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "my-sci-package"
version = "0.1.0"
description = "A scientific Python package"
readme = "README.md"
license = "BSD-3-Clause"
requires-python = ">=3.12"
authors = [
    {name = "Your Name", email = "you@example.com"},
]
dependencies = [
    "numpy>=2.2",
    "scipy>=1.15",
]

[project.urls]
Homepage = "https://github.com/username/my-sci-package"

[dependency-groups]
dev = ["pytest>=8.4", "ruff>=0.9", "mypy>=1.14"]
```

**Version floors.** The templates use one Python floor, 3.12, and NumPy and SciPy floors that go with it (`numpy>=2.2`, `scipy>=1.15`). The rule behind them is SPEC 0 (https://scientific-python.org/specs/spec-0000/): support a Python for three years after its release and a core package such as NumPy or SciPy for two. Those dates move, so when you start a project check the SPEC 0 schedule and raise the floors if it has passed them. Python 3.12 dates from October 2023, so a project started now may already be allowed to drop it. Keep one floor in `requires-python`, the classifiers, the ruff `target-version`, the mypy `python_version`, the CI matrix and the docs build.

Full template with classifiers, optional deps, and CI config: [assets/pyproject-minimal.toml](assets/pyproject-minimal.toml) and [assets/pyproject-full-featured.toml](assets/pyproject-full-featured.toml).

## CLI Entry Point

```toml
[project.scripts]
sci-analyze = "my_sci_package.cli:main"
```

See [scripts/cli-example.py](scripts/cli-example.py) for a Click-based CLI implementation. If an agent or a pipeline will run the command, add `--json` output, exit codes and safe confirmations as described in `python-agent-cli`.

## Publishing Workflow

```bash
# 1. Build (writes the sdist and the wheel to dist/)
uv build
# without uv: python -m build

# 2. Check metadata and distribution
uvx twine check dist/*
# If check fails: fix metadata in [project] section of pyproject.toml and rebuild

# 3. Test on TestPyPI
uv publish --publish-url https://test.pypi.org/legacy/ --check-url https://test.pypi.org/simple/
venv=$(mktemp -d)/venv && python3 -m venv "$venv"   # a fresh, empty environment
"$venv/bin/pip" install --no-deps --index-url https://test.pypi.org/simple/ <my-sci-package>==<version>
# TestPyPI lets anyone register any name, so install only your own package, with --no-deps: never resolve its dependencies from TestPyPI.
# If install fails: check that the version uploaded, then verify dist/ contents with tar -tvf dist/*.tar.gz

# 4. Publish to PyPI
uv publish
```

`uv publish` takes a token from `UV_PUBLISH_TOKEN` (or `--token`), or uses a Trusted Publisher when it runs in GitHub Actions with `id-token: write` (add `--trusted-publishing always` to make it fail rather than fall back to a token). Never put a token in a file that is committed. The older route, `twine upload`, still works and is shown in [references/patterns.md](references/patterns.md).

For automated publishing on GitHub release: [assets/github-actions-publish.yml](assets/github-actions-publish.yml) (uses OIDC Trusted Publishers, so no stored tokens are needed, and pins every action to a full commit SHA; re-check the pins with `gh api` or Dependabot before you copy it).

## Key Rules

- Use `src/` layout — no `setup.py`, `setup.cfg`, or `MANIFEST.in`
- Use Hatchling as build backend (Scientific Python recommendation)
- Set `requires-python` with minimum only — no upper cap
- Use `>=` for dependency lower bounds — avoid upper caps unless absolutely necessary
- Test on TestPyPI before production publish
- Verify SDist contents: `tar -tvf dist/*.tar.gz`
- Choose the name before the first upload, and check it by reading registries, never by installing it: [references/choosing-a-name.md](references/choosing-a-name.md)

## Pre-Publish Checklist

- [ ] `uv build` (or `python -m build`) succeeds
- [ ] `uvx twine check dist/*` passes
- [ ] Installed from wheel in clean virtualenv and imports correctly
- [ ] `requires-python` and dependency versions are correct
- [ ] `LICENSE` file present; `license` field uses SPDX identifier
- [ ] `project.urls` includes repository link

## References

- Dependency version constraints, classifiers, optional extras: [references/metadata.md](references/metadata.md)
- Package structure patterns, versioning strategies: [references/patterns.md](references/patterns.md)
- NumPy-style docstrings: [references/docstrings.md](references/docstrings.md)
- Import errors, missing files, dependency conflicts: [references/common-issues.md](references/common-issues.md)
- Choosing a free name for a package or command: [references/choosing-a-name.md](references/choosing-a-name.md)
- Version, changelog, compatibility promise, CITATION.cff and Zenodo DOI for a release: the `python-release` skill in this bundle
- Scientific Python guidelines: https://learn.scientific-python.org/development/guides/packaging-simple/

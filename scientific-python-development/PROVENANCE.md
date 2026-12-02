# Provenance and credits: Scientific Python Development

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

From savvy by UW-SSEC, University of Washington (BSD-3-Clause), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [savvy](https://github.com/uw-ssec/savvy): `uw-ssec/savvy`, `plugins/scientific-python-development/skills/python-testing, plugins/scientific-python-development/skills/python-packaging/SKILL.md, plugins/scientific-python-development/skills/python-packaging/assets/github-actions-publish.yml, plugins/scientific-python-development/skills/python-packaging/assets/pyproject-full-featured.toml, plugins/scientific-python-development/skills/python-packaging/assets/pyproject-minimal.toml, plugins/scientific-python-development/skills/python-packaging/assets/readme-template.md, plugins/scientific-python-development/skills/python-packaging/assets/sphinx-conf.py, plugins/scientific-python-development/skills/python-packaging/references, plugins/scientific-python-development/skills/python-packaging/scripts, plugins/scientific-python-development/skills/code-quality-tools, plugins/scientific-python-development/skills/scientific-documentation, plugins/scientific-python-development/skills/pixi-package-manager` | commit `e1084bba4ef1`, taken 2026-11-22 | BSD-3-Clause; Copyright (c) 2026 University of Washington, eScience Institute, Scientific Software Engineering Center | UW-SSEC, University of Washington; people: Don Setiawan, Niki Burggraf, Cordero Core, Carlos Garcia Jurado Suarez, Anant Mittal, Anshul Tambay, Vraj Rajpura, Yongsin Park, Kshitij Dani, Praniket Walavalkar, Ishika Johari, David Beck, Vani Mandava, Richard, Monica, carlosgjs | code, text, data: plugins/scientific-python-development/skills/python-testing, plugins/scientific-python-development/skills/python-packaging/SKILL.md, plugins/scientific-python-development/skills/python-packaging/assets/github-actions-publish.yml, plugins/scientific-python-development/skills/python-packaging/assets/pyproject-full-featured.toml, plugins/scientific-python-development/skills/python-packaging/assets/pyproject-minimal.toml, plugins/scientific-python-development/skills/python-packaging/assets/readme-template.md, plugins/scientific-python-development/skills/python-packaging/assets/sphinx-conf.py, plugins/scientific-python-development/skills/python-packaging/references, plugins/scientific-python-development/skills/python-packaging/scripts, plugins/scientific-python-development/skills/code-quality-tools, plugins/scientific-python-development/skills/scientific-documentation, plugins/scientific-python-development/skills/pixi-package-manager at e1084bb, as this item's pixi-package-manager/SKILL.md, pixi-package-manager/assets/github-actions-pixi.yml, pixi-package-manager/assets/pyproject-multi-env.toml and 42 more files | `pixi-package-manager/SKILL.md`, `pixi-package-manager/assets/github-actions-pixi.yml`, `pixi-package-manager/assets/pyproject-multi-env.toml`, `pixi-package-manager/assets/pyproject-pixi-example.toml`, `pixi-package-manager/references/best-practices.md`, `pixi-package-manager/references/common-issues.md`, `pixi-package-manager/references/manifest-and-tooling.md`, `pixi-package-manager/references/patterns.md`, `python-code-quality-tools/SKILL.md`, `python-code-quality-tools/assets/pre-commit-config.yaml`, `python-code-quality-tools/assets/pyproject-ruff-mypy.toml`, `python-code-quality-tools/references/common-issues.md`, `python-code-quality-tools/references/configuration-patterns.md`, `python-code-quality-tools/references/type-hints.md`, `python-packaging/SKILL.md`, `python-packaging/assets/github-actions-publish.yml`, `python-packaging/assets/pyproject-full-featured.toml`, `python-packaging/assets/pyproject-minimal.toml`, `python-packaging/assets/readme-template.md`, `python-packaging/assets/sphinx-conf.py`, `python-packaging/references/common-issues.md`, `python-packaging/references/docstrings.md`, `python-packaging/references/metadata.md`, `python-packaging/references/patterns.md`, `python-packaging/scripts/cli-example.py`, `python-scientific-documentation/SKILL.md`, `python-scientific-documentation/assets/index-template.md`, `python-scientific-documentation/assets/mkdocs-scientific.yml`, `python-scientific-documentation/assets/noxfile-docs.py`, `python-scientific-documentation/assets/readthedocs.yaml`, `python-scientific-documentation/assets/sphinx-conf-scientific.py`, `python-scientific-documentation/references/accessible-documentation.md`, `python-scientific-documentation/references/common-issues.md`, `python-scientific-documentation/references/diataxis-framework.md`, `python-scientific-documentation/references/docstring-examples.md`, `python-scientific-documentation/references/notebook-integration.md`, `python-scientific-documentation/references/sphinx-extensions.md`, `python-scientific-documentation/scripts/generate-api-docs.py`, `python-testing/SKILL.md`, `python-testing/assets/conftest-example.py`, `python-testing/assets/github-actions-tests.yml`, `python-testing/assets/pyproject-pytest.toml`, `python-testing/references/common-pitfalls.md`, `python-testing/references/scientific-patterns.md`, `python-testing/references/test-patterns.md` |  |

How each source asks to be cited:

- [savvy](https://github.com/uw-ssec/savvy): Don Setiawan, Niki Burggraf, Cordero Core, Carlos Garcia Jurado Suarez, Anant Mittal, Anshul Tambay, Vraj Rajpura, Yongsin Park, Kshitij Dani, Praniket Walavalkar, Ishika Johari, David Beck and Vani Mandava. savvy.

Changes for Biorouter: uw-ssec/savvy: frontmatter rewritten for Biorouter; two components renamed with a python- prefix and cross-references updated; Sphinx templates and the full documentation example omit Napoleon where numpydoc is enabled; the Python packaging sample pins its GitHub Actions to full commit SHAs. Maintenance edits of 2026-12-01, written by the Baranzini Lab: every template uses one Python floor (3.12: requires-python, classifiers, ruff target-version, mypy python_version, CI matrices, docs builds, pixi manifests) with NumPy and SciPy floors that go with it (numpy 2.2, scipy 1.15, and matching pandas, matplotlib, xarray, scikit-learn and astropy floors) and a note that SPEC 0 sets them; the License classifier is removed where a license expression is used; the publish workflow builds with uv build, checks with twine, publishes from a separate job holding the only id-token permission, and pins every action to a verified full commit SHA; uv build and uv publish are added beside the python -m build and twine commands; pre-commit hook revisions are refreshed with an instruction to run pre-commit autoupdate; the remaining mutable action tags in the code-quality and notebook references are pinned; the Sphinx quick-start snippet no longer enables napoleon beside numpydoc.

## Written for Biorouter

### pixi-package-manager (`pixi-package-manager`)

From savvy by UW-SSEC, University of Washington (BSD-3-Clause), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: BSD-3-Clause. Status: active. Source path: `uw-ssec/savvy:plugins/scientific-python-development/skills/pixi-package-manager`.

Sources: [savvy](https://github.com/uw-ssec/savvy).

### python-code-quality-tools (`python-code-quality-tools`)

From savvy by UW-SSEC, University of Washington (BSD-3-Clause), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: BSD-3-Clause. Status: active. Source path: `uw-ssec/savvy:plugins/scientific-python-development/skills/code-quality-tools`.

Sources: [savvy](https://github.com/uw-ssec/savvy).

### python-packaging (`python-packaging`)

From savvy by UW-SSEC, University of Washington (BSD-3-Clause), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: BSD-3-Clause. Status: active. Source path: `uw-ssec/savvy:plugins/scientific-python-development/skills/python-packaging`.

Sources: [savvy](https://github.com/uw-ssec/savvy).

### python-scientific-documentation (`python-scientific-documentation`)

From savvy by UW-SSEC, University of Washington (BSD-3-Clause), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: BSD-3-Clause. Status: active. Source path: `uw-ssec/savvy:plugins/scientific-python-development/skills/scientific-documentation`.

Sources: [savvy](https://github.com/uw-ssec/savvy).

### python-testing (`python-testing`)

From savvy by UW-SSEC, University of Washington (BSD-3-Clause), packaged for Biorouter by the Baranzini Lab.

The sources below, kept largely as published and packaged for Biorouter. Their licences and copyright lines ship with it.

Licence: BSD-3-Clause. Status: active. Source path: `uw-ssec/savvy:plugins/scientific-python-development/skills/python-testing`.

Sources: [savvy](https://github.com/uw-ssec/savvy).

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: packaged it for Biorouter

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND BSD-3-Clause.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.

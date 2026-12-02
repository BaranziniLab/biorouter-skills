# Workflow recipes for research code

Every recipe is in `assets/` with its actions pinned to commit SHAs resolved on 2026-12-02. Re-resolve before use (`hardened-workflows.md`) and run `scripts/workflow_audit.py` on the result. Copy the file to `.github/workflows/`, then change only the lines named below.

## Python with pytest and uv: `assets/pytest.yml`

- `uv sync --locked` installs exactly `uv.lock` and fails when it is stale.
- Change the `python-version` matrix to the versions the project supports (`requires-python` in `pyproject.toml`).
- Change `uv run pytest -ra` for the project's test command. For a project with optional groups, add `--group <name>`.
- The `version:` input pins the uv release. Raise it on purpose, with the lockfile check.
- A pixi project replaces the uv steps with `prefix-dev/setup-pixi` (pin it by SHA, `locked: true`) and `pixi run test`.

## R package with R CMD check: `assets/r-cmd-check.yml`

- `setup-r` installs R; `use-public-rspm: true` uses Posit's binary package repository so checks do not compile every dependency.
- `setup-r-dependencies` reads `DESCRIPTION`, installs the dependencies with pak and caches them. `needs: check` adds the `Config/Needs/check` field to what it installs.
- `check-r-package` runs `R CMD check`; `error-on: '"warning"'` fails the job on a warning, as CRAN expects; `upload-snapshots` keeps `testthat` snapshot changes as an artifact.
- Add `r: devel` to the matrix only if the package must pass on R-devel, and mark that entry allowed to fail.
- A system library a package needs (for example GDAL for sf) is installed with a step before `setup-r-dependencies`; `setup-r-dependencies` can often discover it.

For an analysis project that uses `renv.lock` rather than `DESCRIPTION`, replace the dependency step with `r-lib/actions/setup-renv@<same SHA>`, which restores from the lockfile and caches the library, and replace the check step with the project's script (`Rscript analysis/run.R`) plus a smoke test with a known answer.

## Julia: `assets/julia-test.yml`

- `setup-julia` with `version: lts` and `1` tests the long-term-support release and the current release.
- `julia-buildpkg` instantiates the project and builds it; with a committed `Manifest.toml` it uses exactly that manifest.
- `julia-runtest` runs `Pkg.test()`. Add a step for coverage upload only if the project uses a coverage service, and give that job only the permissions the uploader needs.

## Release to PyPI: `assets/release-pypi.yml`

See `hardened-workflows.md`, "Build, then publish". The workflow tests, builds with `uv build` and publishes by trusted publishing from a separate gated job. Run it first against TestPyPI or with the publish step removed.

## An image built, scanned and tested in CI

For a project that ships a container (`research-containers`):

1. Job `build`: checkout, `docker build` from the lockfile with `--pull`, then run the smoke test in the built image.
2. Scan with `trivy image --severity HIGH,CRITICAL --exit-code 1` (installed from a pinned release, verified by checksum).
3. Only on a tag: publish to the registry with the workflow's own `GITHUB_TOKEN` (`packages: write` in that job only), tag with the version, and record the digest in the release notes.
4. Never build images from a checkout that holds data or credentials, and never push an image built next to them.

## Schedules and caches

- A scheduled workflow runs on the default branch only; give it `contents: read` and a timeout.
- A cache is restored by later runs. Never cache anything that holds a credential, never let a job that holds a credential restore a cache that an untrusted pull request run may have written, and key caches on the lockfile hash.

## Checklist before merging a workflow change

1. `scripts/workflow_audit.py` reports no FAIL.
2. `zizmor --pedantic` is clean, when installed.
3. The workflow ran once on a branch and its logs were read.
4. The repository settings that no file shows were checked: default token permission, fork pull request settings, environment reviewers, branch protection, the trusted publisher entry.

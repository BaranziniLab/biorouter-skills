# Dependency security for research repositories

**Core principle.** A clean vulnerability scan says nothing about a version published hours ago: no advisory exists yet. Recent major incidents were maintainer account takeovers and hijacked release tags, not look-alike package names.

## Rules

1. **Lockfile only.** Commit the lockfile. CI's install command must fail on a stale lockfile. No `*` or `latest` in a manifest.
2. **Install scripts off.** Never drop `--ignore-scripts` for convenience, even once. Rebuild only the package that needs a step: `npm ci --ignore-scripts`, then `npm rebuild <package>`. Note that with `ignore-scripts=true` in `.npmrc`, `npm rebuild <package>` runs nothing unless you add `--ignore-scripts=false` to that command.
3. **Seven-day cooldown.** A version published in the last seven days does not merge. Cooldown settings filter what a resolver picks, not what is already locked, so age-check every version a lockfile diff adds:
   - npm: `npm view <package> time`
   - PyPI: `https://pypi.org/pypi/<package>/<version>/json`, field `upload_time_iso_8601`
   - conda: the channel's package page or `pixi search <package>==<version>`
   - CRAN and Bioconductor: the package's archive listing and its NEWS file
   A security fix may jump the queue: read the advisory, the diff and the publisher first.
4. **Check the publisher.** Compare with earlier releases (`npm view <package>@<version> _npmUser`, the PyPI release history, the maintainer list). Run `npm audit signatures` where it applies. A first-time publisher on an established package suggests an account takeover: hold the version. Read the diff between the old and new release (`npm diff --diff=<package>@<old> --diff=<package>@<new>`, or `pip download` both and compare).
5. **New package, new decision.** Name, owner, age, download history and repository link are checked before it is added. `python-scripting` and `r-scripting` carry the package-name check for Python and R.
6. **Findings are written as:** class, `<package>@<version>`, advisory or campaign if any, whether it runs at install time, the fix.

## Install commands that respect the lock

| Tool | CI install | Resolver cooldown (confirm in the tool's current documentation) |
|---|---|---|
| npm | `npm ci --ignore-scripts` | `min-release-age` in `.npmrc` on recent npm |
| pnpm | `pnpm install --frozen-lockfile` | `minimumReleaseAge` in `pnpm-workspace.yaml` |
| uv | `uv sync --locked` | `exclude-newer` with a relative age under `[tool.uv]` in recent uv |
| pip | `pip install --require-hashes -r requirements.txt` | an upload-date filter in recent pip |
| pixi | `pixi install --locked` | `exclude-newer` in the workspace table on recent pixi |
| conda-lock | `conda-lock lock --check-input-hash`, then `conda-lock install` | none |
| renv | `renv::restore()` from a dated Posit Package Manager snapshot | the snapshot date is the cooldown |
| Julia | `Pkg.instantiate()` from the committed Manifest | the Manifest is the lock; update on purpose |

The cooldown column was current when this guide was written (December 2026) and tool versions move: look the setting up before writing it into a project. Dependabot has a `cooldown:` block with `default-days`; Renovate has `minimumReleaseAge`. Neither should delay a security update.

`uv sync --frozen` and `pixi install --frozen` install from the lock without checking that it matches the manifest, so a stale lock passes; use `--locked`.

## Python quirks

- `.pth` files in a site directory run `import` lines at every interpreter start, without importing the package, so a wheel can carry code that runs whenever Python starts. Legacy source distributions run `setup.py` at install, and a custom build backend runs at build time; wheels skip both. Prefer wheels in CI and lockfiles (`--only-binary :all:`), and audit any package that has none for your platform before building it.
- A wheel can imitate a known startup file name. Look at who owns each startup file (the package's `RECORD`) and read any `.pth` file that contains an `import` line. A file you do not recognise in a fresh environment is a reason to throw the environment away, not to start its interpreter.
- `sitecustomize.py` and `usercustomize.py` also run at start-up; find them with `find <site-dir> -name '*customize.py'`.
- Publish from CI with trusted publishing and a gated environment (`hardened-workflows.md`).

## Conda and pixi quirks

- Channels: `conda-forge` (and `bioconda`), `channel_priority: strict`, no `defaults`. A name that exists on a lower channel must never fill a request that a higher channel could.
- Most conda packages are not signed. The trust chain is HTTPS to the channel, the channel's review process, and the checksums in its index. Say so; a lockfile and an SBOM of the installed environment (`syft <env path>`) are the available mitigations.
- `pixi run` and `conda run` execute the command with the same access as the shell. Treat them like `bash -c` in CI.
- In scripts and CI, `--no-deps`, `--no-pin` and `--force-reinstall` on a conda, mamba or micromamba install bypass the solver: each is a finding. A search such as `grep -rnE '(conda|mamba|micromamba) (install|update|create) .*(--no-deps|--no-pin|--force-reinstall)' .github/workflows Makefile *.sh` finds them.

## R and Julia

- CRAN packages go through checks before publication, and a dated Posit Package Manager snapshot makes a restore repeatable. GitHub-sourced R packages are pinned by commit, never by branch. Bioconductor release follows the R version.
- Julia packages come from the General registry through registered releases; the Manifest records exact versions. Update on purpose in its own commit.

## Red flags

- bypassing `--ignore-scripts` for a build;
- a version younger than seven days, or from a first-time publisher;
- a lockfile diff that adds a package nobody asked for;
- `pip install` of an unpinned name in a workflow or a Dockerfile.

For any of these: keep the control, hold the version, and write the finding down.

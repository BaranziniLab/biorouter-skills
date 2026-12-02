# R environments with renv and Posit Package Manager

## The renv routine

```r
renv::init()       # once per project: private library, renv.lock, .Rprofile hook
renv::snapshot()   # after adding or updating packages: record what the code uses
renv::status()     # does the library, the lockfile and the code agree?
renv::restore()    # on another computer or in CI: install what the lockfile says
```

- Commit `renv.lock`, `renv/activate.R`, `renv/settings.json` and `.Rprofile`. Do not commit `renv/library/`.
- `renv::snapshot()` records what the project's code loads. A package used only through a string or a system call is missed; run `renv::status()` and read what it reports before snapshotting.
- The lockfile records the R version, but renv does not install R. Install the recorded version with a version manager (rig on a laptop or a server), a module on the cluster, or a rocker image in a container.
- Packages with system libraries (sf, terra, xml2, curl) need those libraries on the machine. In a container they belong in the Dockerfile; on the cluster they come from modules or from conda-forge's `r-` packages.

## Fix the repository in time

A lockfile pins package versions, but `renv::restore()` still has to download them from a repository. A moving repository URL is the weak point.

Set the repository to a dated Posit Package Manager snapshot before `renv::init()`:

```r
options(repos = c(CRAN = "https://packagemanager.posit.co/cran/2026-11-15"))
```

- The date in the URL fixes the set of CRAN packages visible to the installer. Choose a date at or after the newest package the project needs, and write it in the README.
- On Linux, a binary-package URL form is available (`.../cran/__linux__/<distribution codename>/<date>`), which installs much faster than compiling. Use the form that Posit documents for your distribution.
- renv writes the repository URL into `renv.lock`. When the lockfile still says `https://cloud.r-project.org` or a `latest` URL, the project is locked by version but not fixed in time. `scripts/env_probe.py` flags that.
- Rocker `r-ver` images already point to a dated snapshot of the repository for their R version. Check `getOption("repos")` inside the image rather than assuming.

## Bioconductor

Bioconductor releases are tied to an R version. Set the release explicitly:

```r
renv::init(bioconductor = "3.22")   # use the release that matches the R version in use
```

Pin the release with the project, not with whatever `BiocManager` considers current on the day. Check the release table for the R version before choosing the number.

## GitHub and local packages

Prefer a tagged release or a full commit hash (`renv::install("owner/repo@<commit>")`). A branch name is a moving target. renv records the commit; a lockfile entry without one is not reproducible.

## R inside conda or pixi

If the project also needs conda binaries, `r-base` and the `r-` packages from conda-forge can live in the same pixi environment. Then renv is not used for those packages. Pick one owner per package.

## CI and containers

- Container: copy `renv.lock` first, run `renv::restore()` in its own layer, then copy the code, so the package layer caches until the lockfile changes.
- GitHub Actions: `r-lib/actions/setup-r-dependencies` installs from `DESCRIPTION` with pak; for an analysis project with `renv.lock` use `r-lib/actions/setup-renv`. `research-ci` carries the pinned recipes.

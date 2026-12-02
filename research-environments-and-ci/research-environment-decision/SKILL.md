---
name: research-environment-decision
description: "Use when a research project needs its software environment chosen, repaired or explained: uv for pure-PyPI Python, pixi or conda when conda-forge or bioconda binaries are needed, renv with Posit Package Manager snapshots for R, Julia Project and Manifest, cluster modules versus a project environment, and when a container is worth it. Triggers: which environment tool, pin my packages, reproducible environment, renv.lock, uv.lock, pixi.lock, conda environment.yml, Manifest.toml, module load, works on my laptop but not on the cluster."
license: Apache-2.0 AND BSD-3-Clause
user-invocable: true
metadata:
  version: "1.0.0"
  origin: "adapted"
  credit: "Adapted from savvy by UW-SSEC, University of Washington (BSD-3-Clause)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Written for Biorouter. The lockfile-checking rules (--locked against --frozen) and the conda channel rules follow uw-ssec/savvy (plugins/supply-chain-security, commit dcfafa2439ac), BSD-3-Clause, rewritten in new wording. See LICENSE-UPSTREAM and PROVENANCE.md at the top of this bundle. -->

# Research Environment Decision

Pick one tool per language, record exactly what was installed, and say what the record does not cover. Default mode: direct. Probe the project, recommend one route, and change files only after the person agrees to the tool.

## 1. Probe before advising

Run the read-only probe on the project folder. It never installs, imports or runs project code.

```bash
python3 -I scripts/env_probe.py <project-folder>
```

It lists the environment files it finds (`pyproject.toml`, `uv.lock`, `pixi.toml`, `pixi.lock`, `environment.yml`, `requirements*.txt`, `DESCRIPTION`, `renv.lock`, `Project.toml`, `Manifest.toml`, Dockerfiles and Apptainer definitions) and flags the usual gaps: no lockfile, two tools owning the same dependencies, a moving R repository, the `defaults` conda channel, unpinned requirement lines.

**Keep the tool the project already uses.** Do not migrate a working project to a new tool unless the person asks or the current tool cannot do the job (for example, pip cannot install a conda-only binary).

## 2. Choose the route

| The project needs | Use | Records to commit |
|---|---|---|
| Python packages that all come from PyPI as wheels | `uv` | `pyproject.toml`, `uv.lock`, `.python-version` |
| Python plus compiled tools from conda-forge or bioconda (samtools, GDAL, a CUDA toolkit, R inside the same environment) | `pixi` (or `conda` with a lock) | `pixi.toml` or `pyproject.toml` pixi tables, `pixi.lock` |
| R packages | `renv`, with a dated Posit Package Manager snapshot as the repository | `renv.lock`, `renv/activate.R`, `.Rprofile` |
| Julia packages | the `Project.toml` and `Manifest.toml` pair | both files, with `[compat]` bounds |
| A cluster job on UCSF CoreHPC | cluster modules for the compiler, MPI, CUDA and container runtime; a project environment for everything else | the job script with its `module load` lines |
| An exact operating system, system libraries or GPU stack, or code that other people run on machines you do not control | a container pinned by digest (`research-containers`) | the Dockerfile or `.def` file, the image digest, the lockfile it installs from |

Decide in this order and stop at the first row that fits:

1. Is there a lockfile already? Keep that tool and make sure the lockfile is current.
2. Are non-Python binaries needed? Pixi or conda; otherwise `uv`.
3. Does it run only on one cluster? Use the cluster's modules for system-level software and a project-local environment for packages.
4. Must someone else reproduce it years later on a different machine? Add a container on top of the lockfile. A container does not replace the lockfile: the image must install from it.

Mixed Python and R projects: prefer one pixi environment that holds both, or two separate environments (`uv` for Python, `renv` for R) with the entry script naming both. Do not let `reticulate` or `rpy2` silently create a third environment; set the interpreter path explicitly.

## 3. What "pinned" means for each tool

| Tool | Install exactly what is locked | Fail on a stale lockfile |
|---|---|---|
| uv | `uv sync --locked` | `uv lock --check` |
| pixi | `pixi install --locked` | the same flag aborts when `pixi.lock` is out of date |
| conda | `conda-lock install` from a `conda-lock.yml` | `conda-lock lock --check-input-hash` |
| renv | `renv::restore()` | `renv::status()` |
| Julia | `Pkg.instantiate()` with the committed Manifest | `Pkg.status()` and a clean `git diff` after `Pkg.resolve()` |

`uv sync --frozen` and `pixi install --frozen` install from the lockfile without checking it against the manifest, so a stale lock passes silently. Use `--locked` in scripts and CI.

## 4. Rules that apply to every tool

- Install packages into the project's own environment. Never install into the system Python, a shared conda base or a shared R library.
- Treat each install as running third-party code. Name the package and version before installing; `python-scripting` and `r-scripting` carry the package-name check for a package you chose.
- Record the language version and the platform with the lockfile: `.python-version`, the R version in `renv.lock`, the Julia version in the Manifest, and the operating system in the README.
- Keep data out of the environment folder and out of the repository. Environments hold software only.
- Do not use `sudo`, and do not change shell start-up files to activate an environment.
- After a change, rebuild from the lockfile in a clean folder and run the project's smoke test. A lockfile that nobody has restored from is a guess.

## 5. The reproducibility ladder

State which rung the project is on and what the next rung would add.

1. **Declared**: a manifest of what the code needs (`pyproject.toml`, `DESCRIPTION`, `Project.toml`).
2. **Locked**: exact versions with hashes (`uv.lock`, `pixi.lock`, `renv.lock`, `Manifest.toml`).
3. **Dated**: the repository itself is fixed in time (a Posit Package Manager snapshot date, a conda-forge lock with channel URLs).
4. **Contained**: the operating system and system libraries are fixed (a container image referenced by digest).

Rung 4 still depends on the host kernel, the GPU driver and the hardware, and on whatever the container downloads at run time.

## 6. Where to read next

- Python details, GPU wheels and conda channel rules: `references/python.md`
- R, renv and Posit Package Manager snapshots: `references/r.md`
- Julia Project and Manifest: `references/julia.md`
- CoreHPC modules, scratch paths and the build-versus-run split: `references/cluster-and-modules.md`

## 7. Hand-offs

- Python house style, `uv` day to day: `python-scripting`.
- Packaging, testing and the pixi manual: `scientific-python-development` (its `pixi-package-manager` component). This skill decides whether pixi is the right tool; that one drives it.
- R house style and `renv` habits: `r-scripting`. R packages: `r-package-development`.
- Julia code and tests: `julia-development`.
- CoreHPC hosts, partitions, modules and Slurm: `ucsf-hpc`.
- Images, Apptainer and GPU containers: `research-containers`. Continuous integration: `research-ci`.
- Whether a finished package reruns and reproduces its numbers: `replication-package-audit`.

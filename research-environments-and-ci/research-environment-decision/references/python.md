# Python environments

Choose with the table in `SKILL.md`. This page holds the commands and the traps.

## uv for pure-PyPI projects

```bash
uv init                      # a new project: pyproject.toml, .python-version
uv add numpy pandas          # edits pyproject.toml and uv.lock together
uv sync --locked             # install exactly uv.lock; fails if the lock is stale
uv run python analysis.py    # run inside the project environment
uv lock --check              # exit status 1 when pyproject.toml and uv.lock disagree
```

- Commit `pyproject.toml`, `uv.lock` and `.python-version`. Do not commit `.venv/`.
- Put `requires-python` in `pyproject.toml` as a range, and the exact interpreter in `.python-version`.
- A dependency that has no wheel for the platform builds from source on install. Prefer wheels in CI and on clusters: `uv sync --locked --no-build` refuses a source build, which tells you the package needs a compiler or a conda binary.
- Optional groups (`[dependency-groups]`, `[project.optional-dependencies]`) keep test and plot tools out of the analysis environment.

## When PyPI is not enough

Move to pixi or conda when any of these is true:

- the project needs a binary that is not a Python wheel (samtools, bwa, GDAL, HDF5 libraries with a specific build, Quarto, R);
- Python and R must share one environment;
- a CUDA toolkit, MKL or a compiler is part of the environment rather than the host;
- bioconda packages are required.

Pixi gives one lockfile across conda and PyPI packages and is the first choice. `scientific-python-development` (component `pixi-package-manager`) is the manual: manifests, tasks, multi-platform locks and migration from `environment.yml`. Use `conda` or `mamba` when a lab already has `environment.yml` files and a working habit; add `conda-lock` so there is a real lockfile.

## Conda channel rules

- Use `conda-forge`, and `bioconda` when needed, in that order: `channels: [conda-forge, bioconda]`.
- Set `channel_priority: strict` so a package cannot be filled from a lower channel when a higher one has it.
- Leave out the `defaults` channel (add `nodefaults` to an `environment.yml`). It has different governance and, for larger organizations, commercial licence terms. Pixi has no `defaults` alias: the name resolves to a channel that does not exist.
- Most conda packages carry no signature. Trust comes from the channel, so say so in a methods or security note rather than implying verification.
- In scripts, treat `--no-deps`, `--no-pin` and `--force-reinstall` on a conda, mamba or micromamba install as findings. They bypass the solver and the lock. (`pip install --no-deps` for the project itself inside a conda environment is a different, ordinary flag.)

## GPU Python

- PyTorch and JAX wheels bring their own CUDA user-space libraries; they need only a compatible NVIDIA driver on the host. Pin the index (for example the `cu126` wheel index) in the lockfile source, not in a shell history.
- A cluster CUDA module can override the wheel's libraries through `LD_LIBRARY_PATH`. When a framework finds the wrong CUDA, look at the module list and that variable first.
- If the project needs the CUDA toolkit itself (compiling extensions), pixi or conda can supply it, or the job can load the cluster's toolkit module. Pick one source and state it.
- Whether a GPU is visible is a runtime fact: check inside the allocation, not on the login node.

## Notebooks

Register the project environment as a kernel from inside the project environment (`uv run python -m ipykernel install --user --name <project>`), and name the kernel after the project. A notebook that runs in a different environment from the lockfile reproduces nothing.

## Reading a failure

| Symptom | Likely cause | Check |
|---|---|---|
| `ModuleNotFoundError` after `uv sync` | script run with a different interpreter | `uv run which python` |
| a build error compiling a wheel | no wheel for this Python or platform | `uv sync --locked --no-build`, then change the Python version or move to pixi |
| the solver reports a conflict | two packages pin incompatible ranges | relax the narrower pin; read the resolver's explanation, do not add `--force` |
| results differ between two machines | different BLAS, thread count or hardware | record `numpy.show_config()` output and set thread variables explicitly |

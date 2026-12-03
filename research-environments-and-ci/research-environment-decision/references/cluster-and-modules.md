# Cluster modules and project environments

On UCSF CoreHPC, `ucsf-hpc` holds the hosts, partitions, storage layout and the verified module list. This page holds the environment rules that sit on top of it.

## The split

| Layer | Owner | Examples |
|---|---|---|
| Compilers, MPI, CUDA and cuDNN, container runtime, the base Python used to create environments | cluster modules | `module load gnu14`, an Apptainer module, a Miniforge module |
| Language packages | the project environment | `uv`, pixi or conda prefix, `renv`, the Julia project |
| The exact operating system image | a container | an `.sif` file built from a definition file |

Do not mix layers for the same thing. A project that loads a Python module and activates a conda environment on top gets whichever `python` comes first on `PATH`, which changes with the order of two commands.

## Rules for job scripts

1. Put every `module load` inside the batch script, after `module purge` when the job needs a known state. A module loaded in an interactive session does not exist for the job.
2. Activate the project environment by explicit path or by `uv run` / `pixi run`, never by relying on a shell start-up file.
3. Print the record at the start of the job: `module list`, the interpreter path and version, and the lockfile checksum. Store it with the results.
4. Keep environments under project or scratch storage, not under a home folder with a small quota. Check the quota rule in `ucsf-hpc` (storage layout).
5. Build on a login node only when the build is small and the site allows it; run large builds, compiles and package installs on a compute allocation. Installs and environment creation count as side effects that need the person's approval; see `ucsf-hpc` (working safely from an agent).
6. Never install into a shared location, and never change a module or the shared module tree.
7. Validate the environment on the node type that will run the job (CPU or GPU) with a short job before a long one. `ucsf-hpc` has a validation recipe.

## Python on the cluster

- Use the cluster's Miniforge module only to create or run an environment; keep the packages in a project prefix: `conda create --prefix <project-or-scratch-path>/envs/<name>`.
- `uv` and pixi work from a user-level install on the login node. Keep their caches (`UV_CACHE_DIR`, pixi's cache setting) on project storage when the home quota is small.
- Wheels that bring their own CUDA runtime need only a compatible driver on the GPU node. If a cluster CUDA module is also loaded, check `LD_LIBRARY_PATH` when a framework finds the wrong library.

## R on the cluster

If no R module is offered, a conda-forge `r-base` environment is an option, with the `r-` packages from conda-forge or an `renv` library built on top. Pin the R version, record the Posit Package Manager snapshot date, and run `renv::restore()` on a compute node, because compiling packages is heavy.

## Containers on the cluster

Docker is generally not offered to users on shared clusters. Use Apptainer: pull or build an `.sif`, bind only the project and scratch folders, and pass `--nv` for NVIDIA GPUs. See the [Apptainer guide](../../research-containers/references/apptainer-hpc.md) for details and a Slurm pattern.

## Data protection

Wynton accepts only data classified P1 or P2 in UCSF's protection levels; CoreHPC rules are in `ucsf-hpc`. An environment folder, an image or a lockfile must never contain patient data, credentials or tokens.

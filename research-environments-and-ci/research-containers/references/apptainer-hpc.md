# Apptainer on a cluster

Apptainer (the continuation of Singularity) runs a container as the calling user, without a root daemon, which is why clusters offer it and not Docker. Starter files: `assets/research.def` and `assets/gpu.def`.

## Commands

```bash
apptainer build analysis.sif analysis.def                 # build; needs root or --fakeroot
apptainer build --fakeroot analysis.sif analysis.def      # when the site enables fakeroot
apptainer pull analysis.sif docker://python:3.12-slim     # convert a Docker image
apptainer inspect analysis.sif                            # labels and the definition
apptainer test analysis.sif                               # runs the %test section
apptainer exec --cleanenv --containall --bind <proj>:/work analysis.sif python /work/run.py
apptainer exec --nv analysis.sif nvidia-smi               # NVIDIA GPUs
apptainer exec --rocm analysis.sif rocm-smi               # AMD GPUs
```

Which module provides `apptainer` on CoreHPC, and whether `--fakeroot` is enabled, are site facts: read them in `ucsf-hpc` and confirm with `module avail apptainer`.

## Where to build

Build on a machine where you have the rights and the network: a workstation, a CI runner or an allocation that allows it. Do not build large images on a login node. Pulling a Docker image into a `.sif` also needs a cache directory with room: set `APPTAINER_CACHEDIR` to project storage when the home quota is small.

## Definition file in short

```
Bootstrap: docker
From: python:3.12-slim@sha256:<digest>

%files
    pyproject.toml /opt/app/pyproject.toml
    uv.lock /opt/app/uv.lock

%post
    apt-get update && apt-get install -y --no-install-recommends <packages> && rm -rf /var/lib/apt/lists/*
    pip install --no-cache-dir uv && cd /opt/app && uv sync --locked --no-install-project

%environment
    export PATH=/opt/app/.venv/bin:$PATH

%runscript
    exec python "$@"

%test
    python -c "import numpy; print(numpy.__version__)"

%labels
    org.opencontainers.image.source <repository URL>
```

- Pin the `From:` image by digest, and the packages by lockfile.
- Put build-only tools in `%post` and remove them in the same section.
- `%test` runs at build time and on `apptainer test`: make it import the packages the analysis needs.

## Binds and the host

Apptainer mounts the home folder, `/tmp` and the working directory by default, and passes the host environment through. That is convenient and leaks the host into the run.

- `--containall` isolates home, `/tmp` and the environment; `--cleanenv` clears the environment; `--no-home` skips the home mount.
- Bind only what the job needs: `--bind /scratch/$USER/project:/work` and, for read-only inputs, `--bind /project/data:/data:ro`.
- With `--cleanenv`, pass what the job needs explicitly: `--env OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK`.
- A path inside the image is read-only at run time. Write results to a bound folder.

## A Slurm job

```bash
#!/bin/bash
#SBATCH --job-name=analysis
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=logs/%x_%j.out

module purge
module load apptainer   # use the module name and version from `module avail apptainer`

IMAGE=/path/to/project/analysis.sif
OUT=/path/to/scratch/results/$SLURM_JOB_ID
mkdir -p "$OUT"

apptainer exec --cleanenv --containall \
    --bind /path/to/project/input:/data:ro --bind "$OUT":/out \
    --env OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK" \
    "$IMAGE" python /opt/app/run.py --input /data --output /out
```

The module line, paths and resources come from `ucsf-hpc`. Add `--nv` for an NVIDIA GPU job. Record `apptainer --version`, the `.sif` checksum (`sha256sum analysis.sif`) and `apptainer inspect` output in the job log.

## MPI

Two models exist. Hybrid: the cluster's MPI launches one container per rank (`srun --mpi=pmix apptainer exec ...`), and the MPI inside the image must be ABI compatible with the host's. Bind: the image has no MPI and binds the host MPI in. Start with one node and two ranks before scaling, and read the cluster's MPI documentation before choosing.

## Gates

1. `apptainer build` finishes; `apptainer inspect` shows the labels.
2. `apptainer test` passes.
3. `apptainer exec ... python -c "import <package>"` works as an ordinary user with `--containall`.
4. GPU jobs: `nvidia-smi` and the framework's device check pass inside a GPU allocation.
5. A two-rank MPI test passes before a large run.
6. One short Slurm job with the final script, before the long one.

## Failures

| Symptom | Check |
|---|---|
| `FATAL: ... fakeroot` | the site does not enable fakeroot; build elsewhere and copy the `.sif` |
| the job sees different packages than the image | the host environment leaked in; add `--cleanenv --containall` |
| `no space left` while pulling | `APPTAINER_CACHEDIR` and `APPTAINER_TMPDIR` are on a small quota |
| GPU not found | missing `--nv`, no GPU in the allocation, or a driver older than the image's CUDA needs |
| permission denied writing | writing inside the image; write to a bound folder |

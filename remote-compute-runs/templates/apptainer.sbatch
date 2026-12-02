#!/bin/bash
# One step run inside an Apptainer image. The image is pulled once, ahead of time, and
# pinned by digest; the job never pulls.
# Before submitting:  mkdir -p slurm_logs
#SBATCH --job-name=<job-name>
#SBATCH --partition=<partition>
#SBATCH --cpus-per-task=<cpus>
#SBATCH --mem=<memory>
#SBATCH --time=<hh:mm:ss>
#SBATCH --output=slurm_logs/%x_%j.out
#SBATCH --error=slurm_logs/%x_%j.err

set -euo pipefail
cd "$SLURM_SUBMIT_DIR"

module load <apptainer-module>   # name from 'module avail apptainer' or 'singularity'

IMAGE="<path to the .sif, pulled earlier>"
# Bind only the folders the job needs. Add --nv for an NVIDIA GPU and --cleanenv so the
# host environment does not leak in.
apptainer exec --cleanenv --bind "$SLURM_SUBMIT_DIR:/work" --pwd /work "$IMAGE" <the command>

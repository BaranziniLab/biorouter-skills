#!/bin/bash
# Array of independent tasks, at most 8 at a time. One row of params.tsv per task.
# Before submitting:  mkdir -p slurm_logs     (Slurm does not create the log folder)
# Fill every <angle bracket> value from the probe results; do not leave a guess in.
#SBATCH --job-name=<job-name>
#SBATCH --partition=<partition>
#SBATCH --array=0-<last-index>%8
#SBATCH --cpus-per-task=<cpus>
#SBATCH --mem=<memory>
#SBATCH --time=<hh:mm:ss>
#SBATCH --output=slurm_logs/%x_%A_%a.out
#SBATCH --error=slurm_logs/%x_%A_%a.err

set -euo pipefail
cd "$SLURM_SUBMIT_DIR"

# Row N+1 of params.tsv belongs to task N. Rows are tab separated: <seed> <input> <setting>
IFS=$'\t' read -r SEED INPUT SETTING < <(sed -n "$((SLURM_ARRAY_TASK_ID + 1))p" params.tsv)

# A task that finished earlier leaves a marker, so a rerun of the whole array skips it.
DONE="results/task_${SLURM_ARRAY_TASK_ID}.done"
if [ -f "$DONE" ]; then echo "task ${SLURM_ARRAY_TASK_ID} already done"; exit 0; fi

mkdir -p results
<the command, using $SEED $INPUT $SETTING>  > "results/task_${SLURM_ARRAY_TASK_ID}.out"
touch "$DONE"

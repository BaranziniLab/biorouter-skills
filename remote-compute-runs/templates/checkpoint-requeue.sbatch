#!/bin/bash
# A job that saves its state when Slurm warns it and resumes when it is requeued.
# Before submitting:  mkdir -p slurm_logs checkpoints
#SBATCH --job-name=<job-name>
#SBATCH --partition=<partition>
#SBATCH --cpus-per-task=<cpus>
#SBATCH --mem=<memory>
#SBATCH --time=<hh:mm:ss>
#SBATCH --requeue
#SBATCH --signal=B:USR1@300
#SBATCH --output=slurm_logs/%x_%j.out
#SBATCH --error=slurm_logs/%x_%j.err

set -euo pipefail
cd "$SLURM_SUBMIT_DIR"

MAX_RESTARTS=3
if [ "${SLURM_RESTART_COUNT:-0}" -gt "$MAX_RESTARTS" ]; then
  echo "restarted more than $MAX_RESTARTS times; stopping instead of looping" >&2
  exit 1
fi

# Slurm sends USR1 300 seconds before the walltime limit (it does not do so for a preemption).
# A preempted job gets SIGTERM when the site's GraceTime starts, so TERM is trapped too; the
# grace period may be short and the site's preempt mode decides whether the job is requeued.
# The trap asks the program to save, then requeues this same job id. The program must write
# checkpoints/latest atomically.
on_warning() {
  echo "warning received; saving"
  kill -USR1 "$PID" 2>/dev/null || true
  wait "$PID" || true
  scontrol requeue "$SLURM_JOB_ID"
  exit 0
}
trap on_warning USR1 TERM

# The program resumes from checkpoints/latest when it exists.
<the command> --resume-from checkpoints/latest &
PID=$!
wait "$PID"

#!/usr/bin/env bash
# Write what the machine is running, so the environment is a recorded fact and not a guess.
# Run it as the first step of the job script, from the job dir:  bash env-manifest.sh > env.txt
# It never stops the job: every probe is allowed to fail. Output order matters to
# record_run.py: header lines first, then the freeze marker, then 'name==version' lines.
{
  echo "Python $(python3 -c 'import platform; print(platform.python_version())' 2>/dev/null || echo unknown)"
  echo "PLATFORM=$(uname -s)-$(uname -m)"
  echo "host: $(hostname 2>/dev/null || echo unknown)"
  echo "kernel: $(uname -r 2>/dev/null || echo unknown)"
  echo "cpus: $(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo unknown)"
  if command -v nvidia-smi >/dev/null 2>&1; then
    echo "gpus: $(nvidia-smi --query-gpu=name,driver_version --format=csv,noheader 2>/dev/null | tr '\n' ';')"
  fi
  if [ -n "${SLURM_JOB_ID:-}" ]; then
    echo "slurm_job: ${SLURM_JOB_ID}"
    echo "modules: $(module list 2>&1 | tr '\n' ' ' | tr -s ' ')"
  fi
  echo '--- pip freeze ---'
  python3 -m pip freeze 2>/dev/null || true
} 2>&1 || true

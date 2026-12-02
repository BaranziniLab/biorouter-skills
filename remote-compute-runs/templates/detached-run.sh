#!/usr/bin/env bash
# Start a script fully detached on a plain server, so it outlives the ssh connection.
#   bash detached-run.sh <job-dir> <script-name>
# The job dir must already hold the script. It writes, inside the job dir:
#   pid        the process id of the wrapper that runs the script
#   pidstart   the start time ps reports for that pid, so a reused pid is not mistaken for the run
#   log        everything the script printed, standard output and error
#   exit_code  the script's exit status, written last and moved into place whole
set -euo pipefail
dir=${1:?job dir}
script=${2:?script name}
case "$script" in */*|-*|"") echo "script name must be a bare file name in the job dir" >&2; exit 2;; esac
cd "$dir"
[ -f "$script" ] || { echo "no $script in $dir" >&2; exit 2; }
[ ! -e pid ] || { echo "this job dir already has a pid file; use a new job dir for a new run" >&2; exit 2; }
# setsid puts the run in its own session so closing the ssh connection cannot reach it; where
# setsid is missing (macOS) nohup alone still survives a closed connection.
if command -v setsid > /dev/null 2>&1; then detach=setsid; else detach=; fi
nohup $detach bash -c 'bash "$1" > log 2>&1; echo $? > exit_code.tmp; mv exit_code.tmp exit_code' _ "$script" < /dev/null > /dev/null 2>&1 &
pid=$!
echo "$pid" > pid
ps -o lstart= -p "$pid" | sed 's/^ *//' > pidstart || true
echo "$pid"

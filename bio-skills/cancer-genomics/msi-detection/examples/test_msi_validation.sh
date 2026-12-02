#!/bin/bash
# Tests that msi_detection.sh refuses a relative OUTPUT_DIR, an unsafe SAMPLE_ID and a bad
# THREADS value with exit 2 before it runs any tool, and writes nothing to the current folder.
# Invented values only; no MSI tools needed. Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0.
# Run: bash /absolute/path/to/test_msi_validation.sh
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
SCRIPT="$HERE/msi_detection.sh"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/msi_test.XXXXXX")"
trap 'rm -rf -- "$WORK"' EXIT
FAILS=0
expect_refusal() {
    local label="$1"; shift
    ( cd "$WORK" && env "$@" bash "$SCRIPT" tumor_only >/dev/null 2>&1 )
    local rc=$?
    if [ "$rc" -ne 2 ]; then echo "FAIL: $label (exit $rc, wanted 2)"; FAILS=$((FAILS+1)); else echo "ok: $label"; fi
}
expect_refusal "relative OUTPUT_DIR" OUTPUT_DIR=out
expect_refusal "dot-relative OUTPUT_DIR" OUTPUT_DIR=./out
expect_refusal "SAMPLE_ID with slash" OUTPUT_DIR="$WORK/o" SAMPLE_ID=../x
expect_refusal "SAMPLE_ID with space" OUTPUT_DIR="$WORK/o" "SAMPLE_ID=a b"
expect_refusal "SAMPLE_ID leading dot" OUTPUT_DIR="$WORK/o" SAMPLE_ID=.hidden
expect_refusal "THREADS zero" OUTPUT_DIR="$WORK/o" THREADS=0
expect_refusal "THREADS word" OUTPUT_DIR="$WORK/o" THREADS=lots
[ ! -e "$WORK/o" ] || { echo "FAIL: output folder made before validation"; FAILS=$((FAILS+1)); }
[ -z "$(ls -A "$WORK")" ] || { echo "FAIL: files written to the current folder: $(ls -A "$WORK")"; FAILS=$((FAILS+1)); }
[ "$FAILS" -eq 0 ] && echo "all passed" || exit 1

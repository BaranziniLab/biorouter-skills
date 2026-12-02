#!/bin/bash
# Tests that prefetch_large.sh refuses bad arguments with exit 2 before it builds any path or
# runs any tool. Invented values only; no network, no SRA tools. Made by the Baranzini Lab
# (Wanjun Gu, UCSF). Apache-2.0.
# Run: bash /absolute/path/to/test_prefetch_validation.sh
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
SCRIPT="$HERE/prefetch_large.sh"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/prefetch_test.XXXXXX")"
trap 'rm -rf -- "$WORK"' EXIT
mkdir "$WORK/keep"
FAILS=0
expect_refusal() {
    local label="$1"; shift
    ( cd "$WORK" && bash "$SCRIPT" "$@" >/dev/null 2>&1 )
    local rc=$?
    if [ "$rc" -ne 2 ]; then echo "FAIL: $label (exit $rc, wanted 2)"; FAILS=$((FAILS+1)); else echo "ok: $label"; fi
}
expect_refusal "empty accession" ""
expect_refusal "dot accession" "."
expect_refusal "dotdot accession" ".."
expect_refusal "slash accession" "../keep"
expect_refusal "wrong prefix" "XRR1234567"
expect_refusal "no digits" "SRR"
expect_refusal "trailing text" "SRR1234567x"
expect_refusal "zero threads" "SRR1234567" "$WORK/out" "0"
expect_refusal "word threads" "SRR1234567" "$WORK/out" "many"
expect_refusal "four digit threads" "SRR1234567" "$WORK/out" "1000"
expect_refusal "bad tenx flag" "SRR1234567" "$WORK/out" "8" "maybe"
[ -d "$WORK/keep" ] || { echo "FAIL: a folder was removed"; FAILS=$((FAILS+1)); }
[ ! -e "$WORK/out" ] || { echo "FAIL: output folder made before validation"; FAILS=$((FAILS+1)); }
[ "$FAILS" -eq 0 ] && echo "all passed" || exit 1

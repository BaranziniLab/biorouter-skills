#!/bin/bash
# Tests that prefetch_large.sh refuses bad arguments with exit 2 before it builds any path or
# runs any tool, and that its cleanup removes only a prefetch cache this run created (never the
# output folder, never a folder that was there before). Invented values only; the SRA tools,
# aws and pigz are replaced by stubs, so there is no network. Made by the Baranzini Lab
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

# Cleanup behaviour, with stub tools that stand in for aws, prefetch, vdb-validate,
# fasterq-dump and pigz.
mkdir "$WORK/bin"
cat > "$WORK/bin/aws" <<'STUB'
#!/bin/bash
exit 1
STUB
cat > "$WORK/bin/prefetch" <<'STUB'
#!/bin/bash
mkdir -p "$1" && echo cache > "$1/$1.sra"
STUB
cat > "$WORK/bin/vdb-validate" <<'STUB'
#!/bin/bash
exit 0
STUB
cat > "$WORK/bin/fasterq-dump" <<'STUB'
#!/bin/bash
out=""; src="$1"; shift
while [ $# -gt 0 ]; do [ "$1" = "-O" ] && out="$2"; shift; done
echo reads > "$out/${src##*/}_1.fastq"
STUB
cat > "$WORK/bin/pigz" <<'STUB'
#!/bin/bash
shift 2
for f in "$@"; do mv "$f" "$f.gz"; done
STUB
chmod +x "$WORK/bin/"*
run_script() { ( cd "$WORK" && PATH="$WORK/bin:$PATH" bash "$SCRIPT" "$@" >/dev/null 2>&1 ); }

run_script SRR1234567 "./SRR1234567"
[ -f "$WORK/SRR1234567/SRR1234567_1.fastq.gz" ] && echo "ok: output folder named for the accession is kept" \
    || { echo "FAIL: output folder named for the accession lost its files"; FAILS=$((FAILS+1)); }
rm -rf "$WORK/SRR1234567"

mkdir "$WORK/SRR1234568" && echo mine > "$WORK/SRR1234568/precious.txt"
run_script SRR1234568 "$WORK/out2"
[ -f "$WORK/SRR1234568/precious.txt" ] && echo "ok: a folder that was there before is kept" \
    || { echo "FAIL: a folder that was there before was removed"; FAILS=$((FAILS+1)); }

run_script SRR1234569 "$WORK/out3"
[ -f "$WORK/out3/SRR1234569_1.fastq.gz" ] && [ ! -e "$WORK/SRR1234569" ] && echo "ok: the cache this run created is removed" \
    || { echo "FAIL: cache cleanup or output wrong"; FAILS=$((FAILS+1)); }

[ "$FAILS" -eq 0 ] && echo "all passed" || exit 1

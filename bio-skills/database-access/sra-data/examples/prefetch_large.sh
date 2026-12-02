#!/bin/bash
# Reference: sra-tools 3.0+, aws-cli 2+ | Verify API if version differs
# Cloud-native SRA pull via AWS STRIDES (zero egress from EC2 in us-east-1) + 10x technical-reads support.

set -euo pipefail

SRR="${1-SRR12345678}"  # an explicitly empty argument is refused below, never defaulted
OUT="${2:-./fastq}"
THREADS="${3:-8}"
TENX="${4:-no}"  # 'yes' to keep technical reads (barcode/UMI/index) for 10x records

# Validate every argument before any path is built from it: the cleanup below runs rm -rf
# on a path made from the accession, so an empty, dotted or slashed value must never get there.
if ! [[ "${SRR}" =~ ^[SED]RR[0-9]{4,}$ ]]; then
    echo "ERROR: '${SRR}' is not a run accession (expected SRR, ERR or DRR followed by digits)" >&2
    exit 2
fi
if ! [[ "${THREADS}" =~ ^[1-9][0-9]{0,2}$ ]]; then
    echo "ERROR: threads must be a positive integer" >&2
    exit 2
fi
if [ "${TENX}" != "yes" ] && [ "${TENX}" != "no" ]; then
    echo "ERROR: fourth argument must be 'yes' or 'no'" >&2
    exit 2
fi

# Note whether a folder named for the accession was already here before this script ran, so
# the cleanup below only ever removes a prefetch cache this run created.
CACHE_PREEXISTED=no
if [ -e "./${SRR}" ] || [ -L "./${SRR}" ]; then
    CACHE_PREEXISTED=yes
fi

mkdir -p "${OUT}"

# Check if STRIDES (AWS Open Data) has the file
echo "=== Check STRIDES availability ==="
if aws s3 ls "s3://sra-pub-run-odp/sra/${SRR}/" --no-sign-request 2>/dev/null | grep -q "${SRR}"; then
    echo "  Available on AWS Open Data; pulling (free within us-east-1)"
    # STRIDES objects are unsuffixed (just SRR12345678); rename on copy.
    aws s3 cp "s3://sra-pub-run-odp/sra/${SRR}/${SRR}" "./${SRR}.sra" --no-sign-request
    SRA_PATH="./${SRR}.sra"
else
    echo "  Not on AWS; falling back to NCBI prefetch"
    prefetch "${SRR}" --max-size 200G -p
    SRA_PATH="${SRR}"
fi

echo
echo "=== Validate ==="
vdb-validate "${SRA_PATH}" || { echo "VALIDATION FAILED"; exit 1; }

echo
echo "=== fasterq-dump ==="
TECH_FLAG="--skip-technical"
if [ "${TENX}" = "yes" ]; then
    TECH_FLAG="--include-technical"
    echo "  10x mode: keeping technical reads (R1=barcode+UMI, R2=cDNA, I1=index for 10x v3)"
fi

fasterq-dump "${SRA_PATH}" \
    -O "${OUT}" \
    -e "${THREADS}" \
    -p \
    --split-files \
    ${TECH_FLAG}

echo
echo "=== Compress (fasterq-dump does NOT compress) ==="
pigz -p "${THREADS}" "${OUT}/${SRR}"_*.fastq

echo
echo "=== Cleanup ==="
# The accession was validated above, so these paths are a plain run name and nothing else.
rm -f -- "./${SRR}.sra"
# Remove the prefetch cache folder only when this run created it and the output folder is not
# that folder or inside it; otherwise the compressed FASTQ files would be deleted with it.
OUT_ABS="$(cd -P -- "${OUT}" && pwd -P)"
CACHE_ABS="$(pwd -P)/${SRR}"
if [ -d "./${SRR}" ] && [ ! -L "./${SRR}" ]; then
    if [ "${CACHE_PREEXISTED}" = "yes" ]; then
        echo "  Keeping ./${SRR}: it existed before this run"
    elif [ "${OUT_ABS}" = "${CACHE_ABS}" ] || [[ "${OUT_ABS}" == "${CACHE_ABS}/"* ]]; then
        echo "  Keeping ./${SRR}: it is the output folder"
    else
        rm -rf -- "./${SRR}"  # SRA cache directory created by prefetch in this run
    fi
fi

echo
echo "Files:"
ls -lh "${OUT}/${SRR}"_*.fastq.gz

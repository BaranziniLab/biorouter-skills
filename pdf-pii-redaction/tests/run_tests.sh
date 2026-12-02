#!/bin/sh
# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Runs the tests of pdf-pii-redaction on invented PDFs, under an operating-system
# sandbox with networking denied, in a throwaway runtime that never touches the
# person's own. Needs, offline:
#
#   PDF_PII_TEST_PYTHON         a Python 3.10 or later to build the runtime's environment
#   PDF_PII_TEST_SITE_PACKAGES  a site-packages folder where pypdfium2 at the version
#                               requirements.lock pins is already installed
#   Tesseract at a fixed place, with the pinned eng.traineddata beside it
#
#   PDF_PII_TEST_PYTHON=/opt/homebrew/bin/python3.14 \
#   PDF_PII_TEST_SITE_PACKAGES=/opt/homebrew/lib/python3.14/site-packages sh tests/run_tests.sh
set -eu

here=$(cd "$(dirname "$0")" && pwd)
: "${PDF_PII_TEST_PYTHON:?set PDF_PII_TEST_PYTHON}"
: "${PDF_PII_TEST_SITE_PACKAGES:?set PDF_PII_TEST_SITE_PACKAGES}"

tmp=$(mktemp -d "${TMPDIR:-/tmp}/pdf-pii-redaction-tests.XXXXXX")
trap 'rm -rf "$tmp"' EXIT INT TERM
BIOROUTER_PATH_ROOT="$tmp/root"
export BIOROUTER_PATH_ROOT

py=$("$PDF_PII_TEST_PYTHON" -I "$here/build_test_runtime.py" "$PDF_PII_TEST_PYTHON" "$PDF_PII_TEST_SITE_PACKAGES")
"$PDF_PII_TEST_PYTHON" -I "$here/../scripts/setup_runtime.py" pin-tesseract --yes >/dev/null

PDF_PII_TEST_SANDBOXED=1
export PDF_PII_TEST_SANDBOXED
status=0
case "$(uname -s)" in
  Darwin)
    /usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' "$py" -I "$here/test_pdf_pii_redaction.py" || status=$? ;;
  Linux)
    unshare --net --map-root-user "$py" -I "$here/test_pdf_pii_redaction.py" || status=$? ;;
  *)
    echo "run_tests.sh: no network-denying sandbox on this system" >&2
    status=2 ;;
esac
exit "$status"

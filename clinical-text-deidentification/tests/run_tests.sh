#!/bin/sh
# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Runs the tests of clinical-text-deidentification on invented text only, with the
# whole test process under an operating-system sandbox that denies networking.
# Needs Python 3.10 or later (CTD_TEST_PYTHON, default python3). Standard library only.
#
#   sh tests/run_tests.sh
set -eu

here=$(cd "$(dirname "$0")" && pwd)
py=${CTD_TEST_PYTHON:-python3}
CTD_TEST_SANDBOXED=1
export CTD_TEST_SANDBOXED

status=0
case "$(uname -s)" in
  Darwin)
    /usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' "$py" -I "$here/test_clinical_text_deidentification.py" -v || status=$? ;;
  Linux)
    unshare --net --map-root-user "$py" -I "$here/test_clinical_text_deidentification.py" -v || status=$? ;;
  *)
    echo "run_tests.sh: no network-denying sandbox on this system" >&2
    status=2 ;;
esac
exit "$status"

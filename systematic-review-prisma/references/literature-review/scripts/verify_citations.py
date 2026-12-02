#!/usr/bin/env python3
"""Retired in systematic-review-prisma 1.1.3. This stub prints the replacement and exits 2.

It will be removed in the next release after this one. The skill id and its other scripts are
unchanged.
"""

import sys

MESSAGE = """verify_citations.py was retired. It only checked that a DOI was registered.

Use claim-evidence-integrity's verifier for a whole reference list. It resolves each identifier
in a registry, compares the record with the entry and reads retraction and correction notices.
Run it after approval to send the public DOIs (CEI_DIR is the claim-evidence-integrity skill
directory):

  python3 "$CEI_DIR/scripts/verify_refs.py" review.md --project-root . --ids-only

Nothing was checked by this command."""


def main() -> int:
    print(MESSAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

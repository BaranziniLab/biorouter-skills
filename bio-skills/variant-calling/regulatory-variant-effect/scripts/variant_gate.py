#!/usr/bin/env python3
"""Check variants and the chat's standing before any regulatory variant-effect request, and print the request plan. Sends nothing.

Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0. Standard library only.
This script never contacts a service and never reads or prints the API key. It only says whether the plan may go ahead:
the variants must be public ones the person names as public, the chat must be a public-tier chat, and the key must be
present in the environment (stored in Biorouter's secret store, exported for this run) without its value being shown.
"""
import argparse
import json
import os
import re
import sys

CHROMS = {"chr%s" % c for c in list(map(str, range(1, 23))) + ["X", "Y", "M"]}
BASE = re.compile(r"^[ACGT]+$")
SPEC = re.compile(r"^(chr[0-9XYM]{1,2}):([0-9]{1,9}):([ACGT]+)>([ACGT]+)$")
LENGTHS = {"2KB": 2048, "16KB": 16384, "128KB": 131072, "512KB": 524288, "1MB": 1048576}
MAX_VARIANTS = 25
MAX_ALLELE = 50


class Refused(Exception):
    pass


def parse_variants(specs):
    out = []
    for spec in specs:
        match = SPEC.match(spec.strip())
        if not match:
            raise Refused("variant %r must look like chr22:36201698:A>C (hg38, one-based, as in a VCF)" % spec)
        chrom, pos, ref, alt = match.group(1), int(match.group(2)), match.group(3), match.group(4)
        if chrom not in CHROMS or pos < 1 or len(ref) > MAX_ALLELE or len(alt) > MAX_ALLELE or ref == alt:
            raise Refused("variant %r is outside the accepted range" % spec)
        out.append({"chrom": chrom, "pos": pos, "ref": ref, "alt": alt, "id": "%s:%d:%s>%s" % (chrom, pos, ref, alt)})
    if not out:
        raise Refused("no variants given")
    if len(out) > MAX_VARIANTS:
        raise Refused("%d variants; the cap is %d per plan" % (len(out), MAX_VARIANTS))
    if len({v["id"] for v in out}) != len(out):
        raise Refused("a variant is listed twice")
    return out


def plan(args):
    if not args.public_variants:
        raise Refused("--public-variants is required: say that every variant is a published or catalogued one, not from a person's or a cohort's data")
    if not args.public_tier_chat:
        raise Refused("--public-tier-chat is required: this service may only be used from a chat that is classified Public; a Private chat cannot use it and its tier cannot be lowered")
    if args.length not in LENGTHS:
        raise Refused("--length must be one of %s" % sorted(LENGTHS))
    variants = parse_variants(args.variant)
    key_present = bool(os.environ.get("ALPHAGENOME_API_KEY", "").strip())
    if not key_present:
        raise Refused("ALPHAGENOME_API_KEY is not set in the environment; store the key in Biorouter's secret store and export it for this run, never in a file the chat can read or in a command")
    return {"assembly": "hg38", "interval_bases": LENGTHS[args.length], "variants": variants, "key_in_environment": True,
            "terms": "non-commercial use only; the variants are sent to the service operator; read the current terms before a run",
            "next": "run the official client with the planned interval and the recommended scorers, and report raw and quantile scores with the tissue (ontology term) named"}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--variant", action="append", required=True, help="chrN:POS:REF>ALT on hg38, one-based; repeatable")
    parser.add_argument("--length", default="1MB", help="prediction window: 2KB, 16KB, 128KB, 512KB or 1MB")
    parser.add_argument("--public-variants", action="store_true")
    parser.add_argument("--public-tier-chat", action="store_true")
    args = parser.parse_args()
    try:
        result = plan(args)
    except Refused as error:
        sys.stderr.write("refused: %s\n" % error)
        return 2
    sys.stdout.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

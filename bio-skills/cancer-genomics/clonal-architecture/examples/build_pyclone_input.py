#!/usr/bin/env python3
"""Build a PyClone-VI input table from plain mutation, segment and purity files.

    python3 build_pyclone_input.py --mutations muts.tsv --segments segs.tsv --purity purity.tsv \
        --out pyclone_input.tsv [--ccf ccf_check.tsv]

muts.tsv:    sample_id, mutation_id, chrom, pos, ref_counts, alt_counts
segs.tsv:    sample_id, chrom, start, end, major_cn, minor_cn   (1-based, inclusive)
purity.tsv:  sample_id, purity                                   (0 to 1)

Mutations on X, Y or the mitochondrial genome, or inside no segment, are left out and counted on
standard error. The optional --ccf file holds a first-pass cancer cell fraction per mutation, with the
multiplicity chosen as the whole number nearest the value the VAF implies, kept between 1 and the major
copy number. Use it to look for impossible values, not as a result. Output files must not exist already.
"""
import argparse
import csv
import sys
from collections import Counter

SKIP_CHROMS = {"X", "Y", "M", "MT"}


def read_tsv(path, required):
    with open(path, newline="") as handle:
        reader = csv.DictReader((line for line in handle if line.strip() and not line.startswith("#")), delimiter="\t")
        missing = [c for c in required if c not in (reader.fieldnames or [])]
        if missing:
            sys.exit(f"{path}: missing columns {', '.join(missing)}")
        return list(reader)


def norm_chrom(c):
    c = str(c)
    return c[3:] if c.lower().startswith("chr") else c


def find_segment(segments, sample, chrom, pos):
    for s in segments.get((sample, chrom), []):
        if s[0] <= pos <= s[1]:
            return s
    return None


def first_pass_ccf(alt, ref, major, minor, purity):
    depth = alt + ref
    if depth == 0 or purity <= 0:
        return None, None, None
    vaf = alt / depth
    total = major + minor
    scale = purity * total + (1 - purity) * 2
    implied = vaf * scale / purity
    mult = min(max(1, round(implied)), max(1, major))
    return vaf, mult, vaf * scale / (purity * mult)


def build(mutations, segments_rows, purity_rows):
    purity = {r["sample_id"]: float(r["purity"]) for r in purity_rows}
    segments = {}
    for r in segments_rows:
        key = (r["sample_id"], norm_chrom(r["chrom"]))
        segments.setdefault(key, []).append((int(r["start"]), int(r["end"]), int(r["major_cn"]), int(r["minor_cn"])))
    out, ccf, skipped = [], [], Counter()
    for m in mutations:
        sample, chrom = m["sample_id"], norm_chrom(m["chrom"])
        if sample not in purity:
            skipped["sample without a purity"] += 1
            continue
        if chrom.upper() in SKIP_CHROMS:
            skipped["sex or mitochondrial chromosome"] += 1
            continue
        seg = find_segment(segments, sample, chrom, int(m["pos"]))
        if seg is None:
            skipped["no copy-number segment"] += 1
            continue
        if seg[2] + seg[3] == 0:
            skipped["homozygous deletion segment"] += 1
            continue
        ref, alt = int(m["ref_counts"]), int(m["alt_counts"])
        out.append([m["mutation_id"], sample, ref, alt, seg[2], seg[3], 2, purity[sample]])
        vaf, mult, value = first_pass_ccf(alt, ref, seg[2], seg[3], purity[sample])
        ccf.append([m["mutation_id"], sample, "" if vaf is None else f"{vaf:.4f}", seg[2], seg[3], mult or "",
                    "" if value is None else f"{value:.3f}",
                    "above 1.25: check copy number and multiplicity" if value is not None and value > 1.25 else ""])
    return out, ccf, skipped


def write_new(path, header, rows):
    try:
        handle = open(path, "x", newline="")
    except FileExistsError:
        sys.exit(f"{path} exists; write to a new file")
    with handle:
        writer = csv.writer(handle, delimiter="\t")
        writer.writerow(header)
        writer.writerows(rows)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--mutations", required=True)
    p.add_argument("--segments", required=True)
    p.add_argument("--purity", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--ccf")
    args = p.parse_args(argv)
    muts = read_tsv(args.mutations, ["sample_id", "mutation_id", "chrom", "pos", "ref_counts", "alt_counts"])
    segs = read_tsv(args.segments, ["sample_id", "chrom", "start", "end", "major_cn", "minor_cn"])
    pur = read_tsv(args.purity, ["sample_id", "purity"])
    out, ccf, skipped = build(muts, segs, pur)
    write_new(args.out, ["mutation_id", "sample_id", "ref_counts", "alt_counts", "major_cn", "minor_cn", "normal_cn",
                         "tumour_content"], out)
    if args.ccf:
        write_new(args.ccf, ["mutation_id", "sample_id", "vaf", "major_cn", "minor_cn", "multiplicity", "ccf", "note"], ccf)
    for reason, n in sorted(skipped.items()):
        print(f"left out {n} row(s): {reason}", file=sys.stderr)
    print(f"{len(out)} row(s) written", file=sys.stderr)


if __name__ == "__main__":
    main()

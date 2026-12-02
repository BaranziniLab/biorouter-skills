#!/usr/bin/env python3
"""Turn a MAF-style table into dNdScv input and a per-sample count table.

    python3 maf_to_dndscv_input.py --maf mutations.maf.tsv --out dndscv_input.tsv \
        --counts per_sample_counts.tsv --max-per-sample 3000

Reads plain text. Column names follow the MAF convention (Tumor_Sample_Barcode, Chromosome,
Start_Position, Reference_Allele, Tumor_Seq_Allele2, Variant_Type); lines starting with "#" are skipped.
Samples with more mutations than --max-per-sample are left out and listed in the counts table, so the
choice stays visible. Output files must not exist already.
"""
import argparse
import csv
import sys
from collections import Counter

REQUIRED = ["Tumor_Sample_Barcode", "Chromosome", "Start_Position", "Reference_Allele", "Tumor_Seq_Allele2"]
BASES = set("ACGT")


def read_rows(path):
    with open(path, newline="") as handle:
        lines = [line for line in handle if line.strip() and not line.startswith("#")]
    reader = csv.DictReader(lines, delimiter="\t")
    missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
    if missing:
        sys.exit("missing columns: " + ", ".join(missing))
    return list(reader)


def convert(rows, max_per_sample):
    kept, seen = [], set()
    dropped = Counter()
    for r in rows:
        ref, alt = r["Reference_Allele"].upper(), r["Tumor_Seq_Allele2"].upper()
        if ref == alt or not ref or not alt:
            dropped["no change"] += 1
            continue
        # A MAF writes an indel with "-"; dNdScv accepts that form, so only other characters are refused.
        if not (set(ref.replace("-", "")) <= BASES and set(alt.replace("-", "")) <= BASES):
            dropped["non-ACGT allele"] += 1
            continue
        chrom = r["Chromosome"][3:] if r["Chromosome"].lower().startswith("chr") else r["Chromosome"]
        key = (r["Tumor_Sample_Barcode"], chrom, r["Start_Position"], ref, alt)
        if key in seen:
            dropped["duplicate"] += 1
            continue
        seen.add(key)
        kept.append((r["Tumor_Sample_Barcode"], chrom, r["Start_Position"], ref, alt))
    counts = Counter(row[0] for row in kept)
    over = {s for s, n in counts.items() if n > max_per_sample}
    final = [row for row in kept if row[0] not in over]
    return final, counts, over, dropped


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
    p.add_argument("--maf", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--counts", required=True)
    p.add_argument("--max-per-sample", type=int, default=3000)
    args = p.parse_args(argv)
    final, counts, over, dropped = convert(read_rows(args.maf), args.max_per_sample)
    write_new(args.out, ["sampleID", "chr", "pos", "ref", "mut"], final)
    write_new(args.counts, ["sample", "mutations", "excluded_as_hypermutated"],
              [(s, n, "yes" if s in over else "no") for s, n in sorted(counts.items())])
    for reason, n in sorted(dropped.items()):
        print(f"dropped {n} row(s): {reason}", file=sys.stderr)
    print(f"{len(final)} mutations in {len(counts) - len(over)} samples; {len(over)} sample(s) over the cap", file=sys.stderr)


if __name__ == "__main__":
    main()

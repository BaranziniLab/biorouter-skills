#!/usr/bin/env python3
"""Align GWAS summary statistics to a reference panel: allele order, strand, palindromic variants, with every drop counted.

Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0. Standard library only. Works offline.
The genome build of the statistics and the panel must be the same and is stated with --build; this script does not lift over.
Input columns are named on the command line, never guessed. The panel has CHR, BP, REF, ALT and optionally AF (ALT frequency).
"""
import argparse
import csv
import gzip
import json
import math
import sys

COMPLEMENT = {"A": "T", "T": "A", "C": "G", "G": "C"}
PALINDROMIC = {frozenset("AT"), frozenset("CG")}
AMBIGUOUS_BAND = (0.42, 0.58)


class Refused(Exception):
    pass


def opener(path):
    return gzip.open(path, "rt", encoding="utf-8", newline="") if path.endswith(".gz") else open(path, encoding="utf-8", newline="")


def chrom(value):
    value = str(value).strip()
    value = value[3:] if value.lower().startswith("chr") else value
    return {"23": "X", "24": "Y", "25": "M", "MT": "M"}.get(value.upper(), value.upper())


def revcomp(allele):
    return "".join(COMPLEMENT[b] for b in reversed(allele))


def load_panel(path):
    panel = {}
    with opener(path) as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            key = (chrom(row["CHR"]), int(row["BP"]))
            panel.setdefault(key, []).append((row["REF"].upper(), row["ALT"].upper(), float(row["AF"]) if row.get("AF") not in (None, "", "NA") else None))
    return panel


def in_band(value):
    return AMBIGUOUS_BAND[0] <= value <= AMBIGUOUS_BAND[1]


def finish(already_alt, flipped, alt, ref, beta, eaf):
    how = ("strand_flipped" if flipped else "as_is") if already_alt else ("swapped_strand_flipped" if flipped else "swapped")
    if already_alt:
        return (alt, ref, beta, eaf, how), None
    return (alt, ref, -beta, None if eaf is None else 1.0 - eaf, how), None


def align(ea, nea, beta, eaf, entries):
    """Return ((EA, NEA, beta, eaf, how), None) with EA equal to the panel ALT, or (None, reason)."""
    palindromic = len(ea) == len(nea) == 1 and frozenset((ea, nea)) in PALINDROMIC
    for ref, alt, af in entries:
        if palindromic:
            if {ea, nea} != {ref, alt}:
                continue
            if eaf is None or af is None:
                return None, "palindromic variant without both frequencies"
            if in_band(eaf) or in_band(af):
                return None, "palindromic variant with frequency near 0.5"
            on_panel_ea_freq = af if ea == alt else 1.0 - af
            same_strand = (eaf > 0.5) == (on_panel_ea_freq > 0.5)
            mapped_ea = ea if same_strand else COMPLEMENT[ea]
            return finish(mapped_ea == alt, not same_strand, alt, ref, beta, eaf)
        for flipped in (False, True):
            a1, a2 = (revcomp(ea), revcomp(nea)) if flipped else (ea, nea)
            if (a1, a2) == (alt, ref):
                return finish(True, flipped, alt, ref, beta, eaf)
            if (a1, a2) == (ref, alt):
                return finish(False, flipped, alt, ref, beta, eaf)
    return None, "alleles do not match the panel"


def run(args):
    if not args.build:
        raise Refused("--build is required: state the genome build of the statistics and the panel (they must be the same)")
    panel = load_panel(args.panel)
    counts = {"rows": 0, "kept": 0, "as_is": 0, "swapped": 0, "strand_flipped": 0, "swapped_strand_flipped": 0}
    drops = {}
    out = []
    seen = {}
    with opener(args.sumstats) as handle:
        delim = "\t" if args.sumstats.replace(".gz", "").endswith((".tsv", ".txt")) else ","
        for row in csv.DictReader(handle, delimiter=delim):
            counts["rows"] += 1

            def drop(reason):
                drops[reason] = drops.get(reason, 0) + 1

            try:
                key = (chrom(row[args.chr]), int(row[args.pos]))
                ea, nea = row[args.ea].strip().upper(), row[args.nea].strip().upper()
                beta, se, p = float(row[args.beta]), float(row[args.se]), float(row[args.p])
                eaf = float(row[args.eaf]) if args.eaf and row.get(args.eaf) not in (None, "", "NA") else None
            except (KeyError, ValueError):
                drop("missing or unreadable field")
                continue
            if not (set(ea) <= set("ACGT") and set(nea) <= set("ACGT")) or ea == nea:
                drop("alleles are not plain A, C, G, T or are equal")
                continue
            if not (math.isfinite(beta) and math.isfinite(se) and se > 0 and 0 <= p <= 1):
                drop("beta, SE or P out of range")
                continue
            if eaf is not None and not 0 <= eaf <= 1:
                drop("allele frequency out of range")
                continue
            entries = panel.get(key)
            if not entries:
                drop("variant not in the panel")
                continue
            result, why = align(ea, nea, beta, eaf, entries)
            if result is None:
                drop(why)
                continue
            new_ea, new_nea, new_beta, new_eaf, how = result
            ident = (key, new_ea, new_nea)
            if ident in seen:
                drop("duplicate variant (the smaller P is kept)")
                if p >= seen[ident]["P"]:
                    continue
                out.remove(seen[ident]["row"])
                counts[seen[ident]["how"]] -= 1
            counts[how] += 1
            new = {"CHR": key[0], "BP": key[1], "EA": new_ea, "NEA": new_nea, "EAF": "" if new_eaf is None else "%.6g" % new_eaf, "BETA": "%.6g" % new_beta, "SE": "%.6g" % se, "P": "%.6g" % p, "ALIGNMENT": how}
            seen[ident] = {"P": p, "row": new, "how": how}
            out.append(new)
    counts["kept"] = len(out)
    with open(args.out, "x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["CHR", "BP", "EA", "NEA", "EAF", "BETA", "SE", "P", "ALIGNMENT"], delimiter="\t")
        writer.writeheader()
        writer.writerows(out)
    return {"build": args.build, "counts": counts, "dropped_by_reason": drops, "written": args.out,
            "note": "EA is now the panel ALT allele in every row; a build mismatch between the statistics and the panel is not detectable here"}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sumstats")
    parser.add_argument("--panel", required=True)
    parser.add_argument("--out", required=True, help="new TSV; an existing file is never overwritten")
    parser.add_argument("--build", help="genome build of both inputs, for example GRCh38")
    for name, default in (("chr", "CHR"), ("pos", "BP"), ("ea", "EA"), ("nea", "NEA"), ("beta", "BETA"), ("se", "SE"), ("p", "P")):
        parser.add_argument("--" + name, default=default, help="column holding %s (default %s)" % (name, default))
    parser.add_argument("--eaf", default="EAF", help="effect-allele frequency column; pass an empty string if there is none")
    args = parser.parse_args()
    try:
        result = run(args)
    except Refused as error:
        sys.stderr.write("refused: %s\n" % error)
        return 2
    except FileExistsError:
        sys.stderr.write("refused: the output file already exists and is never overwritten\n")
        return 2
    sys.stdout.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

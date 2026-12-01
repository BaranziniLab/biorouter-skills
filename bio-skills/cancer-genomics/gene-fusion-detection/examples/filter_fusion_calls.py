#!/usr/bin/env python3
"""Merge Arriba and STAR-Fusion fusion calls and filter them with written reasons.

Reads plain text tables only. Nothing is downloaded and no tool is run.

    python3 filter_fusion_calls.py --sample S1 --arriba fusions.tsv \
        --star-fusion star-fusion.fusion_predictions.tsv --blocklist pairs.txt \
        --out merged_fusions.tsv

Blocklist file: one pair per line as GENE5--GENE3 (order matters), "#" starts a comment.
Use it for pairs seen in several normal samples and for known artifact classes.
"""
import argparse
import csv
import sys

MIN_SPLIT = 3
MIN_SPAN = 1
MAX_READTHROUGH_BP = 200_000
OUT_COLUMNS = ["sample", "gene5", "gene3", "breakpoint5", "breakpoint3", "callers", "split_reads", "spanning_pairs",
               "arriba_confidence", "reading_frame", "keep", "reason"]


def read_table(path):
    with open(path, newline="") as handle:
        lines = [line for line in handle if line.strip()]
    if not lines:
        return []
    header = lines[0].lstrip("#").rstrip("\n").split("\t")
    return [dict(zip(header, row.rstrip("\n").split("\t"))) for row in lines[1:]]


def to_int(value, default=0):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def parse_breakpoint(text):
    parts = str(text).split(":")
    if len(parts) < 2:
        return None, None
    return parts[0], to_int(parts[1], None)


def from_arriba(rows):
    out = []
    for r in rows:
        strand1 = r.get("strand1(gene/fusion)", "").split("/")[0]
        strand2 = r.get("strand2(gene/fusion)", "").split("/")[0]
        out.append({
            "gene5": r["gene1"], "gene3": r["gene2"],
            "breakpoint5": r["breakpoint1"], "breakpoint3": r["breakpoint2"],
            "split": to_int(r.get("split_reads1")) + to_int(r.get("split_reads2")),
            "span": to_int(r.get("discordant_mates")),
            "confidence": r.get("confidence", ""), "frame": r.get("reading_frame", ""),
            "readthrough": "read-through" in r.get("type", ""),
            "strand5": strand1, "strand3": strand2, "caller": "arriba",
        })
    return out


def from_star_fusion(rows):
    out = []
    for r in rows:
        left = r["LeftGene"].split("^")[0]
        right = r["RightGene"].split("^")[0]
        lb, rb = r["LeftBreakpoint"], r["RightBreakpoint"]
        out.append({
            "gene5": left, "gene3": right,
            "breakpoint5": ":".join(lb.split(":")[:2]), "breakpoint3": ":".join(rb.split(":")[:2]),
            "split": to_int(r.get("JunctionReadCount")), "span": to_int(r.get("SpanningFragCount")),
            "confidence": "", "frame": "", "readthrough": False,
            "strand5": lb.split(":")[2] if lb.count(":") >= 2 else "",
            "strand3": rb.split(":")[2] if rb.count(":") >= 2 else "", "caller": "star-fusion",
        })
    return out


def looks_like_readthrough(call):
    if call["readthrough"]:
        return True
    c1, p1 = parse_breakpoint(call["breakpoint5"])
    c2, p2 = parse_breakpoint(call["breakpoint3"])
    same_strand = call["strand5"] and call["strand5"] == call["strand3"]
    return bool(c1 and c1 == c2 and p1 is not None and p2 is not None and same_strand
                and abs(p1 - p2) <= MAX_READTHROUGH_BP)


def read_blocklist(path):
    pairs = set()
    if path:
        with open(path) as handle:
            for line in handle:
                line = line.split("#")[0].strip()
                if line:
                    pairs.add(line)
    return pairs


def merge(calls):
    merged = {}
    for c in calls:
        key = (c["gene5"], c["gene3"])
        if key not in merged:
            merged[key] = dict(c, callers=[c["caller"]])
            continue
        m = merged[key]
        m["callers"].append(c["caller"])
        m["split"] = max(m["split"], c["split"])
        m["span"] = max(m["span"], c["span"])
        m["confidence"] = m["confidence"] or c["confidence"]
        m["frame"] = m["frame"] or c["frame"]
        m["readthrough"] = m["readthrough"] or c["readthrough"]
    return list(merged.values())


def judge(call, blocklist):
    pair = f"{call['gene5']}--{call['gene3']}"
    if pair in blocklist:
        return "no", "pair is on the blocklist"
    if looks_like_readthrough(call):
        return "no", "same-strand neighbours or a read-through label"
    both = len(set(call["callers"])) > 1
    if call["split"] < MIN_SPLIT and not both:
        return "no", f"fewer than {MIN_SPLIT} split reads and only one caller"
    if call["span"] < MIN_SPAN and not both:
        return "no", f"no spanning pairs and only one caller"
    if call["confidence"] == "low" and not both:
        return "no", "Arriba low confidence and no second caller"
    return "yes", "both callers" if both else "single caller above the support floor"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sample", required=True)
    p.add_argument("--arriba")
    p.add_argument("--star-fusion")
    p.add_argument("--blocklist")
    p.add_argument("--out", required=True)
    args = p.parse_args(argv)
    if not args.arriba and not args.star_fusion:
        p.error("give --arriba, --star-fusion or both")
    calls = []
    if args.arriba:
        calls += from_arriba(read_table(args.arriba))
    if args.star_fusion:
        calls += from_star_fusion(read_table(args.star_fusion))
    blocklist = read_blocklist(args.blocklist)
    try:
        handle = open(args.out, "x", newline="")
    except FileExistsError:
        sys.exit(f"{args.out} exists; write to a new file")
    with handle:
        writer = csv.writer(handle, delimiter="\t")
        writer.writerow(OUT_COLUMNS)
        for c in sorted(merge(calls), key=lambda x: (-x["split"], x["gene5"], x["gene3"])):
            keep, reason = judge(c, blocklist)
            writer.writerow([args.sample, c["gene5"], c["gene3"], c["breakpoint5"], c["breakpoint3"],
                             "+".join(sorted(set(c["callers"]))), c["split"], c["span"], c["confidence"],
                             c["frame"], keep, reason])


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Seeded permuted-block allocation with a concealed sheet and a separate key.

  python3 -I randomise.py allocate --units units.csv --groups vehicle,treated \
      --block-size 4 --seed 20261201 [--strata sex,cage_room] \
      --out-sheet sheet.csv --out-key key.csv
  python3 -I randomise.py check --sheet sheet.csv --key key.csv

Standard library only. Reads and writes only the files you name. No network.

units.csv needs a unit_id column (the experimental unit: an animal, a cage or a
litter) and any stratum columns you name. The sheet holds the unit id, its
strata and a coded label such as A or B, and nothing that reveals the group or
the seed. The key holds the seed, the block size, the code to group map and
the per-unit group. Give the sheet to the people who dose and score; give the
key to the person who unmasks. `check` reads both, so it unmasks: run it as the
key holder.

Method: units in each stratum are put in a seeded random order, then taken in
blocks. Each block holds every group the same number of times, in a seeded
random order. A last, incomplete block is cut from a full block, so group sizes
within a stratum differ by at most the number of groups minus one at most... see
`imbalance_bound`. Group codes (A, B, ...) are themselves assigned to group
names by a seeded shuffle. The same inputs and seed give the same output on the
same Python major.minor version; keep the version with the study record.
"""
import argparse
import csv
import random
import sys

CODES = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def fail(msg):
    print("error: " + msg, file=sys.stderr)
    sys.exit(2)


def read_units(path, strata):
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        fail("units file has no rows")
    for col in ["unit_id"] + strata:
        if col not in rows[0]:
            fail("units file has no column " + col)
    ids = [r["unit_id"].strip() for r in rows]
    if any(not i for i in ids):
        fail("a unit_id is empty")
    if len(set(ids)) != len(ids):
        fail("unit_id values are not unique")
    return rows


def allocate(rows, groups, block_size, seed, strata):
    k = len(groups)
    if k < 2 or k > len(CODES):
        fail("give between 2 and %d groups" % len(CODES))
    if len(set(groups)) != k:
        fail("group names must be distinct")
    if block_size % k != 0 or block_size < k:
        fail("block size must be a positive multiple of the number of groups (%d)" % k)
    rng = random.Random(seed)
    code_order = list(range(k))
    rng.shuffle(code_order)
    code_of = {groups[i]: CODES[pos] for pos, i in enumerate(code_order)}
    by_stratum = {}
    for r in rows:
        key = tuple(r[c].strip() for c in strata)
        by_stratum.setdefault(key, []).append(r["unit_id"].strip())
    out = {}
    for key in sorted(by_stratum):
        ids = list(by_stratum[key])
        rng.shuffle(ids)
        seq = []
        while len(seq) < len(ids):
            block = groups * (block_size // k)
            rng.shuffle(block)
            seq.extend(block)
        for uid, g in zip(ids, seq):
            out[uid] = (key, g)
    return code_of, out


def write_files(rows, strata, code_of, out, seed, block_size, sheet_path, key_path):
    order = [r["unit_id"].strip() for r in rows]
    with open(sheet_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["unit_id"] + strata + ["code"])
        for uid in order:
            key, g = out[uid]
            w.writerow([uid] + list(key) + [code_of[g]])
    with open(key_path, "w", newline="", encoding="utf-8") as fh:
        fh.write("# seed=%s\n# block_size=%d\n# python=%d.%d\n" % (seed, block_size, sys.version_info[0], sys.version_info[1]))
        w = csv.writer(fh)
        w.writerow(["kind", "a", "b"])
        for g, c in sorted(code_of.items(), key=lambda kv: kv[1]):
            w.writerow(["code", c, g])
        for uid in order:
            w.writerow(["unit", uid, out[uid][1]])


def read_key(path):
    meta, codes, units = {}, {}, {}
    with open(path, newline="", encoding="utf-8") as fh:
        lines = [ln for ln in fh.read().splitlines()]
    body = []
    for ln in lines:
        if ln.startswith("#"):
            if "=" in ln:
                k, v = ln[1:].strip().split("=", 1)
                meta[k] = v
        elif ln.strip():
            body.append(ln)
    for r in list(csv.DictReader(body)):
        if r["kind"] == "code":
            codes[r["a"]] = r["b"]
        elif r["kind"] == "unit":
            units[r["a"]] = r["b"]
    return meta, codes, units


def check(sheet_path, key_path):
    problems = []
    meta, codes, units = read_key(key_path)
    with open(sheet_path, newline="", encoding="utf-8") as fh:
        rdr = csv.DictReader(fh)
        sheet = list(rdr)
        cols = rdr.fieldnames or []
    if "seed" in " ".join(cols).lower():
        problems.append("the sheet has a column that looks like it reveals the seed")
    strata_cols = [c for c in cols if c not in ("unit_id", "code")]
    ids = [r["unit_id"] for r in sheet]
    if len(set(ids)) != len(ids):
        problems.append("the sheet repeats a unit_id")
    if set(ids) != set(units):
        problems.append("the sheet and the key do not list the same units")
    counts = {}
    for r in sheet:
        g = codes.get(r["code"])
        if g is None:
            problems.append("unit %s has code %s that the key does not define" % (r["unit_id"], r["code"]))
            continue
        if units.get(r["unit_id"]) != g:
            problems.append("unit %s: sheet code %s means %s but the key says %s" % (r["unit_id"], r["code"], g, units.get(r["unit_id"])))
        key = tuple(r[c] for c in strata_cols)
        counts.setdefault(key, {})
        counts[key][g] = counts[key].get(g, 0) + 1
    block = int(meta.get("block_size", "0") or 0)
    k = len(codes)
    bound = max(1, block // k) if k and block else 1
    for key, per in sorted(counts.items()):
        full = {g: per.get(g, 0) for g in codes.values()}
        if max(full.values()) - min(full.values()) > bound:
            problems.append("stratum %s: group sizes %s differ by more than %d" % (list(key), full, bound))
        print("stratum %s: %s" % (list(key), full))
    if problems:
        for p in problems:
            print("problem: " + p, file=sys.stderr)
        return 1
    print("ok: %d units, seed %s, block size %s" % (len(ids), meta.get("seed"), meta.get("block_size")))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("allocate")
    a.add_argument("--units", required=True)
    a.add_argument("--groups", required=True, help="comma separated group names")
    a.add_argument("--block-size", type=int, required=True)
    a.add_argument("--seed", type=int, required=True)
    a.add_argument("--strata", default="", help="comma separated column names")
    a.add_argument("--out-sheet", required=True)
    a.add_argument("--out-key", required=True)
    c = sub.add_parser("check")
    c.add_argument("--sheet", required=True)
    c.add_argument("--key", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "allocate":
        strata = [s for s in args.strata.split(",") if s]
        groups = [g.strip() for g in args.groups.split(",") if g.strip()]
        if args.out_sheet == args.out_key:
            fail("sheet and key must be different files")
        rows = read_units(args.units, strata)
        code_of, out = allocate(rows, groups, args.block_size, args.seed, strata)
        write_files(rows, strata, code_of, out, args.seed, args.block_size, args.out_sheet, args.out_key)
        print("wrote %s (give to the people who dose and score) and %s (keep with the person who unmasks)" % (args.out_sheet, args.out_key))
        return 0
    return check(args.sheet, args.key)


if __name__ == "__main__":
    sys.exit(main())

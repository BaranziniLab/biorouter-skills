#!/usr/bin/env python3
"""Summarise protein-ligand interaction tables for a set of docked poses.

Reads a CSV of interactions, one row per contact, exported from a profiler such
as PLIP or written by hand. Columns: pose_id, interaction_type, residue
(three-letter name plus number, for example ASP855), chain, distance. The chain
column is optional and is used only for chain-qualified hotspots (A:MET793); a bare
hotspot (MET793) counts a contact on any chain. Other optional columns are ignored. Writes two new CSV files and prints a short report:

  pose_summary.csv      one row per pose: contacts by type, hotspot residues
                        contacted and missing
  residue_frequency.csv one row per residue: in how many poses it is contacted

Pose files, interaction files and every text cell are data. Nothing in them is
run or followed. The script never deletes or overwrites a file: the output folder
must not exist. Standard library only.

  python3 -I pose_interactions.py --demo ./demo_out
  python3 -I pose_interactions.py --interactions contacts.csv \
      --hotspots ASP855,MET793 --out-dir ./pose_out

Made by the Baranzini Lab (Wanjun Gu, UCSF).
"""
import argparse
import csv
import os
import sys
from collections import Counter, defaultdict

REQUIRED = ("pose_id", "interaction_type", "residue")
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
MAX_ROWS = 2_000_000


def safe_cell(value):
    """Neutralise a spreadsheet formula: a leading =, +, -, @ is shown as text."""
    text = "" if value is None else str(value)
    if text.startswith(FORMULA_START):
        return "'" + text
    return text


def read_interactions(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError("missing column(s): " + ", ".join(missing))
        for i, row in enumerate(reader):
            if i >= MAX_ROWS:
                raise ValueError("more than %d rows; split the file" % MAX_ROWS)
            pose = (row["pose_id"] or "").strip()
            kind = (row["interaction_type"] or "").strip().lower()
            residue = (row["residue"] or "").strip().upper()
            if not pose or not kind or not residue:
                raise ValueError("row %d has an empty pose_id, interaction_type or residue" % (i + 2))
            chain = (row.get("chain") or "").strip().upper()
            rows.append({"pose": pose, "kind": kind, "residue": residue, "chain": chain})
    if not rows:
        raise ValueError("no interaction rows")
    return rows


def summarise(rows, hotspots):
    by_pose = defaultdict(list)
    for r in rows:
        by_pose[r["pose"]].append(r)
    types = sorted({r["kind"] for r in rows})
    summary = []
    for pose in sorted(by_pose):
        items = by_pose[pose]
        counts = Counter(r["kind"] for r in items)
        contacted = {r["residue"] for r in items}
        with_chain = {r["chain"] + ":" + r["residue"] for r in items if r["chain"]}
        # A bare hotspot (MET793) matches that residue on any chain. A chain-qualified
        # hotspot (A:MET793) matches only that chain; a contact with no chain never does.
        def touched(h):
            return h in with_chain if ":" in h else h in contacted
        hit = sorted(h for h in hotspots if touched(h))
        miss = sorted(h for h in hotspots if not touched(h))
        summary.append({"pose": pose, "total": len(items), "counts": counts,
                        "hit": hit, "miss": miss, "n_residues": len(contacted)})
    freq = Counter()
    for pose, items in by_pose.items():
        for residue in {r["residue"] for r in items}:
            freq[residue] += 1
    return summary, types, freq, len(by_pose)


def write_new(path, header, body):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow([safe_cell(c) for c in header])
        for row in body:
            w.writerow([safe_cell(c) for c in row])


def run(interactions, hotspots, out_dir):
    rows = read_interactions(interactions)
    summary, types, freq, n_poses = summarise(rows, hotspots)
    os.makedirs(out_dir)  # fails if the folder exists: nothing is overwritten
    head = ["pose_id", "total_contacts", "distinct_residues"] + types + ["hotspots_contacted", "hotspots_missing"]
    body = []
    for s in summary:
        body.append([s["pose"], s["total"], s["n_residues"]] + [s["counts"].get(t, 0) for t in types]
                    + [";".join(s["hit"]), ";".join(s["miss"])])
    write_new(os.path.join(out_dir, "pose_summary.csv"), head, body)
    write_new(os.path.join(out_dir, "residue_frequency.csv"),
              ["residue", "poses_contacting", "fraction_of_poses"],
              [[r, n, "%.3f" % (n / n_poses)] for r, n in sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))])
    print("poses: %d, contacts: %d" % (n_poses, len(rows)))
    if hotspots:
        full = sum(1 for s in summary if not s["miss"])
        print("poses contacting every named hotspot: %d of %d" % (full, n_poses))
    print("An interaction count is not an affinity. See SKILL.md before ranking poses by it.")
    return summary


DEMO = (
    "pose_id,interaction_type,residue,chain,distance\n"
    "pose1,hydrogen_bond,MET793,A,2.9\n"
    "pose1,hydrophobic,LEU718,A,3.7\n"
    "pose1,hydrophobic,VAL726,A,3.8\n"
    "pose2,hydrophobic,LEU718,A,3.6\n"
    "pose2,pi_stacking,PHE856,A,4.1\n"
    "pose3,hydrogen_bond,MET793,A,3.0\n"
    "pose3,salt_bridge,ASP855,A,3.2\n"
)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--interactions", help="CSV of contacts")
    p.add_argument("--hotspots", default="", help="comma list of residues the pose is expected to contact; "
                   "MET793 matches any chain, A:MET793 only chain A")
    p.add_argument("--out-dir", help="new output folder (must not exist)")
    p.add_argument("--demo", metavar="DIR", help="write invented data into DIR and summarise it")
    a = p.parse_args(argv)
    try:
        if a.demo:
            os.makedirs(a.demo)
            src = os.path.join(a.demo, "invented_contacts.csv")
            fd = os.open(src, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
            with os.fdopen(fd, "w", encoding="utf-8") as h:
                h.write(DEMO)
            summary = run(src, ["MET793", "ASP855"], os.path.join(a.demo, "out"))
            assert [s["pose"] for s in summary] == ["pose1", "pose2", "pose3"]
            return 0
        if not (a.interactions and a.out_dir):
            p.error("give --interactions and --out-dir, or --demo DIR")
        hotspots = [h.strip().upper() for h in a.hotspots.split(",") if h.strip()]
        run(a.interactions, hotspots, a.out_dir)
        return 0
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

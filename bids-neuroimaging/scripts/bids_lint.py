#!/usr/bin/env python3
"""A quick, offline structural pre-check of a BIDS folder. It is not the BIDS validator.

    python3 bids_lint.py /path/to/dataset [--json]

It reads names and small text files only, never image data, never the network, and
never writes. Run the official bids-validator (2.x) afterwards: this script checks a
few common faults early and says what it cannot see (defacing, header identifiers,
most schema rules). Issue codes start with BL- so they cannot be mistaken for the
validator's own codes.

Exit status: 0 when there are no errors (warnings allowed), 1 when there are errors,
2 when the folder is missing.
"""
from __future__ import annotations

import json
import os
import re
import sys

SKIP_TOP = {"sourcedata", "derivatives", "code", "stimuli", "phenotype", ".git", ".datalad"}
README_NAMES = ("README", "README.md", "README.rst", "README.txt")
FILE_RE = re.compile(r"^(?:[a-zA-Z0-9]+-[a-zA-Z0-9]+_)*[a-zA-Z0-9]+(?:\.[A-Za-z0-9]+)+$")
ENTITY_RE = re.compile(r"^([a-zA-Z0-9]+)-([a-zA-Z0-9]+)$")
MISSING_SPELLINGS = {"NA", "N/A", "NaN", "nan", "NULL", "null", "None", ""}


class Report:
    def __init__(self, root):
        self.root = root
        self.items = []

    def add(self, level, code, path, msg):
        rel = os.path.relpath(path, self.root) if path else "."
        self.items.append({"level": level, "code": code, "path": rel, "message": msg})

    def errors(self):
        return [i for i in self.items if i["level"] == "ERROR"]


def split_name(fname):
    """('sub-01_task-rest_bold', '.nii.gz') with entities as an ordered list of (key, value)."""
    m = re.match(r"^([^.]+)(\..+)$", fname)
    if not m:
        return None, None, None, None
    stem, ext = m.groups()
    parts = stem.split("_")
    suffix = parts[-1]
    ents = []
    for p in parts[:-1]:
        e = ENTITY_RE.match(p)
        if not e:
            return None, None, None, None
        ents.append((e.group(1), e.group(2)))
    return ents, suffix, ext, stem


def read_json(path, rep):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        rep.add("ERROR", "BL-JSON", path, f"JSON does not parse: {exc}")
        return None
    if not isinstance(data, dict):
        rep.add("ERROR", "BL-JSON", path, "JSON top level is not an object")
        return None
    return data


def check_root(root, rep):
    dd = os.path.join(root, "dataset_description.json")
    data = None
    if not os.path.isfile(dd):
        rep.add("ERROR", "BL-DESC", dd, "dataset_description.json is missing at the dataset root")
    else:
        data = read_json(dd, rep)
        if data is not None:
            for key in ("Name", "BIDSVersion"):
                if key not in data:
                    rep.add("ERROR", "BL-DESC", dd, f"required field {key} is missing")
            if data.get("DatasetType") == "derivative" and "GeneratedBy" not in data:
                rep.add("ERROR", "BL-DESC", dd, "a derivative dataset needs GeneratedBy")
            for key in ("License", "Authors"):
                if key not in data:
                    rep.add("WARNING", "BL-DESC", dd, f"recommended field {key} is missing; an archive deposit usually needs it")
    if not any(os.path.isfile(os.path.join(root, n)) for n in README_NAMES):
        rep.add("ERROR", "BL-README", root, "no README at the dataset root")
    return data


def tsv_rows(path, rep):
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as exc:
        rep.add("ERROR", "BL-TSV", path, f"cannot read: {exc}")
        return None
    if raw.startswith(b"\xef\xbb\xbf"):
        rep.add("ERROR", "BL-TSV", path, "starts with a byte order mark; save as plain UTF-8")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        rep.add("ERROR", "BL-TSV", path, "not valid UTF-8")
        return None
    if "\r" in text:
        rep.add("ERROR", "BL-TSV", path, "has carriage returns; use Unix line endings")
    lines = [ln for ln in text.replace("\r", "").split("\n") if ln != ""]
    if not lines:
        rep.add("ERROR", "BL-TSV", path, "empty file; a TSV needs a header row")
        return None
    rows = [ln.split("\t") for ln in lines]
    width = len(rows[0])
    if len(set(rows[0])) != width:
        rep.add("ERROR", "BL-TSV", path, "duplicate column names in the header")
    if width == 1 and any(" " in c for c in rows[0]):
        rep.add("ERROR", "BL-TSV", path, "header has spaces but no tabs; columns must be tab separated")
    for i, r in enumerate(rows[1:], start=2):
        if len(r) != width:
            rep.add("ERROR", "BL-TSV", path, f"line {i} has {len(r)} cells, header has {width}")
            break
    bad = sum(1 for r in rows[1:] for c in r if c.strip() in MISSING_SPELLINGS - {"n/a"})
    if bad:
        rep.add("WARNING", "BL-NA", path, f"{bad} cell(s) use an empty or non-BIDS missing marker; BIDS writes missing values as n/a")
    return rows


def check_participants(root, subjects, rep):
    p = os.path.join(root, "participants.tsv")
    if not os.path.isfile(p):
        rep.add("WARNING", "BL-PART", p, "participants.tsv is missing (recommended)")
        return
    rows = tsv_rows(p, rep)
    if not rows:
        return
    if rows[0][0] != "participant_id":
        rep.add("ERROR", "BL-PART", p, "first column must be participant_id")
        return
    listed = {r[0] for r in rows[1:] if r}
    for s in sorted(subjects - listed):
        rep.add("ERROR", "BL-PART", p, f"{s} has a folder but no participants.tsv row")
    for s in sorted(listed - subjects):
        rep.add("WARNING", "BL-PART", p, f"{s} is listed but has no folder")
    for s in sorted(listed):
        if not re.match(r"^sub-[a-zA-Z0-9]+$", s):
            rep.add("ERROR", "BL-PART", p, f"participant_id {s!r} is not sub-<label>")


def sidecar_chain(root, data_dir, ents, suffix):
    """JSON files from the dataset root down to the data folder that apply to this file, shallowest first."""
    rel = os.path.relpath(data_dir, root).split(os.sep)
    dirs = [root] + [os.path.join(root, *rel[: i + 1]) for i in range(len(rel))]
    keys = set(ents)
    out = []
    for d in dirs:
        try:
            names = sorted(os.listdir(d))
        except OSError:
            continue
        for n in names:
            if not n.endswith(".json"):
                continue
            e2, s2, _, _ = split_name(n)
            if s2 == suffix and e2 is not None and set(e2) <= keys:
                out.append(os.path.join(d, n))
    return out


def check_subject_tree(root, sub_dir, rep):
    sub = os.path.basename(sub_dir)
    for dirpath, dirnames, filenames in os.walk(sub_dir):
        dirnames.sort()
        for fname in sorted(filenames):
            path = os.path.join(dirpath, fname)
            if fname.startswith("."):
                continue
            if " " in fname or fname != fname.strip():
                rep.add("ERROR", "BL-NAME", path, "file name contains a space")
                continue
            if fname.lower().endswith((".dcm", ".ima")):
                rep.add("ERROR", "BL-DICOM", path, "raw DICOM in the BIDS tree; keep DICOM in sourcedata/ and convert")
                continue
            ents, suffix, ext, stem = split_name(fname)
            if ents is None or not FILE_RE.match(fname):
                rep.add("ERROR", "BL-NAME", path, "name does not follow key-value_..._suffix.ext")
                continue
            if not ents or ents[0] != ("sub", sub.split("-", 1)[1]):
                rep.add("ERROR", "BL-NAME", path, f"must begin with {sub}_ to match its folder")
            rel = os.path.relpath(dirpath, sub_dir).split(os.sep)
            ses_dirs = [d for d in rel if d.startswith("ses-")]
            if ses_dirs:
                want = ("ses", ses_dirs[0].split("-", 1)[1])
                if want not in ents:
                    rep.add("ERROR", "BL-NAME", path, f"is inside {ses_dirs[0]} but its name has no matching ses entity")
            keys = [k for k, _ in ents]
            if len(keys) != len(set(keys)):
                rep.add("ERROR", "BL-NAME", path, "an entity appears twice")
            if ext == ".tsv" or ext == ".tsv.gz":
                if ext == ".tsv":
                    rows = tsv_rows(path, rep)
                    if rows and suffix == "events":
                        if rows[0][:2] != ["onset", "duration"]:
                            rep.add("ERROR", "BL-EVENTS", path, "events.tsv must start with the columns onset and duration")
            elif ext == ".json":
                read_json(path, rep)
            elif ext in (".nii", ".nii.gz") and suffix == "bold":
                data = {}
                for js in sidecar_chain(root, dirpath, ents, suffix):
                    d = read_json(js, rep)
                    if d:
                        data.update(d)
                for key in ("RepetitionTime", "TaskName"):
                    if key not in data:
                        rep.add("ERROR", "BL-BOLD", path, f"no {key} in the sidecar or any inherited sidecar")
                if "task" not in dict(ents):
                    rep.add("ERROR", "BL-BOLD", path, "a bold file needs a task entity")
                if "SliceTiming" not in data:
                    rep.add("WARNING", "BL-BOLD", path, "no SliceTiming; slice-timing correction will not be possible without it")
                if "PhaseEncodingDirection" not in data:
                    rep.add("WARNING", "BL-BOLD", path, "no PhaseEncodingDirection; distortion correction needs it")


def lint(root):
    rep = Report(root)
    if not os.path.isdir(root):
        raise FileNotFoundError(root)
    desc = check_root(root, rep)
    subs = sorted(d for d in os.listdir(root) if d.startswith("sub-") and os.path.isdir(os.path.join(root, d)))
    if not subs:
        rep.add("ERROR", "BL-SUBJECTS", root, "no sub-<label> folders found")
    for s in subs:
        if not re.match(r"^sub-[a-zA-Z0-9]+$", s):
            rep.add("ERROR", "BL-NAME", os.path.join(root, s), "subject folder label must be letters and digits only")
        else:
            check_subject_tree(root, os.path.join(root, s), rep)
    check_participants(root, set(subs), rep)
    for top in sorted(os.listdir(root)):
        p = os.path.join(root, top)
        if os.path.isdir(p) and not top.startswith("sub-") and top not in SKIP_TOP and not top.startswith("."):
            rep.add("WARNING", "BL-EXTRA", p, f"folder {top} is not a standard top-level folder; list it in .bidsignore if intended")
    rep.add("INFO", "BL-SCOPE", root,
            "not checked here: defacing, identifiers in image headers and sidecars, schema rules for every datatype; "
            "run the BIDS validator and review privacy by hand")
    return rep, desc


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    try:
        rep, _ = lint(os.path.abspath(args[0]))
    except FileNotFoundError:
        print(f"no such folder: {args[0]}", file=sys.stderr)
        return 2
    if as_json:
        print(json.dumps(rep.items, indent=2))
    else:
        for i in rep.items:
            print(f"{i['level']:7s} {i['code']:11s} {i['path']}: {i['message']}")
        print(f"{len(rep.errors())} error(s), {sum(1 for i in rep.items if i['level'] == 'WARNING')} warning(s)")
    return 1 if rep.errors() else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Render a macromolecular structure file to a PNG with the open-source PyMOL, after refusing anything that could run code.

Made by the Baranzini Lab (Wanjun Gu, UCSF). Apache-2.0.
The guard runs before PyMOL is imported, so it can be tested without PyMOL. Nothing is fetched from the network.
Only .pdb, .ent, .cif and .mmcif coordinate files are loaded, always with an explicit format. A .py script, a .pml script,
a .pse session or any other extension is refused, and so is a file whose first bytes are not text.
"""
import argparse
import json
import os
import re
import sys

ALLOWED = {".pdb": "pdb", ".ent": "pdb", ".cif": "cif", ".mmcif": "cif"}
MAX_BYTES = 200 * 1024 * 1024
COLOURS = {"chain", "ss", "spectrum", "grey", "bfactor", "plddt"}
STYLES = {"cartoon", "surface", "sticks", "ribbon"}
SELECTION = re.compile(r"^[A-Za-z0-9]{1,4}:[0-9]{1,5}(-[0-9]{1,5})?$")
FORBIDDEN_TEXT = re.compile(r"^\s*(@|run\s|python\b|import\s|from\s+\w+\s+import\b|cmd\.|__import__)", re.I | re.M)


class Refused(Exception):
    pass


def check_input(path):
    real = os.path.realpath(path)
    ext = os.path.splitext(real)[1].lower()
    if ext not in ALLOWED:
        raise Refused("extension %r is not loaded: only %s are accepted; scripts (.py, .pml) and sessions (.pse) are never loaded" % (ext, ", ".join(sorted(ALLOWED))))
    if not os.path.isfile(real):
        raise Refused("the input is not a regular file")
    if os.path.getsize(real) > MAX_BYTES:
        raise Refused("the file is larger than %d MB" % (MAX_BYTES // 1024 // 1024))
    with open(real, "rb") as handle:
        head = handle.read(4096)
    if b"\x00" in head:
        raise Refused("the file is binary, not a text coordinate file")
    try:
        text = head.decode("ascii")
    except UnicodeDecodeError:
        raise Refused("the file does not start with plain ASCII text")
    if FORBIDDEN_TEXT.search(text):
        raise Refused("the first lines look like a script, not coordinates")
    kind = ALLOWED[ext]
    has_atoms = re.search(r"^(ATOM  |HETATM|data_|_atom_site)", text, re.M)
    if not has_atoms:
        raise Refused("no ATOM, HETATM or mmCIF header in the first 4096 bytes: not a coordinate file")
    return real, kind


def check_output(path):
    if os.path.splitext(path)[1].lower() != ".png":
        raise Refused("the output must be a .png file")
    if os.path.exists(path):
        raise Refused("the output file exists and is never overwritten")
    folder = os.path.dirname(os.path.abspath(path))
    if not os.path.isdir(folder):
        raise Refused("the output folder does not exist")
    return os.path.abspath(path)


def check_options(args):
    if args.style not in STYLES or args.colour not in COLOURS:
        raise Refused("style must be one of %s and colour one of %s" % (sorted(STYLES), sorted(COLOURS)))
    if not (200 <= args.width <= 4000 and 200 <= args.height <= 4000):
        raise Refused("width and height must be between 200 and 4000 pixels")
    marks = []
    for item in args.highlight or []:
        if not SELECTION.match(item):
            raise Refused("--highlight takes CHAIN:RESIDUE or CHAIN:START-END, for example A:175 or A:120-130")
        marks.append(item)
    return marks


def render(real, kind, out, args, marks):
    try:
        import pymol2  # open-source PyMOL: conda install -c conda-forge pymol-open-source
    except ImportError:
        raise Refused("PyMOL is not installed; install the open-source build (conda install -c conda-forge pymol-open-source) and run again")
    with pymol2.PyMOL() as pm:
        cmd = pm.cmd
        cmd.feedback("disable", "all", "everything")
        cmd.set("fetch_path", "/nonexistent")  # a fetch is never wanted here
        cmd.load(real, "model", format=kind)
        cmd.hide("everything")
        cmd.show(args.style, "model")
        cmd.bg_color("white")
        if args.colour == "chain":
            cmd.util.cbc("model")
        elif args.colour == "ss":
            cmd.util.cbss("model")
        elif args.colour == "spectrum":
            cmd.spectrum("count", "rainbow", "model and polymer")
        elif args.colour == "bfactor":
            cmd.spectrum("b", "blue_white_red", "model and polymer")
        elif args.colour == "plddt":
            cmd.spectrum("b", "red_yellow_green_cyan_blue", "model and polymer", minimum=50, maximum=90)
        else:
            cmd.color("grey70", "model")
        for mark in marks:
            chain, _, residues = mark.partition(":")
            cmd.show("sticks", "model and chain %s and resi %s" % (chain, residues))
            cmd.color("magenta", "model and chain %s and resi %s and elem C" % (chain, residues))
        cmd.zoom("model", complete=1)
        cmd.png(out, width=args.width, height=args.height, dpi=150, ray=1 if args.ray else 0)
    return {"written": out, "model_format": kind, "highlight": marks, "ray": bool(args.ray)}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("structure", help=".pdb, .ent, .cif or .mmcif file")
    parser.add_argument("--out", required=True, help="new .png file")
    parser.add_argument("--style", default="cartoon")
    parser.add_argument("--colour", default="chain")
    parser.add_argument("--highlight", action="append", help="CHAIN:RESIDUE or CHAIN:START-END, repeatable")
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=1200)
    parser.add_argument("--ray", action="store_true", help="ray-traced image: slower, better for figures")
    parser.add_argument("--check-only", action="store_true", help="run the guard and stop before PyMOL")
    args = parser.parse_args()
    try:
        real, kind = check_input(args.structure)
        marks = check_options(args)
        out = check_output(args.out)
        result = {"checked": True, "input": real, "format": kind} if args.check_only else render(real, kind, out, args, marks)
    except Refused as error:
        sys.stderr.write("refused: %s\n" % error)
        return 2
    sys.stdout.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

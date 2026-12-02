#!/usr/bin/env python3
"""Stamp and check synthetic pilot transcripts for a qualitative project.

Offline, standard library only, never overwrites without --force.

  python3 -I synthetic_pilot.py scaffold --spec spec.json --out-dir synthetic
  python3 -I synthetic_pilot.py check --dir synthetic

The spec is written by the person or the chat model from an invented persona.
This script cannot tell whether the text really is invented, so it never
vouches for that: it gives every segment a SYN id, a visible watermark, a
SYNTH_ file name, a separate folder and a hash manifest, so a synthetic file is
hard to mix into real data by accident. The label never declassifies anything.

spec.json:
  {"persona_id": "nurse-a", "stage": "interview",
   "turns": [{"speaker": "Interviewer", "text": "..."}, ...],
   "ground_truth": [{"segment": 2, "code": "workload"}]}
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import secrets
import sys

GENERATOR = "br-synthetic-pilot/1"
PERSONA_RE = re.compile(r"^[a-z0-9-]{1,32}$")
CODE_RE = re.compile(r"^[a-z0-9_]{1,40}$")
STAGES = ("interview", "focus-group", "encounter")
MAX_TURNS = 400
MAX_TURN_CHARS = 4000
WATERMARK = "SYNTHETIC, INVENTED TEXT. NOT DATA FROM ANY REAL PERSON. NEVER REPORT AS FINDINGS."
# A coarse screen only: it catches obvious identifiers, not names or places.
COARSE_ID = [
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    re.compile(r"\b(?:\+?1[ -.]?)?\(?\d{3}\)?[ -.]\d{3}[ -.]\d{4}\b"),
    re.compile(r"\b(?:MRN|mrn)\s*[:#]?\s*\d{5,}\b"),
]


class SpecError(Exception):
    pass


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def load_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except RecursionError:
        raise SpecError("JSON is nested too deeply")
    except (OSError, ValueError) as exc:
        raise SpecError(f"cannot read {path}: {exc}")


def validate_spec(spec):
    if not isinstance(spec, dict):
        raise SpecError("spec must be a JSON object")
    persona = spec.get("persona_id")
    if not isinstance(persona, str) or not PERSONA_RE.match(persona):
        raise SpecError("persona_id must match ^[a-z0-9-]{1,32}$ (an invented label, never a real name)")
    stage = spec.get("stage")
    if stage not in STAGES:
        raise SpecError(f"stage must be one of {', '.join(STAGES)}")
    turns = spec.get("turns")
    if not isinstance(turns, list) or not turns or len(turns) > MAX_TURNS:
        raise SpecError(f"turns must be a list of 1 to {MAX_TURNS} items")
    for i, t in enumerate(turns, 1):
        if not isinstance(t, dict) or not isinstance(t.get("speaker"), str) or not isinstance(t.get("text"), str):
            raise SpecError(f"turn {i} needs string speaker and text")
        if not t["text"].strip() or len(t["text"]) > MAX_TURN_CHARS or len(t["speaker"]) > 40:
            raise SpecError(f"turn {i} is empty or too long")
        for pat in COARSE_ID:
            if pat.search(t["text"]) or pat.search(t["speaker"]):
                raise SpecError(f"turn {i} looks like it holds a real identifier; synthetic text must be invented")
    gt = spec.get("ground_truth", [])
    if not isinstance(gt, list):
        raise SpecError("ground_truth must be a list")
    for g in gt:
        if not (isinstance(g, dict) and isinstance(g.get("segment"), int) and 1 <= g["segment"] <= len(turns)
                and isinstance(g.get("code"), str) and CODE_RE.match(g["code"])):
            raise SpecError("each ground_truth item needs an integer segment in range and a code like trust_in_clinician")
    return persona, stage, turns, gt


def confine(out_dir, spec_path):
    root = os.path.realpath(os.getcwd())
    out = os.path.realpath(out_dir)
    if out == root or not (out + os.sep).startswith(root + os.sep):
        raise SpecError("--out-dir must be a folder inside the current project folder")
    if os.path.realpath(spec_path).startswith(out + os.sep):
        raise SpecError("--spec must not sit inside --out-dir")
    return out


def stamp(seconds):
    return f"[{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}]"


def write_new(path, text, force):
    mode = "w" if force else "x"
    try:
        with open(path, mode, encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    except FileExistsError:
        raise SpecError(f"{path} exists; pass --force to replace it")


def scaffold(args):
    persona, stage, turns, gt = validate_spec(load_json(args.spec))
    if not 60 <= args.wpm <= 260:
        raise SpecError("--wpm must be between 60 and 260")
    out = confine(args.out_dir, args.spec)
    os.makedirs(out, exist_ok=True)
    run = datetime.date.today().strftime("%Y%m%d") + "-" + secrets.token_hex(3)
    base = f"SYNTH_{run}_{persona}"
    seg = [{"id": f"SYN-{run}-{i:03d}", "n": i, **t} for i, t in enumerate(turns, 1)]
    lines = [f"# {WATERMARK}", "", f"Persona: {persona}. Stage: {stage}. Run: {run}.", ""]
    clock = 0
    for s in seg:
        words = len(s["text"].split())
        lines.append(f"{stamp(clock)} {s['id']} {s['speaker']}: {s['text']}")
        lines.append("")
        clock += max(2, round(words * 60 / args.wpm))
    lines.append(f"# END OF {WATERMARK}")
    md = "\n".join(lines) + "\n"
    session = {"generator": GENERATOR, "synthetic": True, "run": run, "persona_id": persona,
               "stage": stage, "watermark": WATERMARK, "segments": seg}
    key = {"generator": GENERATOR, "synthetic": True, "run": run,
           "note": "Ground truth written by the same model that wrote the text. Recall against it is circular for a model coder. Keep out of the coders' shared folder.",
           "ground_truth": [{"id": f"SYN-{run}-{g['segment']:03d}", "code": g["code"]} for g in gt]}
    files = {f"{base}.md": md,
             f"{base}.session.json": json.dumps(session, indent=1, ensure_ascii=False) + "\n",
             f"{base}.key.json": json.dumps(key, indent=1, ensure_ascii=False) + "\n"}
    manifest = {"generator": GENERATOR, "run": run, "date": datetime.date.today().isoformat(),
                "files": {n: sha256_bytes(c.encode("utf-8")) for n, c in files.items()}}
    files[f"SYNTH_{run}_{persona}.manifest.json"] = json.dumps(manifest, indent=1) + "\n"
    for name in files:
        if os.path.exists(os.path.join(out, name)) and not args.force:
            raise SpecError(f"{name} exists; pass --force to replace it")
    for name, content in files.items():
        write_new(os.path.join(out, name), content, args.force)
    print(f"wrote {len(files)} files for run {run} in {out}")
    return 0


def check(args):
    d = os.path.realpath(args.dir)
    manifests = sorted(n for n in os.listdir(d) if n.startswith("SYNTH_") and n.endswith(".manifest.json"))
    if not manifests:
        raise SpecError("no SYNTH_ manifest found: nothing here was scaffolded by this tool")
    bad = 0
    for m in manifests:
        man = load_json(os.path.join(d, m))
        if man.get("generator") != GENERATOR:
            print(f"REFUSED {m}: not written by {GENERATOR}")
            bad += 1
            continue
        for name, digest in man["files"].items():
            p = os.path.join(d, name)
            if os.path.basename(name) != name or not os.path.isfile(p):
                print(f"MISSING {name}")
                bad += 1
            elif sha256_bytes(open(p, "rb").read()) != digest:
                print(f"CHANGED {name}")
                bad += 1
            elif name.endswith(".md"):
                text = open(p, encoding="utf-8").read()
                if not text.startswith("# SYNTHETIC") or f"SYN-{man['run']}-" not in text:
                    print(f"WATERMARK OR SEGMENT IDS MISSING {name}")
                    bad += 1
    print("check failed" if bad else "check passed (hashes match; this does not prove the text is invented)")
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scaffold")
    s.add_argument("--spec", required=True)
    s.add_argument("--out-dir", required=True)
    s.add_argument("--wpm", type=int, default=140)
    s.add_argument("--force", action="store_true")
    c = sub.add_parser("check")
    c.add_argument("--dir", required=True)
    args = ap.parse_args(argv)
    try:
        return scaffold(args) if args.cmd == "scaffold" else check(args)
    except SpecError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

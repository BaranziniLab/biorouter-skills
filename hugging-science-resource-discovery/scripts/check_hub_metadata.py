#!/usr/bin/env python3
"""Apply the safety and fit gates to saved Hugging Face Hub metadata.

The input is a JSON file the person (or an anonymous read-only request) saved from
the Hub's model or dataset record, for example the body returned by
https://huggingface.co/api/models/<owner>/<name>. This script only reads that file.
It makes no network call, reads no token and downloads nothing.

Usage:
  python3 check_hub_metadata.py record.json [--kind model|dataset] [--json]
  python3 check_hub_metadata.py --selftest

Exit status: 0 when no gate is blocked, 1 when at least one gate is blocked,
2 for unreadable input or a record with no parseable file list. A warning does not change the status.
"""
import argparse
import json
import re
import sys

PICKLE_EXT = (".bin", ".pt", ".pth", ".pkl", ".pickle", ".ckpt", ".joblib", ".npy", ".npz")
SAFE_EXT = (".safetensors",)
OTHER_WEIGHT_EXT = (".gguf", ".onnx", ".h5", ".msgpack", ".tflite")
CODE_EXT = (".py", ".sh", ".ipynb")
OPEN_LICENCES = {
    "mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause", "cc0-1.0", "cc-by-4.0",
    "cc-by-3.0", "cc-by-2.0", "unlicense", "isc", "bsd", "afl-3.0", "mpl-2.0",
}


SIBLING_REPR = re.compile(r"rfilename\s*=\s*(?:'([^']*)'|\"([^\"]*)\")")


def files(rec):
    """File names from the siblings list. Accepts the API's dicts, bare name strings, and the
    str() of a huggingface_hub RepoSibling object (what json.dumps(default=str) writes)."""
    names = []
    for s in rec.get("siblings") or []:
        if isinstance(s, dict):
            n = s.get("rfilename")
        elif isinstance(s, str):
            m = SIBLING_REPR.search(s)
            n = (m.group(1) or m.group(2)) if m else s
        else:
            n = None
        if n:
            names.append(n)
    return names


def card_of(rec):
    """Card header as a dict, from cardData or the library's card_data spelling."""
    for key in ("cardData", "card_data"):
        c = rec.get(key)
        if isinstance(c, dict):
            return c
    return {}


def tags_of(rec):
    return [t for t in rec.get("tags") or [] if isinstance(t, str)]


def licence_of(rec):
    card = card_of(rec)
    lic = card.get("license")
    if isinstance(lic, list):
        lic = ", ".join(map(str, lic))
    if lic:
        return str(lic)
    for t in tags_of(rec):
        if t.startswith("license:"):
            return t.split(":", 1)[1]
    return None


def check(rec, kind):
    out = []

    def add(level, gate, msg):
        out.append({"level": level, "gate": gate, "message": msg})

    names = files(rec)
    if not names:
        raise ValueError("no parseable siblings list (file names) in the record; the weights and loading-script gates cannot run. Save the JSON body of the Hub API response, or build siblings as [{'rfilename': ...}]")
    low = [n.lower() for n in names]
    rid = rec.get("id") or rec.get("modelId") or "(no id)"
    sha = rec.get("sha")
    if sha and len(str(sha)) >= 40:
        add("info", "revision", f"pin this commit: {sha}")
    else:
        add("warn", "revision", "no full commit hash in the record; look it up and pin it before use")

    lic = licence_of(rec)
    if not lic:
        add("blocked", "licence", "no licence stated; do not recommend for reuse until the author states one")
    elif lic.lower() in ("other", "unknown"):
        add("warn", "licence", f"licence is '{lic}'; read the licence text in the repository before recommending")
    elif lic.lower() not in OPEN_LICENCES:
        add("warn", "licence", f"licence '{lic}' is not on the plain open list; check the terms against the intended use (non-commercial, research-only, or use restrictions)")
    else:
        add("info", "licence", f"licence {lic}; confirm it also covers the training data")

    gated = rec.get("gated")
    if gated:
        add("warn", "gated", f"gated ({gated}); the person must read and accept the terms on the Hub with their own account. Do not automate acceptance or pass a token")
    if rec.get("private") or rec.get("disabled"):
        add("blocked", "access", "record is private or disabled")

    if kind == "model":
        safe = [n for n, l in zip(names, low) if l.endswith(SAFE_EXT)]
        pickles = [n for n, l in zip(names, low) if l.endswith(PICKLE_EXT)]
        other = [n for n, l in zip(names, low) if l.endswith(OTHER_WEIGHT_EXT)]
        if safe:
            add("info", "weights", f"{len(safe)} safetensors file(s)")
            if pickles:
                add("info", "weights", "pickle-format files also present; download only the safetensors files with an explicit file pattern")
        elif pickles:
            add("blocked", "weights", "only pickle-based weight files (" + ", ".join(pickles[:3]) + "); loading them can run code. Look for a safetensors conversion, or load only after review in an isolated environment with weights_only loading")
        elif other:
            add("warn", "weights", "weights are in " + ", ".join(sorted({n.rsplit('.', 1)[-1] for n in other})) + "; confirm the runtime that reads them")
        else:
            add("warn", "weights", "no weight files listed in the record (the listing may be missing; re-read with file metadata)")
        auto_map = (rec.get("config") or {}).get("auto_map")
        code_files = [n for n, l in zip(names, low) if l.endswith(CODE_EXT)]
        if auto_map:
            add("blocked", "custom-code", "config declares auto_map, so loading needs trust_remote_code=True. Read every listed .py file at the pinned commit first; never set it for an unreviewed repository")
        elif code_files:
            add("warn", "custom-code", "repository carries code files (" + ", ".join(code_files[:4]) + "); do not execute them without review")
        card = card_of(rec)
        base = card.get("base_model") or [t.split(":")[-1] for t in tags_of(rec) if t.startswith("base_model:")]
        data = card.get("datasets") or [t.split(":", 1)[1] for t in tags_of(rec) if t.startswith("dataset:")]
        add("info" if base else "warn", "lineage", "base model: " + (str(base) if base else "not stated"))
        add("info" if data else "warn", "lineage", "training datasets: " + (str(data) if data else "not stated; contamination and leakage cannot be assessed from the card"))
    else:
        code_files = [n for n, l in zip(names, low) if l.endswith(".py")]
        if code_files:
            add("blocked", "loading-script", "dataset ships Python file(s) (" + ", ".join(code_files[:3]) + "); do not run a dataset loading script. Use a data-only revision (Parquet, CSV, JSON) or the converted Parquet branch")
        data_files = [n for n, l in zip(names, low) if l.endswith((".parquet", ".csv", ".tsv", ".json", ".jsonl", ".arrow", ".txt", ".zip", ".gz", ".tar"))]
        add("info" if data_files else "warn", "files", f"{len(data_files)} data file(s) listed")
        if any(l.endswith((".zip", ".tar", ".gz")) for l in low):
            add("warn", "archives", "archives present; hash them before extracting and extract into a folder you created for this purpose")
        card = card_of(rec)
        if not card:
            add("warn", "card", "no structured card metadata; provenance and consent cannot be assessed")
    add("info", "id", f"checked {rid}")
    return out


def render(rid, results):
    print(f"Gate results for {rid}")
    for r in results:
        print(f"  [{r['level'].upper():7}] {r['gate']}: {r['message']}")
    blocked = sum(r["level"] == "blocked" for r in results)
    warns = sum(r["level"] == "warn" for r in results)
    print(f"  {blocked} blocked, {warns} warning(s)")


def selftest():
    good = {"id": "invented-lab/good-model", "sha": "a" * 40, "gated": False,
            "tags": ["license:mit", "dataset:invented-lab/cells", "base_model:invented-lab/base"],
            "cardData": {"license": "mit"},
            "siblings": [{"rfilename": "model.safetensors"}, {"rfilename": "config.json"}]}
    assert not any(r["level"] == "blocked" for r in check(good, "model"))
    pk = {"id": "x/pickle", "sha": "b" * 40, "cardData": {"license": "apache-2.0"},
          "siblings": [{"rfilename": "pytorch_model.bin"}]}
    assert any(r["gate"] == "weights" and r["level"] == "blocked" for r in check(pk, "model"))
    rc = {"id": "x/code", "sha": "c" * 40, "cardData": {"license": "mit"},
          "config": {"auto_map": {"AutoModel": "modeling_x.X"}},
          "siblings": [{"rfilename": "model.safetensors"}, {"rfilename": "modeling_x.py"}]}
    assert any(r["gate"] == "custom-code" and r["level"] == "blocked" for r in check(rc, "model"))
    nolic = {"id": "x/nolic", "siblings": [{"rfilename": "m.safetensors"}]}
    res = check(nolic, "model")
    assert any(r["gate"] == "licence" and r["level"] == "blocked" for r in res)
    assert any(r["gate"] == "revision" and r["level"] == "warn" for r in res)
    gated = {"id": "x/g", "sha": "d" * 40, "gated": "manual", "cardData": {"license": "other"},
             "siblings": [{"rfilename": "m.safetensors"}]}
    res = check(gated, "model")
    assert any(r["gate"] == "gated" for r in res)
    ds = {"id": "x/data", "sha": "e" * 40, "cardData": {"license": "cc-by-4.0"},
          "siblings": [{"rfilename": "data.py"}, {"rfilename": "train.parquet"}]}
    assert any(r["gate"] == "loading-script" and r["level"] == "blocked" for r in check(ds, "dataset"))
    # the library-object path: str(RepoSibling) entries and a card_data key
    lib = {"id": "x/lib", "sha": "f" * 40, "card_data": {"license": "mit"},
           "siblings": ["RepoSibling(rfilename='pytorch_model.bin', size=10, blob_id=None, lfs=None)"]}
    assert any(r["gate"] == "weights" and r["level"] == "blocked" for r in check(lib, "model"))
    assert not any(r["gate"] == "licence" and r["level"] == "blocked" for r in check(lib, "model"))
    # no usable file list must refuse, not pass
    for bad in ({"id": "x/none"}, {"id": "x/e", "siblings": [{"size": 1}, 7]}):
        try:
            check(bad, "model")
        except ValueError:
            pass
        else:
            raise AssertionError("an empty file list was accepted")
    print("selftest ok")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("record", nargs="?")
    p.add_argument("--kind", choices=["model", "dataset"], default="model")
    p.add_argument("--json", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        return selftest()
    if not a.record:
        p.error("give a saved record file, or --selftest")
    try:
        with open(a.record, encoding="utf-8") as fh:
            rec = json.load(fh)
        if not isinstance(rec, dict):
            raise ValueError("top level is not an object")
    except (OSError, ValueError) as e:
        print(f"cannot read {a.record}: {e}", file=sys.stderr)
        return 2
    try:
        res = check(rec, a.kind)
    except ValueError as e:
        print(f"cannot check {a.record}: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        render(rec.get("id") or rec.get("modelId") or a.record, res)
    return 1 if any(r["level"] == "blocked" for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())

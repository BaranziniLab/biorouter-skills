#!/usr/bin/env python3
"""Orient variant records on one effect allele and call replication between datasets.

Reads one JSON file (variant-phewas.input.v1), writes JSON to standard output.
No network, no other file is read. Exit 0: a result was written. Exit 2: invalid input.
Pairwise verdicts for every independent pair, plus an all-biobanks class when three or more
datasets are given and none of them shares participants. Outcomes whose row is
source_file_not_readable in either dataset are left out of the shared count.
Written for Biorouter (Apache-2.0). Research use only.
"""
import argparse
import json
import math
import sys
from itertools import combinations

COMPLEMENT_PAIRS = ({"A", "T"}, {"C", "G"})
VALUED = {"ok", "low_confidence"}
OTHER_STATUS = {
    "not_tested_in_outcome", "absent_in_dataset", "allele_mismatch", "build_unmappable",
    "dataset_unreachable", "source_file_missing", "record_unparsable",
    "above_api_reporting_threshold", "not_queried", "source_file_not_readable",
}
ALLOWED_STATUS = VALUED | OTHER_STATUS
BASES = set("ACGT")
MAX_DATASETS = 12
MAX_RECORDS = 200000


class InvalidInput(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise InvalidInput(msg)


def number(x, name, positive=False):
    need(isinstance(x, (int, float)) and not isinstance(x, bool), f"{name} must be a number")
    need(math.isfinite(x), f"{name} must be finite")
    if positive:
        need(x > 0, f"{name} must be above zero")
    return float(x)


def allele(x, name):
    need(isinstance(x, str) and x.upper() in BASES, f"{name} must be one of A, C, G, T")
    return x.upper()


def orient(rec, eff_ref, eff_alt, where):
    """Return the oriented fields for one valued record."""
    ref, alt = allele(rec.get("ref"), where + ".ref"), allele(rec.get("alt"), where + ".alt")
    beta = number(rec.get("beta"), where + ".beta")
    se = number(rec.get("se"), where + ".se", positive=True)
    p = number(rec.get("p"), where + ".p")
    need(0.0 <= p <= 1.0, where + ".p must be in [0, 1]")
    if (ref, alt) == (eff_ref, eff_alt):
        return {"beta": beta, "se": se, "p": p, "orientation": "same"}
    if (ref, alt) == (eff_alt, eff_ref):
        if {ref, alt} in COMPLEMENT_PAIRS:
            return {"beta": None, "se": se, "p": p, "orientation": "direction_withheld",
                    "reason": "swapped and strand-ambiguous"}
        return {"beta": -beta, "se": se, "p": p, "orientation": "allele_flip_applied"}
    return {"beta": None, "se": None, "p": None, "orientation": "allele_mismatch"}


def sign(x):
    return 1 if x > 0 else (-1 if x < 0 else 0)


def verdict(a, b, thr):
    """a and b are outcome rows of two datasets, both carrying the key."""
    for r in (a, b):
        if r is None:
            return "not_read_in_one"
        if r["status"] == "low_confidence":
            return "low_confidence_in_one"
        if r["status"] != "ok" or r.get("orientation") == "allele_mismatch":
            return "not_read_in_one" if r["status"] != "not_tested_in_outcome" else "not_tested_in_one"
    sa, sb = a["p"] < thr, b["p"] < thr
    if sa and sb:
        if a["beta"] is None or b["beta"] is None:
            return "significant_in_both_direction_withheld"
        return "replicates" if sign(a["beta"]) == sign(b["beta"]) and sign(a["beta"]) != 0 else "discordant"
    if sa or sb:
        s = a if sa else b
        o = b if sa else a
        if s["beta"] is None or o["beta"] is None:
            return "significant_in_one_only_direction_not_shared"
        return "same_direction_significant_in_one_only" if sign(s["beta"]) == sign(o["beta"]) else "significant_in_one_only_direction_not_shared"
    return "null_in_both"


def multi_verdict(rows):
    """One verdict over the rows of every dataset for one outcome key (all-biobanks class)."""
    for r in rows:
        if r["status"] == "low_confidence":
            return "low_confidence_in_one"
        if r["status"] == "not_tested_in_outcome":
            return "not_tested_in_one"
        if r["status"] != "ok" or r.get("orientation") == "allele_mismatch":
            return "not_read_in_one"
    return None


def all_verdict(rows, thr):
    v = multi_verdict(rows)
    if v:
        return v
    sig = [r["p"] < thr for r in rows]
    if all(sig):
        if any(r["beta"] is None for r in rows):
            return "significant_in_all_direction_withheld"
        signs = {sign(r["beta"]) for r in rows}
        return "replicates_in_all" if signs in ({1}, {-1}) else "discordant"
    if any(sig):
        return "significant_in_some_only"
    return "null_in_all"


def readable(data, did, key):
    """True when the dataset's row for this outcome is not a source_file_not_readable row."""
    return data[did]["rows"][key]["status"] != "source_file_not_readable"


def run(doc):
    need(isinstance(doc, dict) and doc.get("schema") == "variant-phewas.input.v1", "schema must be variant-phewas.input.v1")
    v = doc.get("variant")
    need(isinstance(v, dict), "variant is required")
    eff_ref, eff_alt = allele(v.get("ref"), "variant.ref"), allele(v.get("alt"), "variant.alt")
    need(eff_ref != eff_alt, "variant ref and alt must differ")
    dss = doc.get("datasets")
    need(isinstance(dss, list) and 1 <= len(dss) <= MAX_DATASETS, f"datasets must be a list of 1 to {MAX_DATASETS}")
    total = 0
    data = {}
    for i, d in enumerate(dss):
        where = f"datasets[{i}]"
        need(isinstance(d, dict), where + " must be an object")
        did = d.get("id")
        need(isinstance(did, str) and did and did not in data, where + ".id must be a unique non-empty string")
        samples = d.get("samples")
        need(isinstance(samples, list) and samples and all(isinstance(s, str) and s for s in samples), where + ".samples must list participant groups")
        cat = d.get("catalog")
        need(isinstance(cat, list) and all(isinstance(k, str) and k for k in cat) and len(set(cat)) == len(cat), where + ".catalog must be a list of unique outcome keys")
        recs = d.get("records")
        need(isinstance(recs, list), where + ".records must be a list")
        total += len(recs)
        need(total <= MAX_RECORDS, f"more than {MAX_RECORDS} records")
        rows = {}
        for j, r in enumerate(recs):
            rw = f"{where}.records[{j}]"
            need(isinstance(r, dict), rw + " must be an object")
            key, st = r.get("outcome_key"), r.get("status")
            need(isinstance(key, str) and key in cat, rw + ".outcome_key must be in the dataset catalog")
            need(key not in rows, rw + ".outcome_key appears twice")
            need(st in ALLOWED_STATUS, rw + ".status is not a known status")
            row = {"outcome_key": key, "status": st}
            if st in VALUED:
                row.update(orient(r, eff_ref, eff_alt, rw))
            rows[key] = row
        # every catalog outcome is exactly one row: a missing one is not_queried, never a null
        for k in cat:
            rows.setdefault(k, {"outcome_key": k, "status": "not_queried"})
        data[did] = {"samples": set(samples), "catalog": set(cat), "rows": rows}

    out = {"schema": "variant-phewas.output.v1", "effect_allele": eff_alt, "research_use_only": True,
           "datasets": {}, "pairs": [], "excluded_pairs": []}
    for did, d in data.items():
        counts = {}
        for r in d["rows"].values():
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        out["datasets"][did] = {"rows": [d["rows"][k] for k in sorted(d["rows"])], "status_counts": counts}
    for x, y in combinations(data, 2):
        shared_groups = sorted(data[x]["samples"] & data[y]["samples"])
        if shared_groups:
            out["excluded_pairs"].append({"pair": [x, y], "reason": "not_independent", "shared_groups": shared_groups})
            continue
        keys = sorted(k for k in data[x]["catalog"] & data[y]["catalog"] if readable(data, x, k) and readable(data, y, k))
        n = len(keys)
        if n == 0:
            out["pairs"].append({"pair": [x, y], "n_shared": 0, "threshold": None, "verdicts": {}})
            continue
        thr = 0.05 / n
        vs = {k: verdict(data[x]["rows"].get(k), data[y]["rows"].get(k), thr) for k in keys}
        out["pairs"].append({"pair": [x, y], "n_shared": n, "threshold": thr, "verdicts": vs})
    # all-biobanks class (rule 4): only when three or more datasets are present and no pair shares participants
    if len(data) >= 3:
        if out["excluded_pairs"]:
            out["all_biobanks"] = {"computed": False, "reason": "not_independent_pairs_present",
                                   "excluded_pairs": [e["pair"] for e in out["excluded_pairs"]]}
        else:
            ids = list(data)
            keys = sorted(k for k in set.intersection(*(data[i]["catalog"] for i in ids))
                          if all(readable(data, i, k) for i in ids))
            n = len(keys)
            if n == 0:
                out["all_biobanks"] = {"computed": True, "datasets": ids, "n_shared": 0, "threshold": None, "verdicts": {}}
            else:
                thr = 0.05 / n
                out["all_biobanks"] = {"computed": True, "datasets": ids, "n_shared": n, "threshold": thr,
                                       "verdicts": {k: all_verdict([data[i]["rows"][k] for i in ids], thr) for k in keys}}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(allow_abbrev=False, description=__doc__.splitlines()[0])
    ap.add_argument("--input", required=True, help="path of one JSON input file")
    args = ap.parse_args(argv)
    try:
        with open(args.input, "r", encoding="utf-8") as fh:
            raw = fh.read(32 * 1024 * 1024 + 1)
        need(len(raw) <= 32 * 1024 * 1024, "input is larger than 32 MiB")
        doc = json.loads(raw, parse_constant=lambda c: (_ for _ in ()).throw(InvalidInput("NaN or Infinity in input")))
        result = run(doc)
    except (OSError, ValueError, InvalidInput, RecursionError) as e:
        print(json.dumps({"error": "invalid input", "detail": str(e)[:200]}), file=sys.stderr)
        return 2
    json.dump(result, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

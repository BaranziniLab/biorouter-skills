#!/usr/bin/env python3
"""Self-test of orient_and_compare.py on invented records. Prints PASS or exits 1."""
import copy
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import orient_and_compare as oc  # noqa: E402


def doc(a_recs, b_recs, a_samples=("g1",), b_samples=("g2",), cat=("K1", "K2"), eff=("C", "T")):
    return {"schema": "variant-phewas.input.v1", "variant": {"ref": eff[0], "alt": eff[1]},
            "datasets": [{"id": "A", "samples": list(a_samples), "catalog": list(cat), "records": a_recs},
                         {"id": "B", "samples": list(b_samples), "catalog": list(cat), "records": b_recs}]}


def rec(key, beta, p, ref="C", alt="T", se=0.05, status="ok"):
    return {"outcome_key": key, "status": status, "ref": ref, "alt": alt, "beta": beta, "se": se, "p": p}


def rejects(d):
    try:
        oc.run(d)
    except oc.InvalidInput:
        return True
    return False


def verdicts(d):
    return oc.run(d)["pairs"][0]["verdicts"]


def main():
    # same order kept, swapped negated, palindromic swapped withheld, other alleles mismatch
    assert oc.orient(rec("k", 0.3, 0.1), "C", "T", "x")["beta"] == 0.3
    r = oc.orient(rec("k", 0.3, 0.1, ref="T", alt="C"), "C", "T", "x")
    assert r["beta"] == -0.3 and r["orientation"] == "allele_flip_applied"
    r = oc.orient(rec("k", 0.3, 0.1, ref="T", alt="A"), "A", "T", "x")
    assert r["beta"] is None and r["orientation"] == "direction_withheld" and r["p"] == 0.1
    r = oc.orient(rec("k", 0.3, 0.1, ref="G", alt="A"), "C", "T", "x")
    assert r["orientation"] == "allele_mismatch" and r["beta"] is None
    # a same-order palindromic record is kept (order decides when sources share a strand)
    assert oc.orient(rec("k", 0.3, 0.1, ref="A", alt="T"), "A", "T", "x")["beta"] == 0.3

    # threshold is 0.05 / outcomes both catalogs carry: p just below and just above 0.025 for n=2
    res = oc.run(doc([rec("K1", 0.2, 0.0249), rec("K2", 0.0, 0.9)], [rec("K1", 0.2, 0.0249), rec("K2", 0.0, 0.9)]))
    assert res["pairs"][0]["n_shared"] == 2 and abs(res["pairs"][0]["threshold"] - 0.025) < 1e-15
    assert res["pairs"][0]["verdicts"]["K1"] == "replicates" and res["pairs"][0]["verdicts"]["K2"] == "null_in_both"
    v = verdicts(doc([rec("K1", 0.2, 0.0251), rec("K2", 0.0, 0.9)], [rec("K1", 0.2, 0.0249), rec("K2", 0.0, 0.9)]))
    assert v["K1"] == "same_direction_significant_in_one_only"
    # swapped record is re-signed before comparing, so opposite stored signs still replicate
    v = verdicts(doc([rec("K1", 0.2, 1e-9), rec("K2", 0, 0.5)], [rec("K1", -0.2, 1e-9, ref="T", alt="C"), rec("K2", 0, 0.5)]))
    assert v["K1"] == "replicates"
    # discordant
    v = verdicts(doc([rec("K1", 0.2, 1e-9), rec("K2", 0, 0.5)], [rec("K1", -0.2, 1e-9), rec("K2", 0, 0.5)]))
    assert v["K1"] == "discordant"
    # an outage is never a null; a low-confidence row is never compared; a missing row is not_queried
    v = verdicts(doc([rec("K1", 0.2, 1e-9), rec("K2", 0, 0.5)], [{"outcome_key": "K1", "status": "dataset_unreachable"}, rec("K2", 0, 0.5, status="low_confidence")]))
    assert v["K1"] == "not_read_in_one" and v["K2"] == "low_confidence_in_one"
    v = verdicts(doc([rec("K1", 0.2, 1e-9)], [rec("K1", 0.2, 1e-9)]))
    assert v["K2"] == "not_read_in_one"
    v = verdicts(doc([rec("K1", 0.2, 1e-9), {"outcome_key": "K2", "status": "not_tested_in_outcome"}], [rec("K1", 0.2, 1e-9), rec("K2", 0, 0.5)]))
    assert v["K2"] == "not_tested_in_one"
    # withheld direction cannot replicate
    v = verdicts(doc([rec("K1", 0.2, 1e-9, ref="A", alt="T"), rec("K2", 0, 0.5, ref="A", alt="T")],
                     [rec("K1", 0.2, 1e-9, ref="T", alt="A"), rec("K2", 0, 0.5, ref="T", alt="A")], eff=("A", "T")))
    assert v["K1"] == "significant_in_both_direction_withheld"
    # shared participants: no verdict at all
    res = oc.run(doc([rec("K1", 0.2, 1e-9)], [rec("K1", 0.2, 1e-9)], a_samples=("g1", "g9"), b_samples=("g9",), cat=("K1",)))
    assert res["pairs"] == [] and res["excluded_pairs"][0]["reason"] == "not_independent" and res["excluded_pairs"][0]["shared_groups"] == ["g9"]
    # the denominator counts both catalogs, not what was read
    d = doc([rec("K1", 0.2, 1e-9)], [rec("K1", 0.2, 1e-9)], cat=("K1", "K2", "K3", "K4"))
    assert abs(oc.run(d)["pairs"][0]["threshold"] - 0.05 / 4) < 1e-15

    # invalid input is refused, never repaired
    base = doc([rec("K1", 0.2, 0.01), rec("K2", 0, 0.5)], [rec("K1", 0.2, 0.01), rec("K2", 0, 0.5)])
    def mut(f):
        d = copy.deepcopy(base); f(d); return d
    bad = [
        mut(lambda d: d["datasets"][0]["records"][0].update(p=1.5)),
        mut(lambda d: d["datasets"][0]["records"][0].update(p=-0.1)),
        mut(lambda d: d["datasets"][0]["records"][0].update(se=0)),
        mut(lambda d: d["datasets"][0]["records"][0].update(se=-1)),
        mut(lambda d: d["datasets"][0]["records"][0].update(beta=True)),
        mut(lambda d: d["datasets"][0]["records"][0].update(beta="0.2")),
        mut(lambda d: d["datasets"][0]["records"][0].update(beta=float("nan"))),
        mut(lambda d: d["datasets"][0]["records"][0].update(status="mystery")),
        mut(lambda d: d["datasets"][0]["records"][0].update(outcome_key="ZZ")),
        mut(lambda d: d["datasets"][0]["records"][0].update(ref="N")),
        mut(lambda d: d["datasets"][0]["records"].append(rec("K1", 0.1, 0.1))),
        mut(lambda d: d["datasets"][1].update(id="A")),
        mut(lambda d: d["datasets"][0].update(samples=[])),
        mut(lambda d: d["variant"].update(alt="C")),
        mut(lambda d: d.update(schema="other")),
        mut(lambda d: d["datasets"][0]["records"][0].pop("se")),
    ]
    for i, d in enumerate(bad):
        assert rejects(d), f"invalid input {i} was accepted"

    # source_file_not_readable rows stay outside the denominator (invented keys k1 to k4)
    nr = doc([rec("k1", 0.2, 1e-9), {"outcome_key": "k2", "status": "source_file_not_readable"},
              {"outcome_key": "k3", "status": "source_file_not_readable"}, rec("k4", 0.1, 0.5)],
             [rec("k1", 0.3, 1e-9), rec("k2", 0.1, 0.4), rec("k3", 0.1, 0.4), rec("k4", 0.1, 0.6)],
             cat=("k1", "k2", "k3", "k4"))
    pr = oc.run(nr)["pairs"][0]
    assert pr["n_shared"] == 2 and abs(pr["threshold"] - 0.025) < 1e-15 and sorted(pr["verdicts"]) == ["k1", "k4"]

    # all-biobanks class: three independent datasets, own threshold over outcomes all share
    def ds(i, recs, cat):
        return {"id": i, "samples": ["g" + i], "catalog": list(cat), "records": recs}
    tri = {"schema": "variant-phewas.input.v1", "variant": {"ref": "C", "alt": "T"}, "datasets": [
        ds("A", [rec("k1", 0.2, 1e-9), rec("k2", 0.2, 0.5)], ("k1", "k2", "k3")),
        ds("B", [rec("k1", 0.3, 1e-9), rec("k2", 0.1, 0.4)], ("k1", "k2", "k3")),
        ds("C", [rec("k1", 0.1, 1e-9), rec("k2", 0.1, 0.4)], ("k1", "k2"))]}
    ab = oc.run(tri)["all_biobanks"]
    assert ab["computed"] and ab["n_shared"] == 2 and abs(ab["threshold"] - 0.025) < 1e-15
    assert ab["verdicts"] == {"k1": "replicates_in_all", "k2": "null_in_all"}
    tri["datasets"][2]["records"][0] = rec("k1", -0.1, 1e-9)
    assert oc.run(tri)["all_biobanks"]["verdicts"]["k1"] == "discordant"
    tri["datasets"][2]["samples"] = ["gA"]
    ab = oc.run(tri)["all_biobanks"]
    assert ab["computed"] is False and ab["reason"] == "not_independent_pairs_present"
    assert "all_biobanks" not in oc.run(nr)

    # the example file runs through the command line and gives the documented result
    ex = os.path.join(HERE, "..", "examples", "invented_records.json")
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "orient_and_compare.py"), "--input", ex], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    ab = [x for x in out["pairs"] if x["pair"] == ["A", "B"]][0]
    assert ab["verdicts"]["ICD10:X10"] == "replicates" and ab["verdicts"]["ICD10:X30"] == "not_read_in_one"
    assert ab["verdicts"]["ICD10:X20"] == "null_in_both" and abs(ab["threshold"] - 0.05 / 3) < 1e-15
    assert {tuple(x["pair"]) for x in out["excluded_pairs"]} == {("A", "C")}
    bad_run = subprocess.run([sys.executable, "-I", os.path.join(HERE, "orient_and_compare.py"), "--input", os.path.join(HERE, "nope.json")], capture_output=True, text=True)
    assert bad_run.returncode == 2
    print("PASS")


if __name__ == "__main__":
    main()

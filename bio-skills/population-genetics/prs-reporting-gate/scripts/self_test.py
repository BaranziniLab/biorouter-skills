#!/usr/bin/env python3
"""Self-test for prs_reporting_gate.py on invented evidence. Written for Biorouter (Apache-2.0).

    python3 -I self_test.py

Prints PASS and exits 0, or names the first failing case and exits 1. Uses only its own folder's
files, a throwaway folder for the file cases, and no network.
"""
import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("prs_reporting_gate", os.path.join(HERE, "prs_reporting_gate.py"))
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

BASE = json.load(open(os.path.join(HERE, "..", "examples", "supported.json")))
failures = []


def check(label, got, want):
    if got != want:
        failures.append("%s: got %r, wanted %r" % (label, got, want))


def mutate(path, value):
    doc = copy.deepcopy(BASE)
    node = doc
    keys = path.split(".")
    for key in keys[:-1]:
        node = node[int(key)] if isinstance(node, list) else node[key]
    last = keys[-1]
    if isinstance(node, list):
        node[int(last)] = value
    else:
        node[last] = value
    return doc


check("baseline", gate.decide(copy.deepcopy(BASE))["status"], "SUPPORTED")

# (path, new value, expected status, expected primary reason)
CASES = [
    ("score.weight_type", None, "ABSTAIN", "SCORE_FORMAT_UNVERIFIED"),
    ("score.weight_type", "multiplicative", "ABSTAIN", "UNSUPPORTED_SCORE_FORMAT"),
    ("genotype.build", "NCBI36", "ABSTAIN", "BUILD_UNRESOLVED"),
    ("genotype.build", None, "ABSTAIN", "BUILD_UNRESOLVED"),
    ("harmonisation.allele_mismatch_fraction", 0.051, "ABSTAIN", "ALLELE_HARMONIZATION_FAILED"),
    ("harmonisation.allele_mismatch_fraction", None, "ABSTAIN", "ALLELE_HARMONIZATION_FAILED"),
    ("harmonisation.scoreability_r", 0.899, "ABSTAIN", "LOW_SCOREABILITY"),
    ("harmonisation.scoreability_r", None, "ABSTAIN", "SCOREABILITY_UNVERIFIED"),
    ("ancestry.status", "INTERMEDIATE", "RAW_ONLY", "TARGET_REFERENCE_UNRESOLVED"),
    ("ancestry.n_sites", 199, "RAW_ONLY", "TARGET_REFERENCE_UNRESOLVED"),
    ("ancestry.stability", 0.949, "RAW_ONLY", "TARGET_REFERENCE_UNRESOLVED"),
    ("ancestry.group", "OCE", "RAW_ONLY", "TARGET_REFERENCE_UNRESOLVED"),
    ("evaluation.units.0.ci_lower", 0.5, "RAW_ONLY", "NO_RELEVANT_EVALUATION"),
    ("evaluation.units.0.n", None, "RAW_ONLY", "NO_RELEVANT_EVALUATION"),
    ("evaluation.units.0.ci_upper", None, "RAW_ONLY", "NO_RELEVANT_EVALUATION"),
    ("evaluation.units.0.single_ancestry", False, "RAW_ONLY", "NO_RELEVANT_EVALUATION"),
    ("evaluation.units.0.group", "AFR", "RAW_ONLY", "NO_RELEVANT_EVALUATION"),
    ("evaluation.units.0.null", 0.0, "RAW_ONLY", "NO_RELEVANT_EVALUATION"),
    ("evaluation.units.0.null", -1, "RAW_ONLY", "NO_RELEVANT_EVALUATION"),
    ("evaluation.units.0.null", 0.4, "RAW_ONLY", "NO_RELEVANT_EVALUATION"),
    ("evaluation.units.0.metric", None, "RAW_ONLY", "NO_RELEVANT_EVALUATION"),
    ("evaluation.units.0.metric", "MADE_UP", "RAW_ONLY", "NO_RELEVANT_EVALUATION"),
    ("evaluation.units.0.metric", "R2", "RAW_ONLY", "NO_RELEVANT_EVALUATION"),
    ("overlap.evaluation_vs_development", "partial", "RAW_ONLY", "EVALUATION_OVERLAPS_DEVELOPMENT"),
    ("overlap.evaluation_vs_development", None, "RAW_ONLY", "OVERLAP_UNVERIFIED"),
    ("overlap.person_in_development", "full", "RAW_ONLY", "PERSON_IN_DEVELOPMENT_SAMPLE"),
    ("overlap.person_in_development", None, "RAW_ONLY", "OVERLAP_UNVERIFIED"),
    ("reference.available", False, "RAW_ONLY", "REFERENCE_DISTRIBUTION_UNAVAILABLE"),
    ("reference.n", 0, "RAW_ONLY", "REFERENCE_DISTRIBUTION_UNAVAILABLE"),
    ("reference.group", "AFR", "RAW_ONLY", "REFERENCE_DISTRIBUTION_UNAVAILABLE"),
    ("reference.sensitive", True, "RAW_ONLY", "REFERENCE_SENSITIVE"),
    ("reference.sensitive", None, "RAW_ONLY", "REFERENCE_SENSITIVITY_UNVERIFIED"),
]
for path, value, status, reason in CASES:
    out = gate.decide(mutate(path, value))
    check("%s=%r status" % (path, value), out["status"], status)
    check("%s=%r reason" % (path, value), out["primary_reason"], reason)

# Boundary values pass: the limits are inclusive.
for path, value in (("harmonisation.allele_mismatch_fraction", 0.05), ("harmonisation.scoreability_r", 0.9),
                    ("ancestry.n_sites", 200), ("ancestry.stability", 0.95)):
    check("boundary %s" % path, gate.decide(mutate(path, value))["status"], "SUPPORTED")

# Sex-specific scores.
doc = mutate("score.sex_specific", "female")
check("sex match", gate.decide(doc)["status"], "SUPPORTED")
doc["person"]["sex"] = "male"
check("sex mismatch", (gate.decide(doc)["status"], gate.decide(doc)["primary_reason"]), ("ABSTAIN", "SEX_POPULATION_MISMATCH"))
doc["person"]["sex"] = None
check("sex unknown", (gate.decide(doc)["status"], gate.decide(doc)["primary_reason"]), ("RAW_ONLY", "SEX_NOT_PROVIDED"))

# The most severe failure decides the status: an ABSTAIN rule beats any number of RAW_ONLY rules.
doc = mutate("ancestry.status", "UNRESOLVED")
doc["genotype"]["build"] = "hg19"
out = gate.decide(doc)
check("severity order", (out["status"], out["primary_reason"]), ("ABSTAIN", "BUILD_UNRESOLVED"))

# Invalid inputs are ABSTAIN, never an exception and never a pass.
INVALID = [
    ("not an object", []),
    ("wrong schema", mutate("schema", "other")),
    ("missing block", {k: v for k, v in BASE.items() if k != "ancestry"}),
    ("bool as number", mutate("harmonisation.scoreability_r", True)),
    ("string as number", mutate("ancestry.stability", "0.99")),
    ("r above one", mutate("harmonisation.scoreability_r", 1.5)),
    ("negative count", mutate("ancestry.n_sites", -1)),
    ("units not a list", mutate("evaluation.units", {"group": "EUR"})),
    ("unit not an object", mutate("evaluation.units", [1])),
    ("bad overlap word", mutate("overlap.person_in_development", "maybe")),
    ("bad sex", mutate("person.sex", "unknown")),
    ("inverted interval", mutate("evaluation.units.0.ci_lower", 0.7)),
    ("zero unit n", mutate("evaluation.units.0.n", 0)),
    ("string unit n", mutate("evaluation.units.0.n", "x")),
    ("bool unit n", mutate("evaluation.units.0.n", True)),
    ("n_matched above n_variants", mutate("harmonisation.n_matched", 5000)),
    ("huge int scoreability_r", mutate("harmonisation.scoreability_r", 10 ** 400)),
    ("huge int stability", mutate("ancestry.stability", 10 ** 400)),
    ("huge int unit null", mutate("evaluation.units.0.null", 10 ** 400)),
]
for label, doc in INVALID:
    out = gate.decide(doc)
    check("invalid: " + label, (out["status"], out["primary_reason"]), ("ABSTAIN", "INVALID_INPUT"))
    check("invalid claims: " + label, out["allowed_claims"], {"raw_score": False, "percentile_and_standardised_score": False,
                                                                 "absolute_risk": False, "clinical_use": False})

# Claims never allow absolute risk or clinical use, whatever the status.
for status in ("SUPPORTED", "RAW_ONLY", "ABSTAIN"):
    claims = gate.claims(status)
    check("never absolute risk " + status, (claims["absolute_risk"], claims["clinical_use"]), (False, False))

# File cases through the command line.
script = os.path.join(HERE, "prs_reporting_gate.py")
with tempfile.TemporaryDirectory() as tmp:
    def run(name, text, extra=()):
        path = os.path.join(tmp, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return subprocess.run([sys.executable, "-I", script, "--input", path, *extra], capture_output=True, text=True)

    good = json.dumps(BASE)
    r = run("ok.json", good)
    check("cli supported", (r.returncode, json.loads(r.stdout)["status"]), (0, "SUPPORTED"))
    for label, text in (("nan", good.replace("0.97", "NaN")), ("infinity", good.replace("0.97", "Infinity")),
                        ("duplicate key", good.replace('"person"', '"score": {}, "person"', 1)),
                        ("truncated", good[:40]), ("deep nesting", "[" * 100000), ("empty", "")):
        r = run(label.replace(" ", "_") + ".json", text)
        check("cli " + label, (r.returncode, json.loads(r.stdout)["primary_reason"]), (0, "INVALID_INPUT"))
    r = subprocess.run([sys.executable, "-I", script, "--input", os.path.join(tmp, "missing.json")], capture_output=True, text=True)
    check("cli missing file", (r.returncode, r.stdout), (2, ""))
    out_path = os.path.join(tmp, "decision.json")
    r = run("ok2.json", good, ("--output", out_path))
    check("cli output file", (r.returncode, r.stdout, json.load(open(out_path))["status"]), (0, "", "SUPPORTED"))
    r = run("ok3.json", good, ("--output", out_path))
    check("cli refuses to overwrite", (r.returncode, os.path.getsize(out_path) > 0), (2, True))

for name in sorted(os.listdir(os.path.join(HERE, "..", "examples"))):
    doc = json.load(open(os.path.join(HERE, "..", "examples", name)))
    want = {"supported.json": "SUPPORTED", "raw_only_intermediate_ancestry.json": "RAW_ONLY",
            "abstain_sparse_genotype.json": "ABSTAIN"}[name]
    check("example " + name, gate.decide(doc)["status"], want)

if failures:
    print("FAIL")
    print("\n".join(failures))
    sys.exit(1)
print("PASS")

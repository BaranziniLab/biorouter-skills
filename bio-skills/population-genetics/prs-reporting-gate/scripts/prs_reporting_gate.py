#!/usr/bin/env python3
"""Reporting gate for ONE polygenic score result and ONE person.

Written for Biorouter (Apache-2.0). The rule order, the reason codes and the numeric limits follow the
PRS applicability gate of ClawBio/ClawBio (MIT, see LICENSE-UPSTREAM); the sample-overlap rules are
added here. Standard library only, no network, no randomness, no genotype in the input.

    python3 -I prs_reporting_gate.py --input evidence.json [--output decision.json]

Exit status 0 whenever a decision was written, ABSTAIN included. Exit status 2 means a usage error or an
unreadable input file, and nothing is written.

Research software, not a medical device. SUPPORTED means a percentile may be shown with its limits.
It never means an absolute risk and never means clinical use.
"""
import argparse
import json
import math
import sys

SCHEMA = "prs-reporting-gate.input.v1"
GROUPS = ("AFR", "AMR", "EAS", "EUR", "SAS")
MAX_INPUT_BYTES = 1_000_000

# Limits. Fixed before any person is seen; the script has no option to change them.
MAX_MISMATCH = 0.05      # located variants whose alleles cannot be reconciled
MIN_R = 0.90             # correlation of the computable score with the complete published score
MIN_SITES = 200          # sites used to place the person in a reference group
MIN_STABILITY = 0.95     # share of resamples that place the person in the same group

DISCLAIMER = (
    "Research software, not a medical device. SUPPORTED is a research reportability state, not a clinical "
    "recommendation, and never an absolute risk. A withheld result is not evidence of low risk."
)


class Invalid(Exception):
    pass


class UsageError(Exception):
    pass


def _no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise Invalid("duplicate key %r" % key)
        out[key] = value
    return out


def _refuse_constant(name):
    raise Invalid("non-finite number %s" % name)


def load(path):
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_INPUT_BYTES + 1)
    except OSError as err:
        raise UsageError("cannot read %s: %s" % (path, err.strerror))
    if len(raw) > MAX_INPUT_BYTES:
        raise UsageError("input is larger than %d bytes" % MAX_INPUT_BYTES)
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_no_duplicates, parse_constant=_refuse_constant)
    except (ValueError, RecursionError, Invalid) as err:
        return Invalid("not readable JSON: %s" % err)


# The value of each metric under no association. A unit counts as support only when its
# metric is listed and its stated null is this value, so a shifted null cannot be used
# to make a weak interval look informative.
CHANCE = {"AUC": 0.5, "C_INDEX": 0.5, "R2": 0.0, "CORRELATION": 0.0, "BETA": 0.0,
          "ODDS_RATIO": 1.0, "HAZARD_RATIO": 1.0}


def is_num(x):
    if not isinstance(x, (int, float)) or isinstance(x, bool):
        return False
    try:
        return math.isfinite(x)
    except OverflowError:  # an integer too large for a float is not a usable number
        return False


def is_count(x):
    return isinstance(x, int) and not isinstance(x, bool) and x >= 0


def block(doc, name):
    value = doc.get(name)
    if not isinstance(value, dict):
        raise Invalid("%s must be an object" % name)
    return value


def validate(doc):
    """Types and domains only. A value that is absent or null is allowed here: a rule then fails it."""
    if isinstance(doc, Invalid):
        raise doc
    if not isinstance(doc, dict):
        raise Invalid("the input must be a JSON object")
    if doc.get("schema") != SCHEMA:
        raise Invalid("schema must be %r" % SCHEMA)
    score, person, geno = block(doc, "score"), block(doc, "person"), block(doc, "genotype")
    harm, anc, ev = block(doc, "harmonisation"), block(doc, "ancestry"), block(doc, "evaluation")
    ovl, ref = block(doc, "overlap"), block(doc, "reference")
    for name, value in (("score.sex_specific", score.get("sex_specific")), ("person.sex", person.get("sex"))):
        if value is not None and value not in ("female", "male"):
            raise Invalid("%s must be female, male or null" % name)
    for name in ("n_variants", "n_matched"):
        if harm.get(name) is not None and not is_count(harm.get(name)):
            raise Invalid("harmonisation.%s must be a count or null" % name)
    for name, low, high in (("allele_mismatch_fraction", 0, 1), ("scoreability_r", -1, 1)):
        value = harm.get(name)
        if value is not None and not (is_num(value) and low <= value <= high):
            raise Invalid("harmonisation.%s must be a number in [%s, %s] or null" % (name, low, high))
    if harm.get("n_variants") is not None and harm.get("n_matched") is not None and harm["n_matched"] > harm["n_variants"]:
        raise Invalid("harmonisation.n_matched cannot exceed n_variants")
    if anc.get("n_sites") is not None and not is_count(anc.get("n_sites")):
        raise Invalid("ancestry.n_sites must be a count or null")
    value = anc.get("stability")
    if value is not None and not (is_num(value) and 0 <= value <= 1):
        raise Invalid("ancestry.stability must be a number in [0, 1] or null")
    units = ev.get("units")
    if not isinstance(units, list) or not all(isinstance(u, dict) for u in units):
        raise Invalid("evaluation.units must be a list of objects")
    for u in units:
        for name in ("ci_lower", "ci_upper", "null"):
            if u.get(name) is not None and not is_num(u.get(name)):
                raise Invalid("evaluation unit %s must be a finite number or null" % name)
        if u.get("n") is not None and not (is_count(u.get("n")) and u.get("n") > 0):
            raise Invalid("evaluation unit n must be a positive count or null")
        if u.get("ci_lower") is not None and u.get("ci_upper") is not None and u["ci_lower"] > u["ci_upper"]:
            raise Invalid("evaluation unit interval is inverted (ci_lower above ci_upper)")
    if ref.get("n") is not None and not is_count(ref.get("n")):
        raise Invalid("reference.n must be a count or null")
    for name in ("evaluation_vs_development", "person_in_development"):
        if ovl.get(name) is not None and ovl.get(name) not in ("none", "partial", "full"):
            raise Invalid("overlap.%s must be none, partial, full or null" % name)


def rules(doc):
    """Yield (rule id, name, passed, severity if failed, reason code, detail, what would change it)."""
    score, person, geno = doc["score"], doc["person"], doc["genotype"]
    harm, anc, ev, ovl, ref = doc["harmonisation"], doc["ancestry"], doc["evaluation"], doc["overlap"], doc["reference"]

    ok = score.get("weight_type") == "additive"
    code = "SCORE_FORMAT_UNVERIFIED" if score.get("weight_type") is None else "UNSUPPORTED_SCORE_FORMAT"
    yield ("R2", "SCORE_FORMAT", ok, "ABSTAIN", code, "weight_type %r" % score.get("weight_type"),
           "a plain additive score on a log-odds or effect scale; interaction, ratio and non-additive scores are out of scope")

    ok = geno.get("build") in ("GRCh37", "GRCh38")
    yield ("R3", "BUILD", ok, "ABSTAIN", "BUILD_UNRESOLVED", "build %r" % geno.get("build"),
           "a genome build established from the file itself, GRCh37 or GRCh38, never assumed")

    frac = harm.get("allele_mismatch_fraction")
    ok = frac is not None and frac <= MAX_MISMATCH
    yield ("R4", "ALLELES", ok, "ABSTAIN", "ALLELE_HARMONIZATION_FAILED",
           "mismatch fraction %s, limit %s" % (frac, MAX_MISMATCH),
           "allele and strand reconciliation of the located variants below the limit")

    r = harm.get("scoreability_r")
    ok = r is not None and r >= MIN_R
    code = "SCOREABILITY_UNVERIFIED" if r is None else "LOW_SCOREABILITY"
    yield ("R5", "SCOREABILITY", ok, "ABSTAIN", code, "r %s, limit %s" % (r, MIN_R),
           "a computable score that tracks the complete published score (r at least %s in the placed group)" % MIN_R)

    sp, sex = score.get("sex_specific"), person.get("sex")
    if sp is not None and sex is not None and sp != sex:
        yield ("R6", "SEX_SCORE", False, "ABSTAIN", "SEX_POPULATION_MISMATCH",
               "score is for %s, person recorded as %s" % (sp, sex), "a score developed for this person's sex")
    else:
        ok = sp is None or sex is not None
        yield ("R6", "SEX_SCORE", ok, "RAW_ONLY", "SEX_NOT_PROVIDED", "sex-specific score %r, person sex %r" % (sp, sex),
               "the person's recorded sex")

    group = anc.get("group")
    ok = (anc.get("status") == "RESOLVED" and group in GROUPS and anc.get("n_sites") is not None
          and anc["n_sites"] >= MIN_SITES and anc.get("stability") is not None and anc["stability"] >= MIN_STABILITY)
    yield ("R7", "ANCESTRY_MATCH", ok, "RAW_ONLY", "TARGET_REFERENCE_UNRESOLVED",
           "status %r, group %r, sites %s (at least %d), stability %s (at least %s)"
           % (anc.get("status"), group, anc.get("n_sites"), MIN_SITES, anc.get("stability"), MIN_STABILITY),
           "a stable placement in one reference group from enough sites; an admixed or intermediate person needs "
           "local-ancestry-aware scoring that this gate does not provide")

    informative = False
    if ok:
        for u in ev["units"]:
            lo, null = u.get("ci_lower"), u.get("null")
            if (u.get("group") == group and u.get("single_ancestry") is True and lo is not None and null is not None
                    and u.get("ci_upper") is not None and u.get("n") is not None and lo > null
                    and u.get("metric") in CHANCE and null == CHANCE[u.get("metric")]):
                informative = True
    yield ("R8", "EVALUATION_IN_GROUP", informative, "RAW_ONLY", "NO_RELEVANT_EVALUATION",
           "a single-ancestry evaluation in %r, with a known metric whose null is its no-association value, and a 95%% interval wholly above that null" % group if ok
           else "not assessed: no matched group",
           "an evaluation of this score in the person's own group; pooled multi-ancestry results never count")

    ev_ovl, pr_ovl = ovl.get("evaluation_vs_development"), ovl.get("person_in_development")
    ok = ev_ovl == "none"
    code = "OVERLAP_UNVERIFIED" if ev_ovl is None else "EVALUATION_OVERLAPS_DEVELOPMENT"
    yield ("R9", "EVALUATION_INDEPENDENT", ok, "RAW_ONLY", code, "evaluation versus development samples: %r" % ev_ovl,
           "an evaluation cohort with no sample shared with the discovery, training or tuning data")
    ok = pr_ovl == "none"
    code = "OVERLAP_UNVERIFIED" if pr_ovl is None else "PERSON_IN_DEVELOPMENT_SAMPLE"
    yield ("R10", "PERSON_INDEPENDENT", ok, "RAW_ONLY", code, "person versus development samples: %r" % pr_ovl,
           "confirmation that this person's genotype was not part of the data the weights were fitted on")

    ok = ref.get("available") is True and ref.get("group") == group and ref.get("n") is not None and ref["n"] > 0
    yield ("R11", "REFERENCE_DISTRIBUTION", ok, "RAW_ONLY", "REFERENCE_DISTRIBUTION_UNAVAILABLE",
           "available %r, group %r, n %s" % (ref.get("available"), ref.get("group"), ref.get("n")),
           "a reference distribution for the placed group computed on the same variants")

    ok = ref.get("sensitive") is False
    code = "REFERENCE_SENSITIVITY_UNVERIFIED" if ref.get("sensitive") is None else "REFERENCE_SENSITIVE"
    yield ("R12", "REFERENCE_SENSITIVITY", ok, "RAW_ONLY", code, "sensitive %r" % ref.get("sensitive"),
           "a percentile that holds across equally defensible reference populations")


def decide(doc):
    try:
        validate(doc)
    except Invalid as err:
        return decide_invalid(str(err))
    trace, failed, change = [{"rule": "R1", "name": "INPUT_VALID", "outcome": "pass", "detail": SCHEMA}], [], []
    try:
        evaluated = list(rules(doc))
    except Exception as err:  # fail closed: a shape the rules cannot read is an invalid input, never a pass
        return decide_invalid("a rule could not read the input (%s)" % type(err).__name__)
    for rid, name, ok, severity, code, detail, wanted in evaluated:
        trace.append({"rule": rid, "name": name, "outcome": "pass" if ok else "fail", "severity": None if ok else severity,
                      "reason": None if ok else code, "detail": detail})
        if not ok:
            failed.append((severity, code))
            change.append("%s: %s" % (code, wanted))
    status = "ABSTAIN" if any(s == "ABSTAIN" for s, _ in failed) else "RAW_ONLY" if failed else "SUPPORTED"
    first = next((c for s, c in failed if s == status), None)
    codes = sorted({c for _, c in failed}, key=[c for _, c in failed].index)
    return {"status": status, "primary_reason": first, "reason_codes": codes, "allowed_claims": claims(status),
            "rule_trace": trace, "what_would_change_result": change, "disclaimer": DISCLAIMER}


def decide_invalid(why):
    return {"status": "ABSTAIN", "primary_reason": "INVALID_INPUT", "reason_codes": ["INVALID_INPUT"],
            "allowed_claims": claims("ABSTAIN"),
            "rule_trace": [{"rule": "R1", "name": "INPUT_VALID", "outcome": "fail", "detail": why}],
            "what_would_change_result": ["a well-formed input in schema " + SCHEMA], "disclaimer": DISCLAIMER}


def claims(status):
    return {"raw_score": status in ("RAW_ONLY", "SUPPORTED"), "percentile_and_standardised_score": status == "SUPPORTED",
            "absolute_risk": False, "clinical_use": False}


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--input", required=True, help="evidence JSON, schema " + SCHEMA)
    ap.add_argument("--output", help="write the decision here instead of standard output")
    args = ap.parse_args(argv)
    try:
        decision = decide(load(args.input))
        text = json.dumps(decision, indent=2, sort_keys=True) + "\n"
        if args.output:
            try:
                with open(args.output, "x", encoding="utf-8") as handle:
                    handle.write(text)
            except OSError as err:
                raise UsageError("cannot write %s: %s" % (args.output, err.strerror))
        else:
            sys.stdout.write(text)
    except UsageError as err:
        sys.stderr.write("error: %s\n" % err)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

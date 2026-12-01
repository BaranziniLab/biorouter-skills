#!/usr/bin/env python3
"""Mechanical checks on a numbered claim set. Written for Biorouter.

Reads one local text file (claims numbered "1.", "2.", ...), prints findings to
standard output and changes nothing. It makes no network call. It is a
heuristic aid for the drafter: a clean run does not mean the claims are
definite, supported or patentable, and an attorney still reads every claim.

Usage: python3 -I claims_lint.py claims.txt
Exit status: 0 no findings, 1 findings, 2 unreadable input.
"""
import re
import sys

MAX_BYTES = 1_000_000
CLAIM_START = re.compile(r"^\s*(\d{1,3})\s*[.)]\s+(\S.*)$")
DEP_REF = re.compile(r"\b(?:of|to|in|by|with)\s+(?:any\s+(?:one\s+)?of\s+)?claims?\s+(\d{1,3})"
                     r"(?:\s*(?:,|or|and|to|-)\s*(\d{1,3}))*", re.I)
ANY_REF = re.compile(r"\bclaims?\s+(\d{1,3})(?:\s*(?:,|or|and|to|-)\s*(\d{1,3}))*", re.I)
NUMS = re.compile(r"\d{1,3}")
RELATIVE = ("substantially", "about", "approximately", "relatively", "high", "low",
            "large", "small", "strong", "weak", "fast", "rapid", "sufficient",
            "effective", "improved", "optimal", "suitable")
THE_NOUN = re.compile(r"\bthe\s+([a-z][a-z-]*)(?:\s+([a-z][a-z-]*))?", re.I)
NOT_NOUN = {"is", "are", "was", "were", "be", "being", "comprises", "comprise", "comprising",
            "has", "have", "having", "further", "of", "to", "in", "and", "or", "that",
            "which", "from", "for", "with", "by", "at", "on", "as", "wherein", "when",
            "while", "after", "before", "contains", "contain", "includes", "include",
            "consists", "binds", "bind", "provides", "provide", "forms", "form"}
STOP = {"same", "claim", "claims", "following", "method", "step", "steps", "invention",
        "first", "second", "third", "least", "other", "one", "said", "group",
        "wherein", "comprising", "range", "present"}


def parse(text):
    claims, cur = {}, None
    for line in text.splitlines():
        m = CLAIM_START.match(line)
        if m:
            cur = int(m.group(1))
            claims[cur] = m.group(2).strip()
        elif cur is not None and line.strip():
            claims[cur] += " " + line.strip()
    return claims


def refs(body):
    out = []
    for m in ANY_REF.finditer(body):
        out += [int(n) for n in NUMS.findall(m.group(0))]
    return out


def lint(claims):
    f = []
    nums = sorted(claims)
    if not nums:
        return ["no numbered claims found (expected lines starting '1.', '2.', ...)"]
    if nums != list(range(1, nums[-1] + 1)):
        f.append(f"claim numbers are not continuous from 1: {nums}")
    indep = []
    for n in nums:
        body = claims[n]
        r = refs(body)
        if not r:
            indep.append(n)
        for x in r:
            if x not in claims:
                f.append(f"claim {n} refers to claim {x}, which does not exist")
            elif x >= n:
                f.append(f"claim {n} refers forward or to itself (claim {x})")
        if len(r) > 1 and re.search(r"claims?\s+\d{1,3}\s*(?:,\s*)?and\s+(?:claim\s+)?\d", body, re.I):
            f.append(f"claim {n} may refer to several claims with 'and'; US multiple dependent claims refer in the alternative only")
        if not body.rstrip().endswith("."):
            f.append(f"claim {n} does not end with a full stop (a claim is one sentence)")
        if body.count(". ") and re.search(r"\.\s+[A-Z]", body):
            f.append(f"claim {n} seems to hold more than one sentence")
        for w in RELATIVE:
            if re.search(rf"\b{w}\b", body, re.I):
                f.append(f"claim {n}: relative or result term '{w}' needs a definition in the specification or removal")
        # antecedent basis: 'the X' where 'a/an X' or 'X' never appeared earlier in this claim or its parents
        scope = body
        seen_parents, stack = set(), list(r)
        while stack:
            p = stack.pop()
            if p in seen_parents or p not in claims:
                continue
            seen_parents.add(p)
            scope = claims[p] + " " + scope
            stack += refs(claims[p])
        low = scope.lower()
        for m in THE_NOUN.finditer(body):
            words = [w for w in (m.group(1), m.group(2)) if w]
            words = [w.lower() for w in words]
            if len(words) == 2 and words[1] in NOT_NOUN:
                words = words[:1]
            noun = words[-1]
            if noun in NOT_NOUN:
                continue
            if noun in STOP or noun.endswith("ing"):
                continue
            phrase = " ".join(words)
            before = low[: low.find(body.lower()) + m.start()] if body.lower() in low else low
            if not re.search(rf"\b(?:a|an|one or more|at least one|each|{noun})\b[^.;:]{{0,40}}\b{re.escape(noun)}", before) \
               and noun not in before:
                f.append(f"claim {n}: 'the {phrase}' may lack antecedent basis")
    if len(nums) > 20:
        f.append(f"{len(nums)} claims: more than 20 total claims adds fees at the USPTO; check the current fee schedule")
    if len(indep) > 3:
        f.append(f"{len(indep)} independent claims ({indep}): more than 3 adds fees at the USPTO; check the current fee schedule")
    f.append(f"info: {len(nums)} claims, independent: {indep}")
    return f


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        with open(argv[1], "rb") as fh:
            raw = fh.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            print("input larger than 1 MB; refusing")
            return 2
        text = raw.decode("utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print(f"cannot read input: {e}")
        return 2
    out = lint(parse(text))
    for line in out:
        print(line)
    return 1 if any(not l.startswith("info:") for l in out) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

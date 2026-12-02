#!/usr/bin/env python3
"""Numpy helpers for protein language model outputs.

No model is loaded here. The functions take arrays that a model run produced
(token representations, per-position log probabilities) and handle the parts
that are easy to get wrong: the start-token offset, masked mean pooling,
masked-marginal variant scores, per-gene normalization, rank metrics and a
weight-memory estimate.

    python3 -I plm_scoring_utils.py --selftest

The self test uses invented sequences and random numbers only.
"""
import re
import sys

import numpy as np

# Order of the 20 standard amino acids in the log-probability table the helpers expect.
AA_ORDER = "ACDEFGHIKLMNPQRSTVWY"
AA_INDEX = {a: i for i, a in enumerate(AA_ORDER)}

BYTES_PER_PARAM = {"fp32": 4, "fp16": 2, "bf16": 2, "int8": 1}


def token_index(position_1based, has_start_token=True):
    """Token index of a one-based residue position. Index 0 is the start token."""
    if position_1based < 1:
        raise ValueError("positions are one-based")
    return position_1based if has_start_token else position_1based - 1


def per_residue(reps, length, has_start_token=True):
    """Drop the start and end tokens (and padding) from a (tokens, dim) array."""
    start = 1 if has_start_token else 0
    return reps[start:start + length]


def mean_pool(reps, length, has_start_token=True):
    """Mean over residue tokens only. The start token, end token and padding are excluded."""
    res = per_residue(reps, length, has_start_token)
    if res.shape[0] != length:
        raise ValueError(f"expected {length} residue tokens, found {res.shape[0]}")
    return res.mean(axis=0)


def parse_mutation(text, sequence):
    """Parse 'A123G' (one-based) and check the wild-type residue against the sequence."""
    m = re.fullmatch(r"([A-Z])(\d+)([A-Z])", text)
    if not m:
        raise ValueError(f"cannot parse mutation {text!r}")
    wt, pos, mut = m.group(1), int(m.group(2)), m.group(3)
    if not 1 <= pos <= len(sequence):
        raise ValueError(f"position {pos} is outside a sequence of length {len(sequence)}")
    if sequence[pos - 1] != wt:
        raise ValueError(
            f"{text}: the sequence has {sequence[pos - 1]} at position {pos}, not {wt}; "
            "check numbering and isoform before scoring"
        )
    if wt not in AA_INDEX or mut not in AA_INDEX:
        raise ValueError(f"{text}: only the 20 standard amino acids are scored")
    return wt, pos, mut


def masked_marginal_score(logprobs, sequence, mutations):
    """Sum over substitutions of log p(mutant) - log p(wild type) at the masked position.

    logprobs: array (L, 20), row i holds log probabilities at residue i + 1 with that
    residue masked, columns in AA_ORDER. mutations: list such as ['A3G', 'K10R'].
    Summing single-position scores ignores interactions between positions.
    """
    lp = np.asarray(logprobs, dtype=float)
    if lp.shape != (len(sequence), len(AA_ORDER)):
        raise ValueError(f"log-probability table has shape {lp.shape}, expected {(len(sequence), 20)}")
    total = 0.0
    for text in mutations:
        wt, pos, mut = parse_mutation(text, sequence)
        total += lp[pos - 1, AA_INDEX[mut]] - lp[pos - 1, AA_INDEX[wt]]
    return float(total)


def zscore_within_gene(scores):
    """Normalize one protein's scores to mean 0 and unit spread, before any pooled comparison."""
    s = np.asarray(scores, dtype=float)
    sd = s.std()
    if sd == 0:
        return np.zeros_like(s)
    return (s - s.mean()) / sd


def _ranks(x):
    x = np.asarray(x, dtype=float)
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(len(x))
    ranks[order] = np.arange(1, len(x) + 1)
    # average the ranks of ties
    for v in np.unique(x):
        idx = np.where(x == v)[0]
        if len(idx) > 1:
            ranks[idx] = ranks[idx].mean()
    return ranks


def spearman(x, y):
    """Spearman rank correlation, for scores against deep mutational scanning values."""
    rx, ry = _ranks(x), _ranks(y)
    if rx.std() == 0 or ry.std() == 0:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])


def auroc(scores, labels):
    """AUROC by ranks. labels: 1 for the class that should score higher. Ties count half."""
    s = np.asarray(scores, dtype=float)
    y = np.asarray(labels, dtype=int)
    pos, neg = s[y == 1], s[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        raise ValueError("both classes are needed")
    r = _ranks(np.concatenate([pos, neg]))
    return float((r[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def memory_estimate_gb(n_params, dtype="fp32"):
    """Weight memory only, in GB (10**9 bytes). Activations come on top."""
    return n_params * BYTES_PER_PARAM[dtype] / 1e9


def _selftest():
    rng = np.random.default_rng(7)
    seq = "MKTAYIAKQRQISFVKSHFSRQ"
    L = len(seq)

    # offset: residue 1 is token 1, and the start token is not a residue
    assert token_index(1) == 1 and token_index(L) == L
    reps = rng.normal(size=(L + 2, 8))
    reps[0] = 1000.0   # start token, must never reach a pooled value
    reps[-1] = -1000.0  # end token
    pooled = mean_pool(reps, L)
    assert np.allclose(pooled, reps[1:L + 1].mean(axis=0)) and np.abs(pooled).max() < 50
    # padding after the end token is ignored too
    padded = np.vstack([reps, np.full((5, 8), 99.0)])
    assert np.allclose(mean_pool(padded, L), pooled)

    # masked marginal: wild-type to wild-type scores zero, and the sign follows the table
    lp = np.log(rng.dirichlet(np.ones(20), size=L))
    assert masked_marginal_score(lp, seq, ["K2K"]) == 0.0
    lp[2, AA_INDEX["T"]] = np.log(0.9)    # wild type T is very likely at position 3
    lp[2, AA_INDEX["G"]] = np.log(0.001)  # G is very unlikely there
    assert masked_marginal_score(lp, seq, ["T3G"]) < -6
    lp[2, AA_INDEX["T"]] = np.log(0.001)  # now the model prefers anything over T
    lp[2, AA_INDEX["G"]] = np.log(0.9)
    assert masked_marginal_score(lp, seq, ["T3G"]) > 6
    assert abs(masked_marginal_score(lp, seq, ["T3G", "K2R"])
               - (masked_marginal_score(lp, seq, ["T3G"]) + masked_marginal_score(lp, seq, ["K2R"]))) < 1e-12

    # a wild-type mismatch is refused, not scored
    try:
        masked_marginal_score(lp, seq, ["A2G"])
    except ValueError as e:
        assert "numbering" in str(e)
    else:
        raise AssertionError("a wild-type mismatch must raise")

    # rank metrics against known answers
    assert abs(spearman([1, 2, 3, 4], [10, 20, 30, 40]) - 1.0) < 1e-12
    assert abs(spearman([1, 2, 3, 4], [4, 3, 2, 1]) + 1.0) < 1e-12
    assert abs(auroc([0.1, 0.2, 0.8, 0.9], [0, 0, 1, 1]) - 1.0) < 1e-12
    assert abs(auroc([0.5, 0.5, 0.5, 0.5], [0, 0, 1, 1]) - 0.5) < 1e-12
    z = zscore_within_gene([1.0, 2.0, 3.0])
    assert abs(z.mean()) < 1e-12 and abs(z.std() - 1) < 1e-12

    # memory: 650 million parameters in fp32 is about 2.6 GB, half that in fp16
    assert abs(memory_estimate_gb(650_000_000, "fp32") - 2.6) < 1e-9
    assert abs(memory_estimate_gb(650_000_000, "fp16") - 1.3) < 1e-9
    print("selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv[1:]:
        _selftest()
    else:
        print(__doc__)

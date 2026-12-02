#!/usr/bin/env python3
"""Recompute reported statistics from a table of transcribed values.

The model reads a paper and copies each reported value, with its location, into a
CSV or JSON table. This script does the arithmetic. Every row gets one of three
statuses: consistent, mismatch, or not_computable (with a closed reason code).
A procedure never runs past its preconditions: when it cannot be applied it says
so and gives the reason; it does not guess.

Usage (standard library only):
    python3 -I check_reported_statistics.py table.csv [--json out.json] [--tsv out.tsv]
    python3 -I check_reported_statistics.py --template      # print the CSV header
    python3 -I check_reported_statistics.py --list-checks

Exit status: 0 no mismatch, 1 at least one mismatch, 2 the input could not be read.

Methods, each written from its primary source (see references/reported-statistics.md):
    grim      Brown and Heathers 2017, Social Psychological and Personality Science
    grimmer   Anaya 2016, PeerJ Preprints (necessary conditions only)
    sprite    Heathers, Anaya, van der Zee and Brown 2018, PeerJ Preprints
    p from a test statistic: standard distribution functions (Press et al., Numerical Recipes)
    p from an estimate and its interval: Altman and Bland 2011, BMJ 343:d2304
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN, ROUND_HALF_UP
from fractions import Fraction
from statistics import NormalDist

MAX_ROWS = 20000
MAX_FIELD = 2000

COLUMNS = [
    "id", "location", "check",
    "mean", "sd", "sd_type", "n", "items", "integer_data", "min", "max",
    "count", "percent", "denominator", "n_min", "n_max",
    "parts", "total",
    "stat", "value", "df1", "df2", "df_kind", "p", "tails",
    "est", "lo", "hi", "level", "kind", "null", "se", "dist",
    "identity", "df", "reported_n", "groups", "predictors",
]

CHECKS = {
    "grim": "mean and n of integer data: does some integer sum give the mean",
    "grimmer": "mean, SD and n of integer data: do the necessary conditions hold",
    "sprite": "mean, SD, n, min and max of integer data: does a dataset exist",
    "percent_count": "count and percent against a denominator or a range of denominators",
    "sum_parts": "subgroup values against their total, with rounding allowance",
    "p_from_stat": "p from t, F, chi-square or z with df against the reported p",
    "p_from_estimate_ci": "p from a ratio or difference and its interval against the reported p",
    "ci_symmetry": "estimate against the midpoint of its interval (log scale for ratios)",
    "sd_se_ci": "SD, SE and confidence interval conversions for a mean",
    "n_from_df": "total N implied by df under a named identity against the reported N",
}

NOT_COMPUTABLE_DF_KINDS = {"welch", "mixed", "mixed-model", "weighted", "imputed", "satterthwaite",
                           "kenward-roger", "clustered", "robust", "bootstrap"}


class NotComputable(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class BadRow(Exception):
    pass


# ---------------------------------------------------------------- reported numbers

class Num:
    """A reported number with its rounding interval, kept as text so zeros survive."""

    def __init__(self, text: str, field: str = "value"):
        s = str(text).strip().replace("−", "-")
        if not s or len(s) > 40:
            raise BadRow(f"{field}: empty or too long")
        try:
            d = Decimal(s)
        except InvalidOperation:
            raise BadRow(f"{field}: '{text}' is not a number")
        if not d.is_finite():
            raise BadRow(f"{field}: '{text}' is not finite")
        self.text = s
        self.dec = d
        exp = d.as_tuple().exponent
        self.decimals = -exp if isinstance(exp, int) and exp < 0 else 0
        self.half = Fraction(1, 2) * Fraction(1, 10 ** self.decimals)
        self.fr = Fraction(d)

    @property
    def value(self) -> float:
        return float(self.dec)

    def lo(self) -> float:
        return float(self.fr - self.half)

    def hi(self) -> float:
        return float(self.fr + self.half)


def need(row: dict, field: str) -> str:
    v = (row.get(field) or "").strip()
    if v == "":
        raise NotComputable("missing_input", f"the table row has no '{field}'")
    return v


def num(row: dict, field: str) -> Num:
    return Num(need(row, field), field)


def opt_num(row: dict, field: str):
    v = (row.get(field) or "").strip()
    return Num(v, field) if v else None


def flag(row: dict, field: str) -> bool:
    return (row.get(field) or "").strip().lower() in {"yes", "y", "true", "1"}


def overlap(a_lo: float, a_hi: float, b_lo: float, b_hi: float) -> bool:
    return a_lo <= b_hi and b_lo <= a_hi


def round_dec(fr: Fraction, decimals: int, mode: str) -> Fraction:
    scaled = fr * (10 ** decimals)
    floor = scaled.numerator // scaled.denominator
    rem = scaled - floor
    if rem > Fraction(1, 2):
        r = floor + 1
    elif rem < Fraction(1, 2):
        r = floor
    else:
        if mode == "half_up":
            r = floor + 1 if scaled >= 0 else floor
        else:
            r = floor if floor % 2 == 0 else floor + 1
    return Fraction(r, 10 ** decimals)


# ---------------------------------------------------------------- distributions

def _betacf(a: float, b: float, x: float) -> float:
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    d = tiny if abs(d) < tiny else d
    d = 1.0 / d
    h = d
    for m in range(1, 1000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = tiny if abs(d) < tiny else d
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = tiny if abs(d) < tiny else d
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-16:
            break
    return h


def betai(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    ln_bt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    bt = math.exp(ln_bt)
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def gammq(a: float, x: float) -> float:
    """Regularized upper incomplete gamma function Q(a, x)."""
    if x <= 0.0:
        return 1.0
    gln = math.lgamma(a)
    if x < a + 1.0:
        ap, total, delta = a, 1.0 / a, 1.0 / a
        for _ in range(2000):
            ap += 1.0
            delta *= x / ap
            total += delta
            if abs(delta) < abs(total) * 3e-16:
                break
        return max(0.0, 1.0 - total * math.exp(-x + a * math.log(x) - gln))
    tiny = 1e-300
    b = x + 1.0 - a
    c = 1.0 / tiny
    d = 1.0 / b
    h = d
    for i in range(1, 2000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-16:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def p_t_two(t: float, df: float) -> float:
    return betai(df / 2.0, 0.5, df / (df + t * t))


def p_t_one(t: float, df: float) -> float:
    return p_t_two(t, df) / 2.0


def p_f(f: float, d1: float, d2: float) -> float:
    if f <= 0:
        return 1.0
    return betai(d2 / 2.0, d1 / 2.0, d2 / (d2 + d1 * f))


def p_chi2(x: float, k: float) -> float:
    return gammq(k / 2.0, x / 2.0)


def p_z_two(z: float) -> float:
    return math.erfc(abs(z) / math.sqrt(2.0))


def p_z_one(z: float) -> float:
    return p_z_two(z) / 2.0


def t_quantile(upper_tail: float, df: float) -> float:
    """t such that P(T > t) = upper_tail, by bisection."""
    lo, hi = 0.0, 1.0
    while p_t_one(hi, df) > upper_tail and hi < 1e9:
        hi *= 2.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if p_t_one(mid, df) > upper_tail:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def critical(level: float, n: Num | None, dist: str) -> tuple[float, str]:
    tail = (1.0 - level) / 2.0
    if dist == "t" or (dist == "" and n is not None):
        if n is None:
            raise NotComputable("missing_input", "a t interval needs n")
        df = float(n.fr) - 1.0
        if df < 1:
            raise NotComputable("df_below_one", "n - 1 is below 1")
        return t_quantile(tail, df), f"t with {df:g} df"
    return NormalDist().inv_cdf(1.0 - tail), "normal"


# ---------------------------------------------------------------- p parsing

def parse_reported_p(text: str):
    """Return (op, lo, hi, decimals) for a reported p. ops: '=', '<', '>'."""
    s = text.strip().lower().replace(" ", "").replace("−", "-")
    if s.startswith("p"):
        s = s[1:]
    if s in {"ns", "n.s.", "n.s", "sig", "significant"}:
        raise NotComputable("p_not_numeric", f"reported p '{text}' has no number")
    op = "="
    for cand in ("<=", ">=", "≤", "≥", "<", ">", "="):
        if s.startswith(cand):
            op = {"<=": "<", "≤": "<", ">=": ">", "≥": ">"}.get(cand, cand)
            s = s[len(cand):]
            break
    if s.startswith("."):
        s = "0" + s
    n = Num(s, "p")
    return op, n


def p_agrees(op: str, pn: Num, p_lo: float, p_hi: float) -> bool:
    """Does some p in [p_lo, p_hi] agree with the reported p?"""
    if op == "=":
        return overlap(p_lo, p_hi, pn.lo(), pn.hi())
    if op == "<":
        return p_lo < pn.value if pn.value > 0 else False
    return p_hi > pn.value


# ---------------------------------------------------------------- checks

def check_grim(row):
    mean = num(row, "mean")
    n = num(row, "n")
    items = opt_num(row, "items")
    if not flag(row, "integer_data"):
        raise NotComputable("data_not_declared_integer",
                            "GRIM needs data that can only take whole-number values; set integer_data to yes only after reading the methods")
    if n.decimals or n.fr < 1:
        raise NotComputable("n_not_a_positive_integer", "n must be a positive whole number")
    n_eff = int(n.fr) * (int(items.fr) if items else 1)
    d = mean.decimals
    if n_eff >= 10 ** d:
        raise NotComputable("granularity_too_fine",
                            f"n x items = {n_eff} is not below 10^{d} = {10 ** d}, so every mean at {d} decimals is reachable")
    ks = grim_sums(mean, n_eff)
    if ks:
        return "consistent", f"integer sum {ks[0][0]} gives {ks[0][1]} ({ks[0][2]}), rounds to the reported mean", {"sums": [k[0] for k in ks]}
    return "mismatch", f"no integer sum k gives k/{n_eff} rounding to {mean.text}", {"n_effective": n_eff}


def grim_sums(mean: Num, n_eff: int):
    out = []
    center = mean.fr * n_eff
    base = center.numerator // center.denominator
    for k in range(base - 2, base + 4):
        q = Fraction(k, n_eff)
        for mode in ("half_up", "half_even"):
            if round_dec(q, mean.decimals, mode) == mean.fr:
                out.append((k, f"{float(q):.6f}", mode))
                break
    return out


def ss_bounds_for_sum(k: int, n: int, lo_v: int | None, hi_v: int | None):
    a, r = divmod(k, n)
    ss_min = (n - r) * a * a + r * (a + 1) * (a + 1)
    ss_max = None
    if lo_v is not None and hi_v is not None:
        if k < n * lo_v or k > n * hi_v:
            return None
        w = hi_v - lo_v
        t = k - n * lo_v
        if w == 0:
            ss_max = n * lo_v * lo_v
        else:
            j, rem = divmod(t, w)
            if j >= n:
                ss_max = n * hi_v * hi_v
            else:
                ss_max = j * hi_v * hi_v + (lo_v + rem) ** 2 + (n - j - 1) * lo_v * lo_v
    return ss_min, ss_max


def ss_candidates(k: int, n: int, sd: Num, sd_type: str, lo_v, hi_v):
    """Integers q (sum of squares) that satisfy every necessary condition for sum k."""
    ddof = n - 1 if sd_type == "sample" else n
    if ddof < 1:
        raise NotComputable("n_too_small", "a sample SD needs n of at least 2")
    sd_lo = max(Fraction(0), sd.fr - sd.half)
    sd_hi = sd.fr + sd.half
    lo = ddof * sd_lo * sd_lo + Fraction(k * k, n)
    hi = ddof * sd_hi * sd_hi + Fraction(k * k, n)
    b = ss_bounds_for_sum(k, n, lo_v, hi_v)
    if b is None:
        return []
    ss_min, ss_max = b
    q_lo = max(-((-lo.numerator) // lo.denominator), ss_min)
    q_hi = hi.numerator // hi.denominator
    if ss_max is not None:
        q_hi = min(q_hi, ss_max)
    return [q for q in range(q_lo, q_hi + 1) if (q - k) % 2 == 0]


def check_grimmer(row):
    mean = num(row, "mean")
    sd = num(row, "sd")
    n = num(row, "n")
    items = opt_num(row, "items")
    sd_type = (row.get("sd_type") or "sample").strip().lower()
    if sd_type not in {"sample", "population"}:
        raise BadRow("sd_type must be sample or population")
    if not flag(row, "integer_data"):
        raise NotComputable("data_not_declared_integer",
                            "GRIMMER needs data that can only take whole-number values; set integer_data to yes only after reading the methods")
    if n.decimals or n.fr < 2:
        raise NotComputable("n_not_a_positive_integer", "n must be a whole number of at least 2")
    if items and int(items.fr) != 1:
        raise NotComputable("multi_item_scale", "GRIMMER is not run on multi-item scale means; the sum is not an integer count of whole values")
    n_i = int(n.fr)
    d = mean.decimals
    if n_i >= 10 ** d:
        raise NotComputable("granularity_too_fine", f"n = {n_i} is not below 10^{d} = {10 ** d}")
    ks = grim_sums(mean, n_i)
    if not ks:
        return "mismatch", f"the mean already fails GRIM: no integer sum gives {mean.text} with n = {n_i}", {}
    lo_v = int(opt_num(row, "min").fr) if opt_num(row, "min") else None
    hi_v = int(opt_num(row, "max").fr) if opt_num(row, "max") else None
    ok = []
    for kk, _, _ in ks:
        if ss_candidates(kk, n_i, sd, sd_type, lo_v, hi_v):
            ok.append(kk)
    if ok:
        return ("consistent",
                f"sum {ok[0]} meets the parity and variance conditions for SD {sd.text}; these are necessary conditions, run sprite to construct a dataset",
                {"sums": ok})
    return "mismatch", f"no integer sum for mean {mean.text} leaves an integer sum of squares that gives SD {sd.text} with n = {n_i}", {}


def check_sprite(row):
    mean = num(row, "mean")
    sd = num(row, "sd")
    n = num(row, "n")
    lo_n = opt_num(row, "min")
    hi_n = opt_num(row, "max")
    sd_type = (row.get("sd_type") or "sample").strip().lower()
    if not flag(row, "integer_data"):
        raise NotComputable("data_not_declared_integer", "SPRITE needs whole-number data")
    if lo_n is None or hi_n is None:
        raise NotComputable("range_missing", "SPRITE needs the minimum and maximum the scale allows")
    if n.decimals or n.fr < 2 or n.fr > 2000:
        raise NotComputable("n_out_of_range", "n must be a whole number from 2 to 2000")
    n_i = int(n.fr)
    lo_v, hi_v = int(lo_n.fr), int(hi_n.fr)
    if lo_v >= hi_v or hi_v - lo_v > 1000:
        raise NotComputable("range_out_of_bounds", "the range must have min below max and span at most 1000")
    # sums that reproduce the mean (no n < 10^d limit here: the search is exact)
    d = mean.decimals
    center = mean.fr * n_i
    base = center.numerator // center.denominator
    ks = []
    for k in range(base - 2, base + 4):
        q = Fraction(k, n_i)
        if any(round_dec(q, d, m) == mean.fr for m in ("half_up", "half_even")) and n_i * lo_v <= k <= n_i * hi_v:
            ks.append(k)
    if not ks:
        return "mismatch", f"no integer sum within [{n_i * lo_v}, {n_i * hi_v}] gives mean {mean.text}", {}
    targets = []
    for k in ks:
        for q in ss_candidates(k, n_i, sd, sd_type, lo_v, hi_v):
            targets.append((k, q))
    if not targets:
        return "mismatch", f"no sum of squares reachable with values {lo_v} to {hi_v} gives SD {sd.text} for mean {mean.text}", {}
    rng = random.Random(20260301)
    tried = 0
    for k, q in targets[:60]:
        tried += 1
        counts = build_dataset(n_i, k, q, lo_v, hi_v, rng, budget=60000)
        if counts is not None and dataset_matches(counts, n_i, mean, sd, sd_type, lo_v, hi_v):
            return ("consistent",
                    f"a dataset of {n_i} whole numbers in [{lo_v}, {hi_v}] has mean {mean.text} and SD {sd.text}",
                    {"counts": {str(v): c for v, c in counts.items() if c}})
    raise NotComputable("search_exhausted",
                        f"no dataset found after {tried} targets within the move budget; this does not show that none exists")


def dataset_matches(counts, n: int, mean: Num, sd: Num, sd_type: str, lo_v: int, hi_v: int) -> bool:
    """Recompute the mean and SD of a built dataset exactly and compare with the printed values."""
    vals = [(v, c) for v, c in counts.items() if c]
    if sum(c for _, c in vals) != n or min(v for v, _ in vals) < lo_v or max(v for v, _ in vals) > hi_v:
        return False
    k = sum(v * c for v, c in vals)
    q = sum(v * v * c for v, c in vals)
    if not any(round_dec(Fraction(k, n), mean.decimals, m) == mean.fr for m in ("half_up", "half_even")):
        return False
    ddof = n - 1 if sd_type == "sample" else n
    var = (Fraction(q) - Fraction(k * k, n)) / ddof
    lo, hi = max(Fraction(0), sd.fr - sd.half), sd.fr + sd.half
    return lo * lo <= var <= hi * hi


def build_dataset(n: int, k: int, q: int, lo_v: int, hi_v: int, rng: random.Random, budget: int):
    a, r = divmod(k, n)
    cnt = {v: 0 for v in range(lo_v, hi_v + 1)}
    cnt[a] += n - r
    if r:
        cnt[a + 1] += r
    ss = sum(v * v * c for v, c in cnt.items())
    for _ in range(budget):
        gap = q - ss
        if gap == 0:
            return cnt
        vals = [v for v, c in cnt.items() if c > 0]
        if gap > 0:
            # raise the spread: move one unit up from a, one unit down from b
            moves = []
            for x in vals:
                if x >= hi_v:
                    continue
                for y in vals:
                    if y <= lo_v or (x == y and cnt[x] < 2):
                        continue
                    delta = 2 * (x - y + 1)
                    if 0 < delta <= gap:
                        moves.append((delta, x, y))
            if not moves:
                return None
            best = max(m[0] for m in moves)
            pool = [m for m in moves if m[0] == best] if rng.random() < 0.7 else moves
            delta, x, y = rng.choice(pool)
        else:
            moves = []
            for x in vals:
                if x >= hi_v:
                    continue
                for y in vals:
                    if y <= lo_v or (x == y and cnt[x] < 2):
                        continue
                    delta = 2 * (x - y + 1)
                    if gap <= delta < 0:
                        moves.append((delta, x, y))
            if not moves:
                return None
            best = min(m[0] for m in moves)
            pool = [m for m in moves if m[0] == best] if rng.random() < 0.7 else moves
            delta, x, y = rng.choice(pool)
        cnt[x] -= 1
        cnt[x + 1] += 1
        cnt[y] -= 1
        cnt[y - 1] += 1
        ss += delta
    return None


def check_percent_count(row):
    cnt = num(row, "count")
    pct = num(row, "percent")
    if cnt.decimals or cnt.fr < 0:
        raise NotComputable("count_not_a_whole_number", "count must be a whole number")
    k = int(cnt.fr)
    den = opt_num(row, "denominator")
    if den is not None:
        if den.decimals or den.fr < 1:
            raise NotComputable("denominator_not_a_whole_number", "denominator must be a positive whole number")
        N = int(den.fr)
        if k > N:
            return "mismatch", f"count {k} exceeds denominator {N}", {}
        calc = Fraction(100 * k, N)
        if abs(calc - pct.fr) <= pct.half:
            return "consistent", f"{k}/{N} = {float(calc):.4f} percent, rounds to {pct.text}", {}
        return "mismatch", f"{k}/{N} = {float(calc):.4f} percent, not {pct.text}", {"computed": float(calc)}
    n_min, n_max = opt_num(row, "n_min"), opt_num(row, "n_max")
    if n_min is None or n_max is None:
        raise NotComputable("missing_input", "give denominator, or n_min and n_max to list the denominators that fit")
    lo_i, hi_i = int(n_min.fr), int(n_max.fr)
    if hi_i - lo_i > 100000 or lo_i < max(1, k):
        raise NotComputable("range_out_of_bounds", "n_min must be at least max(1, count) and the range at most 100000")
    fits = [N for N in range(lo_i, hi_i + 1) if abs(Fraction(100 * k, N) - pct.fr) <= pct.half]
    if fits:
        return "consistent", f"denominators in [{lo_i}, {hi_i}] that fit: {fits[:12]}{' ...' if len(fits) > 12 else ''}", {"denominators": fits[:50]}
    return "mismatch", f"no denominator in [{lo_i}, {hi_i}] gives {k}/N rounding to {pct.text} percent", {}


def check_sum_parts(row):
    raw = need(row, "parts")
    parts = [Num(p, "parts") for p in raw.replace(",", ";").split(";") if p.strip()]
    if len(parts) < 2 or len(parts) > 200:
        raise NotComputable("parts_count", "give between 2 and 200 parts separated by semicolons")
    total = num(row, "total")
    s = sum((p.fr for p in parts), Fraction(0))
    allow = sum((p.half for p in parts), Fraction(0)) + total.half
    if abs(s - total.fr) <= allow:
        return "consistent", f"parts sum to {float(s):g}, within {float(allow):g} of the total {total.text}", {}
    return "mismatch", f"parts sum to {float(s):g}; the total is {total.text}; rounding allows {float(allow):g}", {"sum": float(s)}


def stat_p_range(kind: str, val: Num, df1, df2):
    """p interval (lo, hi) over the rounding of the statistic: two-sided where it applies."""
    a, b = val.lo(), val.hi()
    if a <= 0.0 <= b:
        v_lo, v_hi = 0.0, max(abs(a), abs(b))
    else:
        v_lo, v_hi = min(abs(a), abs(b)), max(abs(a), abs(b))
    if kind == "t":
        two = (p_t_two(v_hi, df1), p_t_two(v_lo, df1))
        one = (p_t_one(v_hi, df1), p_t_one(v_lo, df1))
        return two, one
    if kind == "z":
        return (p_z_two(v_hi), p_z_two(v_lo)), (p_z_one(v_hi), p_z_one(v_lo))
    if kind == "f":
        return (p_f(v_hi, df1, df2), p_f(v_lo, df1, df2)), None
    if kind == "chi2":
        return (p_chi2(v_hi, df1), p_chi2(v_lo, df1)), None
    raise BadRow(f"stat must be t, F, chi2 or z, not {kind}")


def check_p_from_stat(row):
    kind = need(row, "stat").lower().replace("-", "").replace("χ²", "chi2").replace("chisq", "chi2").replace("chisquare", "chi2")
    val = num(row, "value")
    dk = (row.get("df_kind") or "").strip().lower()
    if dk in NOT_COMPUTABLE_DF_KINDS:
        raise NotComputable("df_not_standard", f"df of kind '{dk}' is not a closed-form df; the p cannot be recomputed from the table values")
    df1 = df2 = None
    if kind in {"t", "chi2", "f"}:
        d1 = num(row, "df1")
        if d1.fr <= 0:
            raise BadRow("df1 must be positive")
        if kind == "t" and d1.decimals:
            raise NotComputable("df_not_whole", "a t with a non-whole df points to Welch or a correction; not recomputed")
        if kind in {"chi2", "f"} and d1.decimals:
            raise NotComputable("df_not_whole", "a non-whole df points to a correction; not recomputed")
        df1 = float(d1.fr)
    if kind == "f":
        d2 = num(row, "df2")
        if d2.fr <= 0:
            raise BadRow("df2 must be positive")
        if d2.decimals:
            raise NotComputable("df_not_whole", "a non-whole df2 points to a correction; not recomputed")
        df2 = float(d2.fr)
    if kind in {"f", "chi2"} and val.fr < 0:
        raise BadRow(f"{kind} cannot be negative")
    op, pn = parse_reported_p(need(row, "p"))
    tails = (row.get("tails") or "").strip().lower()
    (two_lo, two_hi), one = stat_p_range(kind, val, df1, df2)
    two = (two_lo, two_hi)
    shown = f"two-tailed p in [{two_lo:.4g}, {two_hi:.4g}]"
    if one:
        shown += f"; one-tailed p in [{one[0]:.4g}, {one[1]:.4g}]"
    ok_two = p_agrees(op, pn, *two)
    ok_one = bool(one) and p_agrees(op, pn, *one)
    details = {"two_tailed": [two_lo, two_hi], "one_tailed": list(one) if one else None}
    decision = ""
    if op in {"<", "="} and pn.value <= 0.05 and two_lo > 0.05:
        decision = " The reported p is below .05 but the recomputed p is above it."
    if tails in {"one", "one-tailed", "1"}:
        if one is None:
            ok_one = ok_two  # F and chi2 are upper-tail
        if ok_one:
            return "consistent", f"{shown}; matches the reported p {pn.text} as one-tailed", details
        return "mismatch", f"{shown}; reported p {op}{pn.text} (one-tailed stated).{decision}", details
    if tails in {"two", "two-tailed", "2", "two-sided"} or kind in {"f", "chi2"} or not one:
        if ok_two:
            return "consistent", f"{shown}; matches the reported p {op}{pn.text}", details
        return "mismatch", f"{shown}; reported p {op}{pn.text}.{decision}", details
    # tails not stated: show both
    if ok_two:
        return "consistent", f"{shown}; matches the reported p {op}{pn.text} as two-tailed", details
    if ok_one:
        details["matched_only_one_tailed"] = True
        return "consistent", f"{shown}; matches the reported p {op}{pn.text} only as one-tailed, and the table does not say the test was one-tailed", details
    return "mismatch", f"{shown}; reported p {op}{pn.text} matches neither tail.{decision}", details


def ratio_kind(row) -> str:
    k = (row.get("kind") or "ratio").strip().lower()
    if k in {"or", "rr", "hr", "irr", "ratio", "log"}:
        return "ratio"
    if k in {"difference", "diff", "md", "smd", "beta", "linear"}:
        return "difference"
    raise BadRow("kind must be ratio (OR, RR, HR) or difference")


def check_p_from_estimate_ci(row):
    kind = ratio_kind(row)
    est, lo, hi = num(row, "est"), num(row, "lo"), num(row, "hi")
    level = float((row.get("level") or "95").strip()) / 100.0
    if not 0.5 < level < 1:
        raise BadRow("level must be between 50 and 100")
    op, pn = parse_reported_p(need(row, "p"))
    df = opt_num(row, "df")
    nd = NormalDist()
    if df is not None:
        zc = t_quantile((1 - level) / 2.0, float(df.fr))
    else:
        zc = nd.inv_cdf(1 - (1 - level) / 2.0)
    null = 1.0 if kind == "ratio" else 0.0
    if row.get("null", "").strip():
        null = float(Num(row["null"], "null").value)
    if kind == "ratio":
        if lo.lo() <= 0 or est.lo() <= 0 or hi.lo() <= 0:
            raise NotComputable("non_positive_ratio", "a ratio and its interval must be positive")
    plist = []
    for e in (est.lo(), est.hi()):
        for l in (lo.lo(), lo.hi()):
            for h in (hi.lo(), hi.hi()):
                if h <= l:
                    continue
                if kind == "ratio":
                    se = (math.log(h) - math.log(l)) / (2 * zc)
                    z = (math.log(e) - math.log(null)) / se
                else:
                    se = (h - l) / (2 * zc)
                    z = (e - null) / se
                plist.append(p_t_two(z, float(df.fr)) if df is not None else p_z_two(z))
    if not plist:
        raise BadRow("interval bounds are not ordered")
    p_lo, p_hi = min(plist), max(plist)
    if est.lo() <= null <= est.hi():
        p_hi = 1.0
    dist = f"t with {float(df.fr):g} df" if df is not None else "normal"
    base = f"recomputed p in [{p_lo:.4g}, {p_hi:.4g}] ({dist}, {level * 100:g} percent interval, rounding of all three values allowed)"
    if p_agrees(op, pn, p_lo, p_hi):
        return "consistent", f"{base}; matches the reported p {op}{pn.text}", {"p_range": [p_lo, p_hi]}
    return "mismatch", f"{base}; reported p {op}{pn.text}", {"p_range": [p_lo, p_hi]}


def check_ci_symmetry(row):
    kind = ratio_kind(row)
    est, lo, hi = num(row, "est"), num(row, "lo"), num(row, "hi")
    if not lo.lo() <= hi.hi() or lo.value >= hi.value:
        return "mismatch", "the lower bound is not below the upper bound", {}
    if est.value < lo.value or est.value > hi.value:
        if est.hi() < lo.lo() or est.lo() > hi.hi():
            return "mismatch", f"the estimate {est.text} lies outside its interval [{lo.text}, {hi.text}]", {}
    if kind == "ratio":
        if min(est.lo(), lo.lo(), hi.lo()) <= 0:
            raise NotComputable("non_positive_ratio", "a ratio and its interval must be positive")
        lows = math.log(est.lo()) - (math.log(lo.hi()) + math.log(hi.hi())) / 2
        highs = math.log(est.hi()) - (math.log(lo.lo()) + math.log(hi.lo())) / 2
        where = "log scale"
    else:
        lows = est.lo() - (lo.hi() + hi.hi()) / 2
        highs = est.hi() - (lo.lo() + hi.lo()) / 2
        where = "natural scale"
    if lows <= 0 <= highs:
        return "consistent", f"the estimate is the {where} midpoint of its interval within rounding", {}
    gap = lows if lows > 0 else highs
    return "mismatch", f"on the {where} the estimate is {gap:+.4f} from the interval midpoint, more than rounding explains", {"gap": gap}


def check_sd_se_ci(row):
    n = opt_num(row, "n")
    sd, se, mean = opt_num(row, "sd"), opt_num(row, "se"), opt_num(row, "mean")
    lo, hi = opt_num(row, "lo"), opt_num(row, "hi")
    level = float((row.get("level") or "95").strip()) / 100.0
    dist = (row.get("dist") or "").strip().lower()
    if dist not in {"", "t", "z", "normal"}:
        raise BadRow("dist must be t, z or empty")
    relations = []
    if sd is not None and se is not None and n is not None:
        r = math.sqrt(float(n.fr))
        lo_c, hi_c = sd.lo() / r, sd.hi() / r
        relations.append(("SE = SD / sqrt(n)", overlap(lo_c, hi_c, se.lo(), se.hi()), f"SD/sqrt(n) in [{lo_c:.4g}, {hi_c:.4g}] against SE {se.text}"))
    if mean is not None and se is not None and lo is not None and hi is not None:
        crit, dname = critical(level, n, dist)
        lo_c = (mean.lo() - crit * se.hi(), mean.hi() - crit * se.lo())
        hi_c = (mean.lo() + crit * se.lo(), mean.hi() + crit * se.hi())
        okl = overlap(lo_c[0], lo_c[1], lo.lo(), lo.hi())
        okh = overlap(hi_c[0], hi_c[1], hi.lo(), hi.hi())
        relations.append((f"interval = mean +/- crit x SE ({dname})", okl and okh,
                          f"lower in [{lo_c[0]:.4g}, {lo_c[1]:.4g}] against {lo.text}; upper in [{hi_c[0]:.4g}, {hi_c[1]:.4g}] against {hi.text}"))
    if sd is not None and lo is not None and hi is not None and n is not None:
        crit, dname = critical(level, n, dist)
        r = math.sqrt(float(n.fr))
        lo_c = r * (hi.lo() - lo.hi()) / (2 * crit)
        hi_c = r * (hi.hi() - lo.lo()) / (2 * crit)
        relations.append((f"SD = sqrt(n) x width / (2 x crit) ({dname})", overlap(max(lo_c, 0), hi_c, sd.lo(), sd.hi()),
                          f"SD from the interval in [{lo_c:.4g}, {hi_c:.4g}] against SD {sd.text}"))
    if not relations:
        raise NotComputable("missing_input", "give sd, se and n; or mean, se, lo and hi (with n for a t interval); or sd, lo, hi and n")
    bad = [r for r in relations if not r[1]]
    text = "; ".join(f"{name}: {'ok' if ok else 'fails'} ({why})" for name, ok, why in relations)
    return ("mismatch" if bad else "consistent"), text, {}


def check_n_from_df(row):
    ident = need(row, "identity").lower().replace(" ", "_")
    rep = num(row, "reported_n")
    dfn = num(row, "df")
    if dfn.decimals:
        raise NotComputable("df_not_whole", "a non-whole df points to Welch or a correction")
    df = int(dfn.fr)
    if ident in {"t_independent", "t_two_sample", "correlation", "pearson_r"}:
        implied, formula = df + 2, "N = df + 2"
    elif ident in {"t_paired", "t_one_sample"}:
        implied, formula = df + 1, "N = df + 1"
    elif ident in {"anova_oneway", "oneway_anova"}:
        g = num(row, "groups")
        implied, formula = df + int(g.fr), f"N = df_error + k, k = {g.text}"
    elif ident in {"regression", "linear_regression"}:
        p = num(row, "predictors")
        implied, formula = df + int(p.fr) + 1, f"N = df_residual + predictors + 1, predictors = {p.text}"
    else:
        raise NotComputable("identity_not_named", f"identity '{ident}' is not one of t_independent, t_paired, t_one_sample, correlation, anova_oneway, regression")
    r = int(rep.fr)
    if r == implied:
        return "consistent", f"{formula} gives {implied}, the reported N", {"implied_n": implied}
    direction = "df implies more people than were reported" if implied > r else "df implies fewer people than reported (missing data or exclusions can explain this)"
    return "mismatch", f"{formula} gives {implied}; reported N is {r}; {direction}", {"implied_n": implied, "direction": "implied_above" if implied > r else "implied_below"}


DISPATCH = {
    "grim": check_grim, "grimmer": check_grimmer, "sprite": check_sprite,
    "percent_count": check_percent_count, "sum_parts": check_sum_parts,
    "p_from_stat": check_p_from_stat, "p_from_estimate_ci": check_p_from_estimate_ci,
    "ci_symmetry": check_ci_symmetry, "sd_se_ci": check_sd_se_ci, "n_from_df": check_n_from_df,
}


def run_row(row: dict) -> dict:
    rid = (row.get("id") or "").strip()
    loc = (row.get("location") or "").strip()
    chk = (row.get("check") or "").strip().lower()
    out = {"id": rid, "location": loc, "check": chk, "status": "", "code": "", "message": "", "details": {}}
    try:
        fn = DISPATCH.get(chk)
        if fn is None:
            raise BadRow(f"unknown check '{chk}'; run --list-checks")
        status, msg, details = fn(row)
        out.update(status=status, message=msg, details=details)
    except NotComputable as e:
        out.update(status="not_computable", code=e.code, message=e.message)
    except BadRow as e:
        out.update(status="not_computable", code="bad_input", message=str(e))
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        out.update(status="not_computable", code="bad_input", message=f"{type(e).__name__}: {e}")
    return out


def read_rows(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8-sig", newline="") as fh:
        text = fh.read(8_000_000)
        if fh.read(1):
            raise SystemExit("input is larger than 8 MB; split the table")
    if path.lower().endswith(".json"):
        data = json.loads(text, parse_float=lambda s: s, parse_int=lambda s: s)
        if isinstance(data, dict):
            data = data.get("rows", [])
        if not isinstance(data, list):
            raise SystemExit("JSON input must be a list of row objects or {\"rows\": [...]}")
        rows = [{k: ("" if v is None else str(v)) for k, v in r.items()} for r in data if isinstance(r, dict)]
    else:
        rows = list(csv.DictReader(text.splitlines()))
    if len(rows) > MAX_ROWS:
        raise SystemExit(f"more than {MAX_ROWS} rows")
    for r in rows:
        for k, v in list(r.items()):
            if v is not None and len(v) > MAX_FIELD:
                raise SystemExit(f"field {k} is longer than {MAX_FIELD} characters")
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("table", nargs="?", help="CSV or JSON table of transcribed values")
    ap.add_argument("--json", dest="json_out", help="write every result as JSON")
    ap.add_argument("--tsv", dest="tsv_out", help="write every result as TSV")
    ap.add_argument("--template", action="store_true", help="print the CSV header and exit")
    ap.add_argument("--list-checks", action="store_true")
    a = ap.parse_args(argv)
    if a.template:
        print(",".join(COLUMNS))
        return 0
    if a.list_checks:
        for k, v in CHECKS.items():
            print(f"{k:20} {v}")
        return 0
    if not a.table:
        ap.error("give a table, or --template, or --list-checks")
    try:
        rows = read_rows(a.table)
    except (OSError, json.JSONDecodeError, csv.Error) as e:
        print(f"cannot read {a.table}: {e}", file=sys.stderr)
        return 2
    results = [run_row(r) for r in rows]
    for r in results:
        tag = {"consistent": "ok ", "mismatch": "MISMATCH", "not_computable": "n/c"}[r["status"]]
        code = f" [{r['code']}]" if r["code"] else ""
        print(f"{tag:9} {r['id'] or '-':10} {r['check']:18} {r['location'] or '-':24}{code} {r['message']}")
    counts = {s: sum(1 for r in results if r["status"] == s) for s in ("consistent", "mismatch", "not_computable")}
    print(f"\n{len(results)} rows: {counts['consistent']} consistent, {counts['mismatch']} mismatch, {counts['not_computable']} not computable")
    print("A mismatch is an inconsistency to check against the source. It is not a finding of error or misconduct.")
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8") as fh:
            json.dump({"counts": counts, "results": results}, fh, indent=1)
    if a.tsv_out:
        with open(a.tsv_out, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter="\t")
            w.writerow(["id", "location", "check", "status", "code", "message"])
            for r in results:
                w.writerow([r["id"], r["location"], r["check"], r["status"], r["code"], r["message"]])
    return 1 if counts["mismatch"] else 0


if __name__ == "__main__":
    sys.exit(main())

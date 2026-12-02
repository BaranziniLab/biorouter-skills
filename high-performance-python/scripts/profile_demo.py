"""Profile a slow function with cProfile, fix it, and check both give the same answer.

Invented data only. Standard library only. Run: python3 -I profile_demo.py
"""
import cProfile
import io
import pstats
import random
import time


def make_reads(n, seed=0):
    rng = random.Random(seed)
    genes = [f"GENE{i}" for i in range(500)]
    return [(rng.choice(genes), rng.randint(1, 50)) for _ in range(n)]


def count_slow(reads, genes):
    # Scans the whole list of reads once per gene: n * len(genes) work.
    out = {}
    for g in genes:
        out[g] = sum(c for name, c in reads if name == g)
    return out


def count_fast(reads, genes):
    # One pass, dict lookup per read.
    out = dict.fromkeys(genes, 0)
    for name, c in reads:
        if name in out:
            out[name] += c
    return out


def timed(fn, *args):
    t = time.perf_counter()
    result = fn(*args)
    return result, time.perf_counter() - t


def main():
    reads = make_reads(20_000)
    genes = [f"GENE{i}" for i in range(500)]

    profiler = cProfile.Profile()
    profiler.enable()
    slow, _ = timed(count_slow, reads, genes)
    profiler.disable()
    buf = io.StringIO()
    pstats.Stats(profiler, stream=buf).sort_stats("tottime").print_stats(4)
    print("\n".join(buf.getvalue().splitlines()[:14]))

    slow, t_slow = timed(count_slow, reads, genes)
    fast, t_fast = timed(count_fast, reads, genes)
    same = slow == fast
    print(f"slow {t_slow:.3f} s, fast {t_fast:.4f} s, speed-up {t_slow / t_fast:.0f}x")
    print("PASS" if same and t_fast < t_slow else "FAIL", "(same counts, faster)")
    raise SystemExit(0 if same and t_fast < t_slow else 1)


if __name__ == "__main__":
    main()

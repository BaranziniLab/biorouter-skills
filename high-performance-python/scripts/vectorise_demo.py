"""Loop versus vectorised code on invented data, with equality checks.

Run: python3 -I vectorise_demo.py   (needs NumPy)
"""
import time

import numpy as np


def pairwise_loop(a, b):
    d = np.empty((a.shape[0], b.shape[0]))
    for i in range(a.shape[0]):
        for j in range(b.shape[0]):
            d[i, j] = np.sqrt(((a[i] - b[j]) ** 2).sum())
    return d


def pairwise_vec(a, b):
    # |a|^2 + |b|^2 - 2 a.b, which runs as a matrix product and builds no 3-D temporary.
    sq = (a ** 2).sum(1)[:, None] + (b ** 2).sum(1)[None, :] - 2.0 * (a @ b.T)
    return np.sqrt(np.clip(sq, 0.0, None))


def group_sum_loop(codes, values, n_groups):
    out = np.zeros(n_groups)
    for c, v in zip(codes, values):
        out[c] += v
    return out


def group_sum_vec(codes, values, n_groups):
    return np.bincount(codes, weights=values, minlength=n_groups)


def timed(fn, *args):
    t = time.perf_counter()
    r = fn(*args)
    return r, time.perf_counter() - t


def main():
    rng = np.random.default_rng(0)
    a = rng.normal(size=(200, 10))
    b = rng.normal(size=(150, 10))
    d_loop, t_loop = timed(pairwise_loop, a, b)
    d_vec, t_vec = timed(pairwise_vec, a, b)
    ok1 = np.allclose(d_loop, d_vec, rtol=1e-9, atol=1e-9)
    print(f"pairwise: loop {t_loop:.3f} s, vectorised {t_vec:.5f} s, equal={ok1}")

    codes = rng.integers(0, 50, size=300_000)
    values = rng.random(300_000)
    g_loop, t_loop = timed(group_sum_loop, codes, values, 50)
    g_vec, t_vec = timed(group_sum_vec, codes, values, 50)
    ok2 = np.allclose(g_loop, g_vec, rtol=1e-9)
    print(f"group sum: loop {t_loop:.3f} s, bincount {t_vec:.5f} s, equal={ok2}")

    ok = ok1 and ok2
    print("PASS" if ok else "FAIL")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()

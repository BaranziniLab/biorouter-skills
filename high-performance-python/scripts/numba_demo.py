"""A recurrence that cannot be vectorised, compiled with Numba and checked against pure Python.

Run: python3 -I numba_demo.py   (needs NumPy and Numba; prints SKIP if Numba is missing)
"""
import time

import numpy as np

try:
    from numba import njit
except ImportError:
    print("SKIP: numba is not installed")
    raise SystemExit(0)


def ewma_py(x, alpha):
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, x.shape[0]):
        out[i] = alpha * x[i] + (1.0 - alpha) * out[i - 1]
    return out


ewma_nb = njit(ewma_py)  # same source, compiled


def timed(fn, *args):
    t = time.perf_counter()
    r = fn(*args)
    return r, time.perf_counter() - t


def main():
    x = np.random.default_rng(0).normal(size=2_000_000)

    _, t_first = timed(ewma_nb, x, 0.1)          # includes compilation
    warm = min(timed(ewma_nb, x, 0.1)[1] for _ in range(5))
    small = x[:50_000]
    ref, t_py = timed(ewma_py, small, 0.1)
    got = ewma_nb(small, 0.1)
    same = np.allclose(ref, got, rtol=1e-12)

    per_py = t_py / small.shape[0]
    per_nb = warm / x.shape[0]
    print(f"first call (with compile) {t_first:.3f} s, warm call {warm:.4f} s")
    print(f"per element: python {per_py * 1e9:.0f} ns, numba {per_nb * 1e9:.1f} ns, "
          f"speed-up {per_py / per_nb:.0f}x")
    ok = same and per_nb < per_py
    print("PASS" if ok else "FAIL", "(matches pure Python, faster when warm)")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()

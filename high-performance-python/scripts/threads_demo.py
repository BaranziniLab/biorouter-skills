"""Limit BLAS threads inside parallel workers, and check results match a serial run.

Run: python3 -I threads_demo.py   (needs NumPy, threadpoolctl and joblib)
"""
import os
import time

import numpy as np

try:
    from joblib import Parallel, delayed
    from threadpoolctl import threadpool_limits
except ImportError as e:
    print(f"SKIP: {e.name} is not installed")
    raise SystemExit(0)


def task(seed, limit):
    rng = np.random.default_rng(np.random.SeedSequence(seed))   # one stream per task
    m = rng.normal(size=(400, 400))
    with threadpool_limits(limits=limit):
        for _ in range(10):
            m = m @ m.T
            m /= np.abs(m).max()
    return float(m.sum())


def run(n_jobs, limit):
    t = time.perf_counter()
    if n_jobs == 1:
        res = [task(s, limit) for s in range(8)]
    else:
        res = Parallel(n_jobs=n_jobs)(delayed(task)(s, limit) for s in range(8))
    return res, time.perf_counter() - t


def main():
    cores = os.cpu_count() or 1
    workers = max(1, min(4, cores - 1))
    serial, t_serial = run(1, cores)
    par, t_par = run(workers, 1)
    same = np.allclose(serial, par, rtol=1e-6)
    print(f"cores {cores}, workers {workers} x 1 BLAS thread")
    print(f"serial (all threads) {t_serial:.2f} s, parallel (limited) {t_par:.2f} s")
    print("PASS" if same else "FAIL", "(same results for any worker count)")
    raise SystemExit(0 if same else 1)


if __name__ == "__main__":
    main()

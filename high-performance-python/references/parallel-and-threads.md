# Parallel work and thread limits

Parallel work helps when there are many independent pieces, each long enough to outweigh the cost
of starting it and moving data to it. It hurts when it multiplies memory (each process holds its
own copy) or when libraries underneath also start threads.

## Choose the mechanism

| Work | Use |
|---|---|
| Many files, samples or parameter sets, each pure Python or mixed | `joblib.Parallel` (process workers) or `concurrent.futures.ProcessPoolExecutor` |
| Work inside NumPy, Polars, Numba or I/O (releases the interpreter lock) | threads: `ThreadPoolExecutor`, or the library's own threads, no extra layer |
| Waiting on network or disk | threads, or `asyncio` |
| One big array operation | one process; let BLAS, Polars or Numba use the cores |

Free-threaded Python builds exist but many compiled packages do not yet support them; do not
assume a speed-up from threads on pure Python code without measuring.

## The oversubscription trap

NumPy matrix products use a BLAS thread pool (OpenBLAS, MKL or Accelerate). Polars and Numba run
their own pools. If 8 worker processes each start 8 BLAS threads on an 8-core machine, 64 threads
fight for 8 cores and the run slows down.

Rule: **cores = workers x threads per worker.**

```python
from threadpoolctl import threadpool_limits
from joblib import Parallel, delayed

def task(seed):
    with threadpool_limits(limits=1):          # BLAS threads inside this worker
        ...
        return result

results = Parallel(n_jobs=4)(delayed(task)(s) for s in seeds)
```

Settings by library:

- BLAS and OpenMP: `threadpoolctl.threadpool_limits(limits=n)` at run time (works after import), or
  environment variables `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS` set before the
  process starts. The joblib `loky` backend already caps inner threads for its workers; set it
  explicitly when the count matters.
- Polars: `POLARS_MAX_THREADS` before `import polars`.
- Numba: `numba.set_num_threads(n)` or `NUMBA_NUM_THREADS` before import.
- Inspect what is in use: `threadpoolctl.threadpool_info()`.

## Process workers: data and randomness

- Arguments and results are pickled. Passing a 2 GB array to each task copies it. Pass a file path
  or an index and load inside the worker, or use shared memory (`multiprocessing.shared_memory`)
  or `numpy.memmap` for read-only data.
- Fewer, larger tasks beat many tiny ones. Aim for tasks of at least a few hundred milliseconds,
  or batch them (`batch_size` in joblib).
- Each worker needs its own random stream: `ss = np.random.SeedSequence(seed)`,
  `children = ss.spawn(n_tasks)`, `rng = np.random.default_rng(children[i])`. Results are then the
  same for any number of workers.
- Scripts that start process workers need the `if __name__ == "__main__":` guard, because the
  spawn start method (the default on macOS and Windows) re-imports the module.
- Workers' exceptions come back at the end. Run on two items first to see failures early.

## Check

- Output with 1 worker equals output with N workers (exact for integers, `allclose` for floats,
  after sorting by task id).
- Run time with N workers is below time with 1; if it is not, the work is too small, memory-bound,
  or oversubscribed. See `scripts/threads_demo.py`.

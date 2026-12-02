# Numba

Numba compiles numerical Python to machine code with `@njit`. It pays when a loop over numbers
cannot be written as array operations: running recurrences, per-element branching, custom distance
or kernel code, dynamic programming, simulation steps. It does not help code that is already
vectorised, and it does not support pandas objects, general Python objects or most of the standard
library.

## Minimal pattern

```python
import numpy as np
from numba import njit

@njit(cache=True)
def ewma(x, alpha):
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, x.shape[0]):
        out[i] = alpha * x[i] + (1.0 - alpha) * out[i - 1]
    return out
```

- Pass NumPy arrays and scalars. Convert a DataFrame column with `.to_numpy()` first.
- `@njit` is `@jit(nopython=True)`: it raises an error rather than silently running slowly in
  object mode. Keep it that way.
- The first call compiles (hundreds of milliseconds to seconds). Time a second call. `cache=True`
  stores the compiled code on disk so later processes skip most of the compile.
- A different argument type (int array versus float array) compiles a new version. Keep types
  consistent, or give an explicit signature.
- Allocate arrays outside tight inner loops, and write loops in the array's memory order (last
  index fastest for C-ordered arrays).
- Errors read badly; shrink the function until the failing line shows, and avoid unsupported
  features (dicts of mixed types, strings in hot loops, Python classes).

## Parallel loops

```python
from numba import njit, prange

@njit(parallel=True)
def row_sums(a):
    out = np.empty(a.shape[0])
    for i in prange(a.shape[0]):
        out[i] = a[i].sum()
    return out
```

- `prange` iterations must be independent. Scalar reductions (`total += x[i]`) are recognised, but
  other cross-iteration dependencies give wrong answers without an error.
- Threads: `numba.set_num_threads(n)` at run time, or `NUMBA_NUM_THREADS` before import. Do not
  start parallel Numba inside joblib or process workers without lowering threads
  (parallel-and-threads.md).
- Parallel sums add in a different order from a serial loop: compare with `allclose`.

## Options that change results

- `fastmath=True` lets the compiler reorder and relax floating point rules (including NaN and
  infinity handling). Use it only when the check against the reference passes and NaNs are not
  expected.
- `error_model="numpy"` returns NaN or infinity on division by zero as NumPy does, instead of
  raising; the default raises `ZeroDivisionError`. Pick deliberately.
- Integer arithmetic wraps at 64 bits.

## When not to use it

- Operations already in NumPy, Polars or SciPy (sorting, linear algebra, convolution): the library
  version is as fast and better tested.
- Code that is fast enough: compile time and a new dependency are a cost.
- Short-lived scripts that call the function once on small input: compile time dominates.

## Check

Run the compiled function and its pure Python version (`func.py_func`) on the same small input and
compare with `np.testing.assert_allclose`. Time only warm calls. See `scripts/numba_demo.py`.

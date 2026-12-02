---
name: high-performance-python
description: "Make Python data and numerical code faster and lighter on memory: measure first with cProfile, py-spy, scalene, line_profiler or memray, then vectorise NumPy and pandas, move to Polars lazy queries, compile hot loops with Numba, run work in parallel with thread limits, and cut memory with dtypes, categoricals, chunked reads and memmap. Use when Python code is slow, a script runs out of memory, or a speed-up must be checked against the original result."
license: Apache-2.0
user-invocable: true
metadata:
  version: "1.0.0"
  origin: "in-house"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# High-performance Python

Speed work goes wrong in three ways: tuning code that was never the slow part, making a result
subtly different, and trading time for an out-of-memory crash. The order below avoids all three:
**measure, find the one hot spot, change one thing, check the answer is the same, measure again.**

## Ground rules

1. **Reference first.** Before changing anything, keep the slow version's output on a small input
   (a saved array, a CSV of a few hundred rows). Every faster version must reproduce it
   (`numpy.allclose`, `pandas.testing.assert_frame_equal`, or exact equality for integers and
   strings). A speed-up that changes the answer is a bug.
2. **Measure on realistic size.** A 1,000-row test hides the cost of a 50-million-row run, and a
   cold first call of compiled code (Numba) is not the steady speed. Time a warm call, repeat it,
   and report the median.
3. **Profile before you guess.** Use the tool table below. Optimise the one function that holds most
   of the time or memory, then re-profile; the next hot spot is usually somewhere else.
4. **Invented data for benchmarks and demos.** Generate synthetic arrays with a fixed seed
   (`numpy.random.default_rng(0)`). Do not copy patient-level or otherwise sensitive rows into a
   benchmark, a bug report or a shared profile. See "Profiles can leak" below.
5. **Use what is installed.** Check with `python -c "import polars"` or `uv pip list` first. Never
   install a package, and never run `pip install` into a system Python, without the user's yes;
   when a faster tool is missing, say so and give the fallback. Create environments with `uv venv`
   in the project, as the house style (python-scripting) says.
6. **Stay within the machine.** Count cores with `os.cpu_count()` and leave one free. NumPy's BLAS,
   Polars, Numba and joblib each start their own threads; nested use oversubscribes the CPU and
   gets slower, not faster (see references/parallel-and-threads.md).

## Pick the tool

| Symptom | First tool | Then |
|---|---|---|
| Not sure which function is slow | `python -m cProfile -o out.prof script.py`, read with `pstats` | py-spy for a flame graph without editing code |
| One function slow, which line? | `line_profiler` (`kernprof -l -v script.py`) | rewrite that line |
| Time in native code, or time and memory together | `scalene script.py` | follow its Python versus native split |
| Process already running and slow | `py-spy dump` or `py-spy top` (needs permission, see below) | `py-spy record` |
| Memory grows or peaks too high | `tracemalloc` (standard library) for a quick look, `memray` for allocations by line | references/memory.md |
| Python `for` loop over array rows | vectorise with NumPy | references/vectorising.md |
| pandas `iterrows`, `apply(axis=1)`, repeated concatenation | column-wise pandas, or Polars | references/vectorising.md, references/polars.md |
| Table too big or too slow in pandas | Polars lazy `scan_*` queries | references/polars.md |
| Loop that cannot be vectorised (recurrences, per-element branches, own distance or kernel code) | Numba `@njit` | references/numba.md |
| Many independent jobs (files, samples, parameter sets) | `joblib` or `concurrent.futures` with thread limits | references/parallel-and-threads.md |
| Data does not fit in memory | smaller dtypes, categoricals, chunked or lazy reads, `memmap` | references/memory.md |

Reach for the simplest step that works: a better algorithm or data structure first (a set or dict
lookup instead of a list scan, sorting once, not recomputing inside a loop), then vectorising, then
Polars or Numba, then parallel work. Parallel work multiplies memory use and hides a slow
algorithm; it comes last.

## Workflow

1. Write or find a small, deterministic input and save the reference output.
2. Time the whole program (`time.perf_counter()` around the call, or `hyperfine` if present).
3. Profile; write down the top three entries and their share of the time or memory.
4. Change the top one. Re-run the reference check.
5. Re-time and re-profile. Stop when the next gain is under about 10 percent of the total, or
   when the run is fast enough for its purpose. Say what was changed and the measured before and
   after on the same input and machine.
6. Keep the original slow function next to a test that compares it with the fast one, so a later
   edit cannot silently diverge.

## Profiles can leak

- `py-spy dump --locals` prints the values of local variables. On clinical or other sensitive data
  that prints the data. Leave `--locals` off.
- Flame graphs, `pstats` output and memray reports carry file paths, user names in home folders and
  function names. Check them before they go in an issue, an email or a manuscript supplement.
- Attaching `py-spy` to a process you did not start needs ptrace rights (on macOS, root; on Linux,
  the same user plus a permissive `ptrace_scope`). Do not change system security settings to make
  it work, and do not attach to another person's process. Instead run the script under
  `py-spy record -- python script.py`, or use `cProfile` or `scalene`.
- Never profile with real credentials in the environment of the process.

## Numerical correctness

- Floating point addition is not associative. A vectorised, parallel or `fastmath` sum differs from
  a serial loop in the last digits. Compare with a tolerance (`rtol=1e-9` for float64), never `==`.
- Do not drop float64 to float32 to save memory unless the analysis tolerates about 7 significant
  digits; accumulate sums in float64 even when storing float32.
- Integer dtypes overflow silently in NumPy: check the range before downcasting.
- Random numbers: seed per task (`numpy.random.SeedSequence(seed).spawn(n)`), never one shared
  global state across workers, or results change with the worker count.

## References

- `references/profiling.md`: tools, commands and how to read their output.
- `references/vectorising.md`: NumPy and pandas patterns that remove Python loops.
- `references/polars.md`: Polars expressions, lazy queries, streaming and conversion costs.
- `references/numba.md`: when `@njit` pays, its limits, and warm-up and parallel pitfalls.
- `references/parallel-and-threads.md`: joblib, `concurrent.futures`, and limiting BLAS, Polars and
  Numba threads.
- `references/memory.md`: dtypes, categoricals, chunked reads, `memmap` and measuring peaks.
- `scripts/`: small runnable demos on invented data (see "Scripts" below).

## Scripts

Each script uses only invented data, takes no arguments, writes nothing outside a temporary folder
and prints a comparison with a PASS or FAIL line. Run them with `python3 -I scripts/<name>.py`.

| Script | Needs | Shows |
|---|---|---|
| `profile_demo.py` | standard library | cProfile on a slow function, then the fix, with the profile table |
| `vectorise_demo.py` | NumPy | loop versus vectorised distance matrix, grouped sums with `bincount` |
| `numba_demo.py` | NumPy, Numba | a recurrence that cannot be vectorised, warm-up versus warm timing |
| `threads_demo.py` | NumPy, threadpoolctl, joblib | limiting BLAS threads inside parallel workers |
| `memory_demo.py` | NumPy, pandas | dtype downcasting, categoricals, chunked reads, `memmap` |

## Related skills

- `sql-duckdb-analytics`: SQL over local Parquet, CSV and Excel files with DuckDB. Use it when the
  question is a query over files; use this skill when the work is Python code that is slow or large.
- `high-performance-r`: the same job for R sessions (data.table, arrow, collapse). Use it when the
  code is R.
- `scientific-data-engineering`: choosing formats, chunking, Zarr and dataset versioning. This
  skill speeds up code that reads them.
- `gpu-compute-optimization`: moving Python work to NVIDIA GPUs. Use it only after the CPU
  version is measured and still too slow.
- `python-scripting`: the house style (uv, project `.venv`) these examples follow.
- `research-code-hardening`: making analysis code robust for others; run it after the speed work.

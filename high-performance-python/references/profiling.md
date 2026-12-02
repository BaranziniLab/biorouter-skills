# Profiling Python

Pick the lightest tool that answers the question. All commands below are run on a copy of the
script that reads invented or small data.

## cProfile and pstats (standard library)

```bash
python -m cProfile -o out.prof script.py
python -c "import pstats; pstats.Stats('out.prof').sort_stats('cumulative').print_stats(15)"
```

- `tottime` is time in the function itself; `cumtime` includes what it calls. Sort by `tottime` to
  find the line of work, by `cumtime` to find the slow branch of the call tree.
- It adds overhead to every Python call, so many tiny calls look worse than they are. Native code
  (NumPy, Polars) shows up as one entry for the whole call.
- Inside a notebook or test, wrap only the call: `cProfile.Profile()` with `enable()` and
  `disable()`.

## py-spy (sampling, no code change)

```bash
py-spy record -o profile.svg -- python script.py     # flame graph of a run you start
py-spy top --pid <pid>                                 # live view of a running process
py-spy dump --pid <pid>                                # one stack snapshot, no locals
```

- Sampling costs little and needs no edits, so it suits long jobs.
- `--native` adds C and Rust frames; `--gil` shows only threads holding the interpreter lock.
- Attaching to a running process needs ptrace permission (see SKILL.md, "Profiles can leak").
  Starting the program under `py-spy record -- ...` usually needs none on Linux.
- A flat flame graph with most width in one native library means the Python is not the problem.

## line_profiler (which line)

```python
@profile            # injected by kernprof, no import needed
def slow(x): ...
```

```bash
kernprof -l -v script.py
```

Use it on the one or two functions cProfile named. Remove the decorator afterwards.

## scalene (CPU, memory and copy volume together)

```bash
scalene script.py
scalene --cli --html --outfile report.html script.py
```

It separates Python time from native time and reports memory growth and copy volume per line.
A high "copy" figure on a line points to an array or DataFrame being copied that should be a view.

## memray (allocations)

```bash
memray run -o out.bin script.py
memray stats out.bin
memray flamegraph out.bin
```

Shows which lines allocate the peak, including native allocations. Works on Linux and macOS.

## tracemalloc (standard library)

```python
import tracemalloc
tracemalloc.start()
run()
current, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
```

NumPy reports its array allocations to tracemalloc, so this is enough for a quick peak. It does not
see every native allocation, and it slows the program, so use memray for the full picture.

## Timing a snippet fairly

```python
import time, statistics
def bench(fn, *args, repeat=5):
    fn(*args)                                   # warm-up: caches, compiled code
    runs = []
    for _ in range(repeat):
        t = time.perf_counter(); fn(*args); runs.append(time.perf_counter() - t)
    return statistics.median(runs)
```

Report the median of repeated warm runs on the same input, machine and thread settings. A single
timing is noise. In a notebook, `%timeit` does the same.

## Reading the result

| You see | It usually means |
|---|---|
| One Python function holds most of the time | rewrite it: algorithm, then vectorise, then Numba |
| Time is in `<built-in method ...>` or one library call | the call is already compiled; reduce how often it runs or how much it copies |
| Huge call counts for a small function | a loop calls it per row: vectorise the loop |
| Time in `__getitem__`, `_getitem_`, `iloc` | element-wise pandas indexing in a loop |
| Many threads busy, little progress | thread oversubscription, see parallel-and-threads.md |
| Memory peak far above the data size | copies, wide dtypes, or building a list of objects first |

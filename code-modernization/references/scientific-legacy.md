# Scientific legacy code

Part of `code-modernization`. Read it when the system being moved is research or analysis code (MATLAB, Fortran, SAS, an old Python or R) rather than a business application. The business-rule phases still apply; this guide adds the traps that change numbers without changing anything a compiler or a test of "does it run" can see. Each section ends with the checks that catch them. Pair it with `translation-parity.md` for the comparison table, and with the `research-code-hardening` skill for tolerances, seeds and recovery tests.

## The method

1. **Freeze the legacy output first.** Run the legacy code on a small set of real-shaped inputs (invented or de-identified, never real patient data in a repository) and keep what it writes. These are the golden cases. Label them `UNVERIFIED` if nothing independent has checked them: they show that the port did not change behaviour, not that the old behaviour was right.
2. **Port module by module**, running the golden cases after each module, so a difference points at one module.
3. **Compare within a tolerance derived from the numerics**, written down before the first comparison (`scripts/compare.py` for files, `scripts/parity_table.py` for estimates).
4. **Never tune the tolerance to make a port pass.** A difference above the derived bound has a cause: find it.
5. **Keep the legacy tree read-only,** as everywhere in this skill.

## MATLAB to NumPy, SciPy or Python

| Topic | MATLAB | NumPy | What to do |
|---|---|---|---|
| Index origin | starts at 1 | starts at 0 | convert every index, loop bound and stored index file once, in one place |
| Slice end | `a(2:5)` includes element 5 | `a[1:5]` excludes index 5 | write `a[start-1:end]` when translating |
| Array order | column-major, `reshape` fills columns | row-major by default | `reshape(..., order="F")`, and check any `flatten` or `ravel` |
| `*` | matrix product | elementwise | translate `A*B` to `A @ B` and `A.*B` to `A * B` |
| `'` | conjugate transpose | `.T` does not conjugate | `.conj().T` for complex data |
| `std`, `var` | normalise by N - 1 by default | normalise by N by default | `np.std(x, ddof=1)`; MATLAB `std(x, 1)` is `ddof=0` |
| Default dimension | first non-singleton dimension | all elements flattened (`axis=None`) | pass `axis` explicitly everywhere |
| `round` | half away from zero | half to even (`np.round`) | write a half-away rounding function if the output is rounded for display or binning |
| `mod` and `rem` | `mod` takes the sign of the divisor, `rem` of the dividend | `np.mod` follows the divisor, `np.fmod` the dividend | pick by sign convention, and test negative inputs |
| Integer types | arithmetic saturates and rounds (`int8(200)` is 127) | wraps around | cast with care, test the limits |
| `max`, `min`, `mean` with NaN | `max` ignores NaN; `mean` propagates | `np.max` propagates; use `np.nanmax` | choose per call, and test a NaN input |
| Ranges `0:0.1:1` | includes the end when it fits | `np.arange` may overshoot or drop it | build with `np.linspace`, or compute the count |
| Quantiles | `prctile` and `quantile` use their own interpolation rule | default is linear interpolation of order statistics | pass the `method` that matches, and test a small sample |
| `interp1` outside the range | NaN | `np.interp` clamps to the end values | pass `left` and `right`, or mask |
| `A \ b` | picks a method from the structure of A; least squares when A is not square | `np.linalg.solve` needs a square matrix | `np.linalg.lstsq` for the rectangular case; compare residuals |
| Random numbers | `rand`, `randn`, `rng` | different generators and algorithms | the draws cannot be matched; compare distributions, or write the legacy draws to a file and load them in both |

Checks: golden outputs for each function with arrays of unequal dimensions (a non-square matrix, a row and a column vector), a single negative number for rounding and `mod`, a vector with a NaN, and a one-element array. MATLAB's implicit expansion and its habit of treating a 1 by N and an N by 1 array alike are a frequent source of silent shape errors.

## Fortran to Python or Julia

- **Array layout.** Fortran and Julia store arrays column-major and number from 1 by default; NumPy is row-major from 0. A Fortran array may also declare any lower bound (`real :: a(-5:5)`), so read declarations rather than assuming 1.
- **Default real is single precision.** A bare `real` is 32 bits unless the compiler is told otherwise (`-fdefault-real-8` and similar), and `1.0` is a single literal while `1.0d0` is double. A legacy result that depends on single precision will not match a double precision port. Find which precision the legacy build used, and port that, then move to double on purpose and measure the difference.
- **Implicit typing.** Without `implicit none`, a name starting with I to N is an integer and any other is real, so a misspelled variable is a new variable. Look for it in the legacy source before porting, as it may mean the legacy code is already wrong.
- **Integer division.** Fortran truncates toward zero. Python's `//` floors, and Julia's `div` truncates while `fld` floors. Test negative operands.
- **`MOD` and `SIGN`, `NINT`, `INT`.** `MOD` takes the sign of the dividend (Julia's `rem`, not `mod`); `NINT` rounds half away from zero and `INT` truncates.
- **Loops.** The trip count of `DO i = a, b, s` is fixed when the loop starts; modifying the bound inside does nothing. Ranges include both ends.
- **State.** `COMMON` blocks, `SAVE`, `EQUIVALENCE` and `DATA` statements share or keep state between calls. Make every one an explicit argument, a class field or a returned value, and test a call twice in a row.
- **Arguments are passed by reference.** A subroutine may overwrite its inputs. List each `intent(inout)` and `intent(out)` argument and return them.
- **Compiler flags change results.** Optimisation level, fast-math, fused multiply-add and extended-precision registers can reorder or fuse operations, so the legacy results are only reproducible with the legacy flags. Record them, and expect the port to differ in the low digits.
- **Uninitialised variables** that a compiler happened to zero are a hidden input. Run the legacy code with the compiler's checks for them switched on, to see whether any matter.
- **Libraries.** If the Fortran calls a LAPACK or BLAS routine, call the same routine (SciPy exposes them in `scipy.linalg.lapack` and `scipy.linalg.blas`; Julia's `LinearAlgebra` wraps them) rather than reimplementing it, at least for the first pass.
- **Safest route for large codes.** Wrap the legacy routine behind a Python or Julia function first (`f2py`, `iso_c_binding`, or a command-line call with files), capture its outputs as golden cases, and port routine by routine behind the same function signature.

## SAS to R

| Topic | SAS | R | What to do |
|---|---|---|---|
| Missing numbers in a comparison | missing is smaller than every number, so `x < 5` is true for a missing `x` | `NA < 5` is `NA`, and `filter()` drops it | rewrite each condition and say what happens to missing rows |
| Counts and means | procedures drop missing values and `N` counts the non-missing | `na.rm` defaults to `FALSE` | pass `na.rm = TRUE` knowingly, and compare `N` |
| Event definition in a logistic model | models the lower ordered level of the response unless told `descending` | `glm` models the second factor level as the event | align the levels explicitly and compare the sign of the coefficients |
| Sums of squares | `PROC GLM` reports Type I and Type III | `anova()` is sequential (Type I) | read the Type III table and use `car::Anova(type = 3)` with the same contrasts, which also need to match |
| Mixed models | default REML, and a stated denominator degrees-of-freedom method | `lme4` gives no p-values by default; `lmerTest` and `pbkrtest` offer methods | state the method on both sides |
| Merge | `MERGE ... BY` matches rows in order and does not form every combination for many-to-many keys | joins form every combination | check key uniqueness on both sides before translating |
| By-group processing | `FIRST.` and `LAST.` need sorted data, and `PROC SORT NODUPKEY` keeps the first row of each key | explicit grouping | sort with a full key and test ties |
| Dates | days since 1 January 1960 | days since 1 January 1970 | convert at the boundary and test a known date |
| Character comparison | trailing blanks do not matter in `=` | they do | trim on both sides before comparing |
| Character length | the first assignment fixes the length, and a longer value is cut off | no limit | look for truncated labels in the legacy output |
| `ROUND` | half away from zero | half to even | write a half-away function if values are rounded in the output |
| Percentiles | default definition 5 | default type 7 | pass `type` to match, and test a small sample |
| Weights and survey procedures | the survey procedures use their own variance estimators | `survey` package | compare the design settings first, then the estimates |

Checks: run the SAS logs for notes about missing values, character truncation and uninitialised variables, since each is a place where the legacy result depends on an implicit rule, and carry every such note into a test.

## Python 2 to 3

- `/` on two integers gives a float in Python 3. Search for every division and decide `/` or `//` per case; `from __future__ import division` in the legacy code shows where the authors thought about it.
- `round` rounds half to even and returns an integer when called with one argument.
- Text and bytes are different types. Check every file opened, every string read from a binary format, and every hash or checksum input. Pass `encoding` explicitly to `open`; the default follows the locale.
- Dictionary views, `zip`, `map`, `filter` and `range` return iterators or views, not lists. Look for indexing and for two passes over one.
- Ordering of mixed types raises `TypeError`, and `sort(cmp=...)` is gone.
- The hash of a string is randomised per process, so any output that depends on set order differs run to run (`research-code-hardening`, `references/determinism.md`).
- `pickle` files written under Python 2 need `encoding="latin1"` (or `bytes`) to load in Python 3, and a file you did not make is untrusted input: do not unpickle it. NumPy and HDF5 readers may return bytes where Python 2 returned text.
- Automatic converters (`2to3`, `futurize`) are a start. Run the golden cases, run with `python -bb` to turn bytes and text comparisons into errors, and read every changed division.

## R version moves

- **R 3.6.0** changed the default `sample()` algorithm, so the same seed draws different samples before and after (see `research-code-hardening`, `references/determinism.md`). Any permutation, bootstrap or split made with `sample` changes.
- **R 4.0.0** made `stringsAsFactors = FALSE` the default in `data.frame` and `read.table`, and made a matrix also an `"array"`, so code such as `class(x) == "matrix"` returns a vector of two values.
- **R 4.2.0** made a condition of length greater than one in `if` an error, and **R 4.3.0** did the same for `&&` and `||`. These are loud, but the earlier behaviour used only the first element, so a legacy result may have been computed on the first element only.
- Locale collation changes the order of strings in `sort` and `order`; set it explicitly (`method = "radix"` or the `C` locale) when order matters.
- Packages are retired, renamed or change their defaults between releases (`sp`, `rgdal` and `rgeos` gave way to `sf` and `terra`; `dplyr` changed grouping and join messages). Record package versions with a lockfile (`renv`), and read the news file of each package across the move.
- Bioconductor releases tie to an R version, so a move may change the version of every Bioconductor package and the annotation behind it.

Checks: rerun the legacy analysis under both versions on the golden inputs and diff the outputs before changing any code. The differences that appear without any edit are the version's own, and they decide what the port must preserve.

## What to deliver

For each module moved: the golden cases and where they came from, the tolerance and its derivation, the parity table (`translation-parity.md`), every difference classified, and the legacy behaviours a person decided to keep or to correct.

# Stata correctness gotchas

Written for Biorouter from general Stata practice; no upstream text is used.
Each item is a way a do-file runs without error and produces a wrong number.

**Not run here.** Stata is not installed in the build environment, so the Stata
snippets are not executed. The shell command for scanning a log was run on an
invented log file.

## Missing values sort high

In Stata a missing numeric value is larger than every number, so
`replace flag = 1 if income > 50000` also flags every missing income, and
`sort` places missing last. Write `if income > 50000 & !missing(income)`. The
same trap catches every "greater than" comparison inside `gen`, `replace`, `keep`
and `drop` that runs before missing values have been handled.

```stata
gen high = income > 50000 if !missing(income)   // missing stays missing
```

Also: `gen y = x if cond` leaves y missing where `cond` fails; later sums,
regressions and means silently drop those rows, so check the count after every
derived variable (`count if missing(y)`).

## Look at `_merge` before asserting

A merge creates `_merge` (1 master only, 2 using only, 3 matched). Tabulate it
first, then decide what each unmatched row means; do not `drop if _merge != 3` in
the same breath, and do not `assert _merge == 3` without having seen the table.

```stata
merge m:1 firm_id year using firms, gen(m_firms)
tab m_firms
assert m_firms != 2           // using-only rows would be a data error here
keep if m_firms == 3          // only after reading the table
drop m_firms
```

`merge 1:1` on a key that is not unique fails with an error; `m:1` hides
duplicates on the using side only if the keys are unique there, so run
`isid firm_id year` on the using file. Use the option form
`merge ..., assert(match)` or `keep(match)` only when the match rate is already
known. Check `duplicates report` before and after.

## Weights are four different things

`fweight` is a frequency (each row stands for several identical observations),
`aweight` is inverse variance (averages of groups of different size), `pweight`
is sampling weight (inverse selection probability, gives robust variances), and
`iweight` has no statistical meaning beyond a programmer's convenience. Survey
data wants `pweight` or `svyset` with strata and clusters
(`survey-weights-complex-samples`), never `aweight` by habit. With
`reghdfe`, `ivreghdfe` and `ppmlhdfe`, weight types are limited; read `help
reghdfe`.

## `capture` hides failure

`capture` runs a command and swallows its error; the do-file continues on stale
data or an old estimation result. Use `capture noisily`, or test the return code
and stop.

```stata
capture noisily reghdfe y x, absorb(id year) vce(cluster id)
if _rc {
    display as error "reghdfe failed with r(" _rc ")"
    exit _rc
}
```

## `e()` results are overwritten by the next estimation command

Anything read from `e()` or `r()` belongs to the most recent command. Store what
you need straight after the command that produced it: `estimates store m1`,
`eststo`, `estadd scalar`, or a `scalar` / `local` assignment.

```stata
reghdfe y x, absorb(id year) vce(cluster id)
estadd scalar nclust = e(N_clust)      // before the next regression runs
eststo m1
```

A table built later from `e(N)` after an unrelated `summarize` or `tabulate`
shows the wrong sample size or none.

## Frames and `preserve`

Frames (Stata 16 and later) hold several datasets at once; use them instead of
`preserve` / `restore` inside long loops, and link with `frlink` / `frget`
instead of a series of `merge` and `drop`. `restore` after an error leaves the
modified data in place. With frames, name the frame you are in (`frame`), and
`frame change default` before `clear`.

## Sort order is not stable unless you say so

`sort id` leaves ties in an unspecified order and the order can change between
runs, so anything that depends on row order (`_n`, `by`-lags, random draws after
`sort`) is unreproducible. Sort on a unique key, or `sort id, stable`, run
`isid` first, and call `set seed` before any random step. Panel lags with
`xtset` return missing across gaps in time, which is correct but changes the
sample; `tsset` and `xtset` gaps are worth a `xtdescribe`.

## Types, precision and strings

Store ids, money and anything large as `double`; default `float` keeps about 7
digits, and `float` ids collide silently. `destring` with `force` turns bad text
into missing without telling you; use `destring, gen()` and check with `list`.
Merging a string id to a numeric id fails or matches nothing.

## Clustering and small-sample options

`regress, robust` is HC1; `vce(cluster id)` applies the finite-sample correction
`G/(G-1)` and `(N-1)/(N-K)`, and `reghdfe` handles degrees of freedom for
absorbed effects differently from `areg` and from `xtreg, fe`. State the
variance option, and compare with R or Python only after matching the corrections
(`exhibits.md`, the two-engine check). `reghdfe` drops singleton groups by
default and reports the count.

## Search the log for return codes

Run the project non-interactively with a text log (`stata-mp -b do master.do`),
then read the log for errors. Stata prints a failure as a line `r(111);` (the
number is the return code) and, under `capture`, the code may appear only
where you print it. A scan that you can put in a script:

```sh
# list every return-code line with its line number; empty output means none
grep -nE '^r\([0-9]+\);' logs/master.log
# a non-zero exit when any is found, for a build script
! grep -qE '^r\([0-9]+\);' logs/master.log
```

Also grep for the words `variable .* not found`, `no observations` and
`invalid syntax`, and compare `N` in the log with the number the paper reports.
A log with no `r()` line still needs its sample sizes checked, because many
wrong-answer bugs raise no error.

## Reproducibility

`version 18` (or the version used) at the top; one set of globals for paths;
`set seed` before random steps; packages vendored into the project's `ado`
folder; a master do-file that runs everything; and a final check that deleting
intermediate files and rerunning reproduces every table
(`replication-package-audit`).

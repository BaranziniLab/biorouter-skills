# Growth curves

Biorouter-written. `scripts/growth.py` takes `time`, `od` and optional `group` and `curve` (one id per well or culture). Each curve is analysed on its own.

## What is reported

- **Maximum specific growth rate** `mu_max`: the steepest slope of `ln(OD)` over a sliding window of `--window` points (default 5), with its standard error and the window's times and r squared. **Doubling time** is `ln 2 / mu_max`.
- **Lag**: the time at which the tangent of that window meets the starting level (the mean of the first 3 points of `ln(OD)`). Reported only when it falls inside the observed times.
- **Plateau**: the mean of the last 3 points, reported only when the last 4 points are flat (slope under 10 percent of `mu_max`). Otherwise the script says the plateau was not reached and reports nothing.
- **Modified Gompertz** (Zwietering): `ln OD = ln N0 + A exp(-exp(mu e / A (lag - t) + 1))`, with t intervals for `mu_max` and `lag`. The model's fitted plateau is printed only when the data reach one. The model and the window method can differ; a gap above 25 percent in `mu_max` is flagged. State which you report and why. The Gompertz model forces a particular curve shape; a diauxic or noisy curve will not fit it.

## What the script needs from you

- `--blank` (a stated blank OD, subtracted) or an acknowledgement that the values are already blank-corrected, which the result records.
- `--od-linear-max`: the OD above which your reader stops being linear, measured by a dilution of dense culture. Points above it are excluded and listed. Or `--od-unchecked`, which adds a finding. At high OD the reader under-reads, which flattens the plateau and lowers both the rate and the carrying capacity.
- An OD at or below 0 after the blank is an error, not a point to delete quietly.
- `--time-unit`, written into the result.

## Traps

- A window at the very end of the series: exponential growth may not have ended. The script flags it. A window at the start: no lag is captured.
- Fewer than 12 time points: the window method is coarse; sample more densely around the expected exponential phase.
- OD is not cell number beyond the reader's linear range, and it changes with cell size and shape between conditions. Compare rates between conditions only when the OD-to-biomass relation is similar, or calibrate with counts.
- Wells in one plate are not independent replicates of a strain; independent cultures are. Summarise per independent culture with `replicates.py`.
- Evaporation in edge wells distorts long runs (`plate-qc.md`).

## Reference

Zwietering MH, Jongenburger I, Rombouts FM, van 't Riet K. Modeling of the bacterial growth curve. Appl Environ Microbiol 1990;56:1875-1881. Cited from memory of the literature, not re-read here.

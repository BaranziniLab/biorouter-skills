# NCA interpretation and absolute bioavailability

> **Source.** Adapted from the ToolUniverse `tooluniverse-pharmacokinetics` guide (Apache-2.0, Shanghua Gao and the ToolUniverse team). The wording is Biorouter's. The ToolUniverse runtime (`tu run ...` calls) is not used; `scripts/nca.py` and `scripts/bioavailability.py` do the arithmetic. Where this page differs from the guide, the difference is listed under "Where this skill differs".

Non-compartmental analysis (NCA) turns one concentration-time profile into model-free exposure quantities. It is the usual first pass for measured data and for comparing exposure between doses, routes or formulations. It gives no mechanism: for separate absorption and distribution rates use a compartmental or population model.

## Prepare the data

| Issue | What to do |
| --- | --- |
| Units | One time unit, one concentration unit, one amount unit. CL and volume come back in the derived units, so a wrong concentration unit silently rescales them. |
| Route | CL and V mean clearance and volume only after intravenous dosing. After oral or other extravascular dosing they are apparent (CL/F, V/F). |
| Time zero | After an intravenous bolus, record a C0 only if it was measured or estimated independently. The helper starts AUC at the first retained sample and does not back-extrapolate. |
| BLQ | Say how each position was handled. Samples before the first quantifiable one are usually set to zero; a quantifiable-then-BLQ tail is usually left out of the terminal fit; an embedded BLQ needs a stated rule. `nca.py` applies one global rule, so position-specific handling is preprocessing you document. |
| Sampling | A defensible half-life needs at least three samples clearly in the log-linear decline after the peak. Without them AUC to infinity is mostly extrapolation. |
| Dosing | A single dose gives AUC to infinity. At steady state analyse one interval and say that steady state was demonstrated, not assumed. |

## Reading the output

| Quantity | Meaning | Sanity checks |
| --- | --- | --- |
| Cmax, Tmax | Observed peak and its time. | After an intravenous bolus the first sample is usually the peak; a later Tmax after IV suggests distribution or a sampling problem. After an oral dose Tmax shows the absorption phase. Report as observed, never interpolated. |
| AUC to last, AUC to infinity | Exposure; AUC to infinity adds the last concentration over lambda_z. | Percent extrapolated above about 20% means AUC to infinity, CL and V mostly reflect the terminal fit. Report AUC to last as well and note the sampling limit. |
| lambda_z, half-life | Terminal rate and half-life. | Look at the window, the point count, the adjusted R2 and the span in half-lives. The ToolUniverse guide trusts a fit at R2 of about 0.95 or better with at least three points; this skill treats such numbers as flags to look at, not acceptance rules. |
| CL, CL/F | Dose over AUC to infinity. | Apparent after extrapolated or oral data. |
| Vz, Vz/F | CL over lambda_z. | Differs from Vss; do not quote one as the other. |
| MRT, Vss | Mean residence time; Vss is CL times MRT. | Vss needs intravenous data. Infusion needs the mean input time removed. |

## Absolute bioavailability

F = (AUC after extravascular dose / that dose) over (AUC after intravenous dose / that dose), both as AUC to infinity from the same rule and in the same units. It needs the same drug by both routes, ideally in the same people, ideally dose-normalised. Results near 1 mean nearly complete absorption with little first-pass loss; low values mean poor absorption or high first-pass metabolism. An F above 1 means a data or unit error, a changed clearance between periods, or a dose record that is wrong; recheck before reporting. `scripts/bioavailability.py` computes it and flags F above 1 and below 0.05.

## Quality traps to state in any report

- More than about 20% of AUC extrapolated: do not present AUC to infinity, CL or V as reliable.
- A weak terminal fit (low adjusted R2, fewer than three points, short span): the half-life is uncertain, and so is everything built on it.
- Apparent parameters from oral data presented as true clearance or volume.
- Flip-flop kinetics: when absorption is slower than elimination, the "terminal" slope reflects absorption. Suspect it when the oral half-life is much longer than the intravenous one; `fit_compartmental.py` flags a fitted ka below the terminal rate constant.
- Units: check the unit of every column before computing.
- Single-dose assumptions applied to a steady-state profile.
- AUC accuracy depends on sampling around the peak and in the terminal phase.

## Where this skill differs from the ToolUniverse guide

- The guide's script drops every BLQ after the first quantifiable sample, including an embedded one, and chooses the terminal window by the highest plain R2, which favours short windows. `nca.py` keeps BLQ under a stated global rule, starts the window after Tmax, and chooses by adjusted R2 with a tolerance.
- The guide describes a tool call that needs the ToolUniverse runtime. This skill needs only the pinned numpy and scipy and runs offline.
- Absolute bioavailability is the same formula; the paired-table summary, the F-above-1 finding and the geometric interval are additions here.

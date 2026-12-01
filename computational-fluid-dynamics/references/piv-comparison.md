# Particle Image Velocimetry and comparison with a simulation

> This page rewrites, in Biorouter's words, the K-Dense `openpiv` skill (OpenPIV Team, BSD-3-Clause, reviewed there against openpiv 0.26.1). OpenPIV is not installed in the Biorouter build of this page, so the call sequence below was not run here; it follows the upstream review, and the comparison helpers in `scripts/verification.py` were tested on invented arrays.

PIV measures a velocity field by following tracer particles between two images taken a known time apart. It is the usual experimental partner of a flow simulation, so how it was processed decides how it can be compared.

## Processing, in order

1. **Image pair and time.** Frame A and frame B separated by `dt`. Keep the calibration (pixels per millimetre) and `dt` with the data; a wrong `dt` rescales every velocity.
2. **Preprocessing and masks.** Remove static background, handle walls and reflections with masks, and use floating-point images to avoid unsigned-integer wrap-around when subtracting. Inspect the masks on both frames before analysis.
3. **Interrogation windows.** Cross-correlate small windows between the frames. Set the window size, overlap and search area:
   - Larger windows correlate better and resolve less detail. Typical windows run from 16 to 128 pixels.
   - Overlap of 50 to 75 percent of the window raises vector density and cost, but neighbouring vectors become correlated rather than independent.
   - The search area in the second frame must be at least as large as the window; its stride is the search size minus the overlap, so the overlap must stay smaller than the search area.
   - Rules of thumb: the largest displacement under about a quarter of the window, and 5 to 10 particles per window.
4. **Validation of vectors.** Flag spurious vectors by signal-to-noise ratio of the correlation peak, by a global velocity range, and by a local median test. The two signal-to-noise definitions in OpenPIV (peak to mean and peak to peak) are on different scales, so a threshold chosen for one means nothing for the other. Typical peak-to-peak thresholds are about 1.05 to 1.3.
5. **Replacement and smoothing.** Replace flagged vectors by interpolation from neighbours, a few iterations at most, and report the fraction replaced. A high replacement fraction in a region means the measurement is missing there, not that it was repaired.
6. **Scaling and coordinates.** Convert pixels to physical units; image coordinates run downward, so convert to a right-handed frame and flip the sign of the vertical velocity consistently.

A minimal sequence (OpenPIV 0.26 names; verify against your pinned version):

```python
from openpiv import tools, pyprocess, validation, filters, scaling
u, v, s2n = pyprocess.extended_search_area_piv(
    frame_a.astype("float32"), frame_b.astype("float32"),
    window_size=32, overlap=12, dt=dt, search_area_size=38,
    correlation_method="linear", normalized_correlation=True,
    sig2noise_method="peak2peak")
x, y = pyprocess.get_coordinates(frame_a.shape, search_area_size=38, overlap=12)
bad = validation.sig2noise_val(s2n, threshold=1.05)      # True marks a spurious vector
u, v = filters.replace_outliers(u, v, bad, method="localmean", max_iter=3, kernel_size=2)
```

A true value `True` in the flag array means the vector is spurious; do not select good vectors with the flag directly.

## What PIV can and cannot give

- **A window average**, not a point value. Small scales inside a window are filtered, and strong gradients inside a window cause bias. The measurement has a spatial resolution on the order of the window.
- **Two components in a plane** for standard 2-D PIV; stereo or tomographic PIV adds the third. Out-of-plane motion loses particle pairs and adds error.
- **Derived quantities amplify noise.** Vorticity, strain rate and turbulence statistics come from differences of neighbouring vectors; smoothing and overlap choices change them. `scripts/verification.py` has a central-difference `vorticity` helper with a test on a solid-body rotation, whose vorticity is twice the rotation rate.
- **Uncertainty** comes from the correlation peak location (a fraction of a pixel under good conditions), tracer fidelity (do the particles follow the flow?), calibration, timing, illumination and the number of image pairs averaged for statistics. Estimate it per measurement, not from a rule of thumb.

## Comparing PIV with a simulation

1. **Common frame and grid.** Same coordinate origin, orientation, units and plane. Interpolate the simulation onto the PIV grid (not the reverse, which invents data); the helper `compare_fields` requires equal shapes.
2. **Match the resolution.** Average the simulated field over the PIV window (`verification.window_average`, an n by n box mean, NaN-aware) before comparing. Otherwise small scales that PIV filters out will appear as simulation error.
3. **Match the quantity.** Compare mean fields with mean fields and fluctuation statistics with the same statistics over a comparable number of samples. A single PIV frame is not a mean.
4. **Mask.** Exclude walls, reflections, regions where most vectors were replaced, and points outside the laser sheet. State the share of points kept.
5. **Metrics.** `verification.compare_fields` returns the root mean square difference, the bias (simulation minus PIV), the relative L2 error against the PIV norm and the Pearson correlation, with the valid point count. Use several; correlation alone ignores offset and scale.
6. **Uncertainty.** Put the PIV uncertainty in as `u_D`, the simulation's grid-convergence uncertainty as `u_num` and the input uncertainty as `u_input` in `verification.validation_comparison`, and read the result as in `verification-and-validation.md`. A difference smaller than the PIV uncertainty is not a model error.
7. **Profiles and integrals.** Compare profiles along lines and integral quantities (flow rate through a plane, a vortex position and strength) as well as point-by-point fields; these are less sensitive to local noise.

## What to record

Image pair identifiers and the number of pairs, calibration and `dt`, window, overlap and search area, validation thresholds, the fraction of replaced vectors, the mask, the OpenPIV version and Python environment, and the interpolation and averaging applied to the simulation.

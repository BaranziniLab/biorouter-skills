# Signals and spectra

> Made by the Baranzini Lab (Wanjun Gu, UCSF). Written for Biorouter. The astropy.modeling
> names are those documented for Astropy 8; check them against the installed version with
> `dir(astropy.modeling.models)`. Numbers in the examples are invented, and the relations
> quoted were checked with NumPy and SciPy.

Spectra come from time series (a detector read out in time) and from instruments that already
return intensity against wavelength or frequency. The same traps recur: a frequency axis in
the wrong units, a window that changed the amplitude, a filter that shifted the peak, and a
line fit whose width is set by the instrument. Run `scripts/spectral_check.py` first on any new
time series; it reports the sampling regularity, the Nyquist limit, the spectral peak, a Welch
peak and a Parseval check:

```bash
python3 scripts/spectral_check.py samples.csv --fs 1000
python3 scripts/spectral_check.py --demo
```

## Sampling and resolution

- The highest frequency that can be represented is the Nyquist frequency, `fs / 2`. Energy above
  it does not vanish; it **aliases** into the band below. Filter before sampling or before
  decimating, never after.
- Frequency resolution of a record of `N` samples is `fs / N` (the inverse of its duration).
  **Zero-padding interpolates the spectrum; it does not improve resolution.** Two lines closer
  than `fs / N` stay merged however much you pad.
- Irregular sampling breaks the FFT. Check the spread of time steps; for unevenly sampled
  data use `scipy.signal.lombscargle`, whose frequency argument is **angular** (`2 * pi * f`),
  or interpolate with a documented method and say what it assumes.

## FFT conventions

- NumPy and SciPy compute `X[k] = sum x[n] exp(-2j * pi * k * n / N)` with no scaling forward and
  `1/N` on the inverse. Many physics texts use the opposite sign in the exponent; a phase
  or a time shift then has the wrong sign. State the convention in the report.
- `rfft` and `rfftfreq(n, d=1/fs)` for real input; `fftshift` only for display.
- Amplitude of a sinusoid: for a rectangular window the one-sided amplitude is `2 |X[k]| / N`.
  With a window `w`, divide by `sum(w)` instead of `N`, or the peak height is wrong.
- Parseval: `sum |x|^2 = (1/N) sum |X|^2`. When the time-domain power and the integral of the
  power spectral density disagree by more than rounding, the scaling is wrong.
- Cyclic frequency (Hz) and angular frequency (rad/s) differ by `2 pi`. A line width quoted
  in one and converted as if in the other is off by 6.28.

## Windows and leakage

A finite record is a rectangle in time, which smears every line across neighbouring bins
(leakage). A window trades leakage against resolution.

| Window | Use | Note |
| --- | --- | --- |
| Rectangular | Exactly periodic data, transients that fit the record | Highest leakage |
| Hann | General spectral estimation | Equivalent noise bandwidth 1.5 bins |
| Flat-top | Reading the amplitude of a tone accurately | Wide main lobe, poor resolution |
| Kaiser (beta chosen) | When sidelobe level must be set | Tunable |

The **equivalent noise bandwidth** `ENBW = fs * sum(w^2) / sum(w)^2` (in Hz) converts between
per-bin power and power per hertz; for Hann it is 1.5 bins (checked). Peak position can be
refined past the bin spacing by parabolic interpolation of the log magnitude, which
`scripts/spectral_check.py` does; its accuracy depends on the window and the noise.

## Power spectral density with Welch's method

`scipy.signal.welch(x, fs, window="hann", nperseg=M, noverlap=M // 2)` averages the spectra of
overlapping segments.

- **Variance against resolution.** Resolution is `fs / M`; averaging `K` independent segments
  cuts the relative scatter of each point to about `1 / sqrt(K)`. Longer segments resolve lines;
  shorter segments give a smoother estimate. Choose `M` from the narrowest feature you must
  resolve, not from convenience.
- `scaling="density"` gives power per hertz (units squared per Hz); `scaling="spectrum"` gives
  power per bin, appropriate for reading the height of a tone. Mixing them changes peak height
  by the ENBW.
- Remove the mean or a trend (`detrend`); a large offset leaks into the low bins.
- A single periodogram of a noisy record is **not** consistent: its scatter does not shrink as
  the record grows. Average (Welch) or smooth, and show the uncertainty band.

## Filtering

- **Design as second-order sections.** `butter(N, Wn, btype, fs=fs, output="sos")` and
  `sosfilt`; the transfer-function form (`b`, `a`) loses precision for orders above about 4.
- **Zero-phase filtering** (`sosfiltfilt`, `filtfilt`) runs the filter forward and backward,
  so the phase shift cancels and the magnitude response is squared (a Butterworth of order
  4 acts like order 8 in magnitude). Use it offline for peaks that must not shift. It is not
  causal, so it cannot be used on a live signal, and it pads the ends (`padlen`) because the
  edges carry transients.
- A causal filter delays the signal; a linear-phase FIR with `numtaps` taps delays it by
  `(numtaps - 1) / 2` samples. Subtract that delay before comparing event times.
- Filter order and cutoff are choices that shape the result. Report them, and plot the
  frequency response next to the data.

## Resampling

- Reduce the rate with `scipy.signal.resample_poly(x, up, down)` or `decimate`, which apply an
  anti-aliasing filter. Dropping every `k`th sample (`x[::k]`) aliases.
- `scipy.signal.resample` is an FFT method that assumes the record is periodic; it rings at
  discontinuities and edges.
- To place data on a new grid (calibrating a wavelength axis, merging orders), interpolate
  with cubic or smoothing splines and keep the original points; do not interpolate noise
  and then fit it as if the points were independent.

## Deconvolution

Removing an instrument response is ill-posed: noise at frequencies where the response is
small is amplified without limit.

- `scipy.signal.deconvolve` is polynomial division; it is exact for noise-free data and
  useless for noisy data.
- A regularised inverse (Wiener-type) filter is a safer first choice:
  `X = Y * conj(H) / (|H|^2 + lambda)` with `lambda` set from the noise-to-signal ratio.
  Report `lambda`, and the point spread or line shape function used and where it came from.
- For non-negative signals such as spectra and images, Richardson-Lucy iterations keep the
  result positive; stop early, because late iterations fit the noise.
- Prefer **forward modelling**: fit the true line shape convolved with the measured response
  to the data, which needs no inversion and gives uncertainties.

## Line fitting

Choose the shape from the physics:

| Shape | Origin | Width |
| --- | --- | --- |
| Gaussian | Doppler, instrument response, Gaussian noise sources | FWHM = 2 sqrt(2 ln 2) sigma = 2.3548 sigma |
| Lorentzian | Natural and pressure broadening, damped oscillators | FWHM = 2 gamma (gamma the half width) |
| Voigt | Both together | FWHM close to 0.5346 f_L + sqrt(0.2166 f_L^2 + f_G^2) |

The Voigt width formula is the Olivero-Longbothum approximation; for sigma = 0.8 and gamma =
0.5 the exact half-maximum width from `scipy.special.voigt_profile` is 2.4746, against
2.4751 from the formula.

With Astropy modelling:

```python
from astropy.modeling import models, fitting

line = models.Voigt1D(x_0=656.28, amplitude_L=1.0, fwhm_L=0.05, fwhm_G=0.08)
base = models.Const1D(amplitude=0.0)
model = line + base
fit = fitting.LevMarLSQFitter(calc_uncertainties=True)
best = fit(model, wavelength, flux, weights=1.0 / flux_error, maxiter=2000)
param_cov = fit.fit_info["param_cov"]   # covariance, None if the fit failed to produce one
```

Habits that keep line fits honest:

1. **Weights are inverse standard deviations** (`1 / sigma`), not inverse variances.
2. Give physical bounds (widths positive, centre inside the window) and sensible initial
   guesses from the data; fit a baseline together with the line, not separately.
3. Check the **residuals** for structure, the reduced chi-squared when errors are known, and
   the correlation between width and amplitude, which is strong for blended lines.
4. A fitted width is the **observed** width. Subtract the instrument width in quadrature
   for Gaussian components only (`sigma_true^2 = sigma_obs^2 - sigma_inst^2`); for Lorentzian
   components widths add linearly; for Voigt, fit with the instrument profile convolved.
5. Report the uncertainty of every fitted parameter and how it was obtained (covariance
   matrix, bootstrap, or profile).

## Signal-to-noise and calibration

- **Noise level:** from a line-free region, or robustly from the median absolute deviation,
  `sigma = 1.4826 * MAD`. For counting data, noise is near `sqrt(N)` and the signal-to-noise
  of `N` counts is `sqrt(N)`.
- **Averaging** `n` independent records improves signal-to-noise by `sqrt(n)`; correlated noise
  (drift, pickup at a fixed frequency) does not average down, which the Allan deviation shows.
- **Detection:** state the criterion (a peak above `3 sigma` of the local noise, or a matched
  filter output) and the number of independent trials it was applied to.
- **Axis calibration:** fit a low-order polynomial of known line positions against pixel or
  channel, use at least two more lines than the polynomial has coefficients, and report the root
  mean square residual in physical units. Do not extrapolate beyond the reference lines.
- **Intensity calibration:** correct for dark level, flat field and instrument response before
  comparing lines of different wavelength; keep the raw spectrum.
- Carry units through (`uncertainty-and-units.md`), and use `astropy.units` equivalencies to
  convert between wavelength, frequency and energy rather than by hand
  (`astropy.md`, units guide).

## Related guides

- `numerical-experiments.md`: convergence studies and floating-point checks.
- `astropy.md`: units, time scales and tables for observed spectra.
- `uncertainty-and-units.md`: propagating uncertainties to a derived line parameter.

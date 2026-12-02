# Physical optics

> Made by the Baranzini Lab (Wanjun Gu, UCSF). Written for Biorouter. The formulas are
> standard textbook results; the NumPy examples were run and their outputs are quoted. The
> SymPy names listed are those of `sympy.physics.optics` as documented for SymPy 1.14, and
> `scripts/optics_names_check.py` confirms in your own environment that each one exists.
> Numbers are invented.

Optics calculations fail on conventions, not on algebra: a sign in the time dependence, a
wavelength taken in vacuum instead of in the medium, a matrix multiplied in the wrong order.
State the conventions first, then compute.

## Conventions to fix before computing

1. **Time dependence.** `exp(i (k z - omega t))` (physics, used here) or `exp(i (omega t - k z))`
   (engineering). They swap the sign of every phase and the handedness of circular polarisation.
2. **Wavelength.** `lambda` is the vacuum wavelength; inside a medium of index `n` the
   wavelength is `lambda / n` and the wavenumber `k = 2 pi n / lambda`.
3. **Paraxial or not.** Ray matrices and Gaussian beams assume small angles (the ray angle
   `theta` is replaced by `sin theta`). Beyond about 0.2 rad (11 degrees), check with a full
   calculation.
4. **Units.** SI metres throughout; convert micrometres and nanometres at the edge.

## Ray transfer (ABCD) matrices

A ray is the column `(y, theta)`: height and angle. Elements act as 2 by 2 matrices; the system
matrix is the product **written right to left in the order the light meets the elements**,
`M = M_N ... M_2 M_1`.

| Element | Matrix `[[A, B], [C, D]]` |
| --- | --- |
| Free space, length `d` | `[[1, d], [0, 1]]` |
| Thin lens, focal length `f` | `[[1, 0], [-1/f, 1]]` |
| Flat interface, `n1` to `n2` | `[[1, 0], [0, n1/n2]]` |
| Curved interface, radius `R` (positive if centre is beyond), `n1` to `n2` | `[[1, 0], [(n1 - n2)/(R n2), n1/n2]]` |
| Flat mirror | `[[1, 0], [0, 1]]` (unfolded) |
| Curved mirror, radius `R` | `[[1, 0], [-2/R, 1]]` |

Checks: `det M = n_in / n_out` (1 when the ends are in the same medium); a system is an
imaging system when `B = 0`, and then `A` is the magnification; `C = 0` means collimated
light stays collimated. Stability of a resonator needs `|A + D| / 2 < 1`.

## Gaussian beams

The complex beam parameter `q = z + i z_R` (measured from the waist) carries all of it:

- `1/q = 1/R - i lambda / (pi n w^2)`, with `R` the wavefront radius and `w` the radius at
  `1/e^2` intensity.
- Waist `w0` and Rayleigh range `z_R = pi n w0^2 / lambda`; `w(z) = w0 sqrt(1 + (z / z_R)^2)`;
  far-field half angle `theta = lambda / (pi n w0)`; Gouy phase `atan(z / z_R)`.
- Through any paraxial system, `q' = (A q + B) / (C q + D)`.

Worked check (invented values): a 632.8 nm beam with waist `w0 = 0.5 mm` has
`z_R = 1.241 m`. Put a thin lens `f = 0.2 m` at the waist and look 0.2 m beyond it:

```python
import numpy as np
lam, w0, f = 632.8e-9, 0.5e-3, 0.2
zR = np.pi * w0**2 / lam
q = 1j * zR
M = np.array([[1, 0.2], [0, 1]]) @ np.array([[1, 0], [-1 / f, 1]])   # lens first, then free space
q2 = (M[0, 0] * q + M[0, 1]) / (M[1, 0] * q + M[1, 1])
w02 = np.sqrt(lam * q2.imag / np.pi)   # new waist radius
```

This gives `q2 = 0.0051 + 0.0314 i` metres, so the new waist is 5.1 mm *before* that plane
(the real part is positive: the plane is past the waist), and its radius is 79.5 micrometres,
close to the thin-lens estimate `lambda f / (pi w0) = 80.6` micrometres. The determinant of `M`
is 1, as it should be.

In SymPy: `BeamParameter(wavelen, z, z_r=None, w=None)` with attributes `w`, `w_0`, `z_r`,
`radius`, `divergence`, `gouy`; `waist2rayleigh(w, wavelen)`, `rayleigh2waist(z_r, wavelen)`;
elements `FreeSpace`, `ThinLens`, `FlatRefraction`, `CurvedRefraction`, `FlatMirror`,
`CurvedMirror`, all `RayTransferMatrix` subclasses (multiply them; a matrix times a
`BeamParameter` returns the new beam); `GeometricRay`; `geometric_conj_ab`, `geometric_conj_af`,
`geometric_conj_bf`, `gaussian_conj`, `conjugate_gauss_beams`. Give SI values and keep symbols
(`positive=True`) for derivations; evaluate numerically at the end.

## Snell, Fresnel and polarisation at an interface

- Snell: `n1 sin(theta1) = n2 sin(theta2)`. Total internal reflection beyond the critical angle
  `asin(n2 / n1)` when `n1 > n2`; Brewster angle `atan(n2 / n1)`, where p-polarised light is
  not reflected. For air to glass of index 1.5: Brewster 56.3 degrees, glass to air critical
  41.8 degrees.
- Amplitude coefficients (nonmagnetic media), with `theta_t` from Snell:
  `r_s = (n1 cos theta_i - n2 cos theta_t) / (n1 cos theta_i + n2 cos theta_t)`,
  `r_p = (n2 cos theta_i - n1 cos theta_t) / (n2 cos theta_i + n1 cos theta_t)`. The **sign of
  `r_p` depends on the book's convention** for the p direction; state which you use.
- Power: `R = |r|^2` and `T = 1 - R` for lossless media; the transmitted power also carries the
  factor `n2 cos theta_t / (n1 cos theta_i)` when amplitudes are used, which is where `T` is
  often wrongly set to `|t|^2`. At normal incidence air to glass, `R = ((1 - 1.5) / 2.5)^2 = 0.04`.
- SymPy: `Medium(name, permittivity=None, n=None, permeability=None)` (properties
  `refractive_index`, `speed`, `intrinsic_impedance`), `refraction_angle`, `fresnel_coefficients`,
  `deviation`, `brewster_angle`, `critical_angle`, `lens_makers_formula`, `lens_formula`,
  `mirror_formula`, `hyperfocal_distance`, `transverse_magnification`. Test
  `fresnel_coefficients` at normal incidence against the formula above to see whether your
  version returns amplitude or power coefficients, and with which sign for p, before using it.

## Jones and Mueller calculus

Jones vectors describe fully polarised light by the complex pair `(E_x, E_y)`; Jones matrices
act on them. Mueller calculus acts on the Stokes vector `(S0, S1, S2, S3)` and also covers
partially polarised and unpolarised light.

- Horizontal linear polariser `[[1, 0], [0, 0]]`; rotation of an element by `theta`:
  `R(theta) J R(-theta)` with `R = [[cos, -sin], [sin, cos]]`.
- Retarder with fast axis horizontal and retardance `delta`: `diag(1, exp(i delta))`
  (conventions differ by a global phase and by which axis is fast); quarter-wave `delta = pi/2`,
  half-wave `delta = pi`.
- Checks that are quick to run: Malus's law (a polariser at 30 degrees to horizontal light passes
  `cos^2(30 deg) = 0.75`, confirmed numerically); a quarter-wave plate at 45 degrees on
  horizontal light gives equal-magnitude components `(0.5 + 0.5i, 0.5 - 0.5i)`, circular
  light up to a phase; for a Stokes vector, `S0 >= sqrt(S1^2 + S2^2 + S3^2)`, equality only for
  fully polarised light; every physical Mueller matrix keeps this inequality.
- Jones calculus cannot describe depolarisation; when a sample scatters, use Mueller.
- SymPy (`sympy.physics.optics.polarization`): `jones_vector(psi, chi)`, `stokes_vector(psi, chi,
  p=1, I=1)`, `linear_polarizer(theta=0)`, `phase_retarder(theta=0, delta=0)`,
  `half_wave_retarder(theta)`, `quarter_wave_retarder(theta)`, `transmissive_filter(T)`,
  `reflecting_filter(R)`, `mueller_matrix(jones)`, `polarizing_beam_splitter`. Its sign choices for
  retarders follow its own docstrings; verify with one of the checks above.

## Diffraction and the point spread function

- **Fraunhofer** (far-field): the field is the Fourier transform of the aperture. Valid when the
  Fresnel number `N_F = a^2 / (lambda L)` is much less than 1 (`a` aperture radius, `L` distance).
- Single slit of width `a`: intensity `sinc^2(pi a sin(theta) / lambda)`, first zero at
  `sin theta = lambda / a`.
- Circular aperture of diameter `D`: Airy pattern `[2 J1(x) / x]^2` with `x = pi D sin(theta) /
  lambda`. First zero at `x = 3.8317`, i.e. `sin theta = 1.2197 lambda / D` (usually quoted as
  1.22); this is the **Rayleigh resolution limit**, and the full width at half maximum of the
  central lobe is about `1.03 lambda / D`. Say which criterion is used when quoting
  resolution.
- **Numerical propagation.** For a field sampled on `N` points of spacing `dx` (window
  `L = N dx`): zero-pad generously, and use the angular-spectrum method
  `E(z) = IFFT[ FFT(E0) exp(i k_z z) ]` with `k_z = sqrt(k^2 - k_x^2 - k_y^2)`; spatial
  frequencies with `k_x^2 + k_y^2 > k^2` are evanescent and decay. The transfer function is
  resolved only while `z <= N dx^2 / lambda`; beyond that use the impulse-response (Fresnel)
  form or a coarser window. The field wraps around at the window edge, so keep the beam
  well inside it. Check **energy conservation** and compare a test case with the analytic
  Airy or sinc result before trusting a new geometry.
- The point spread function of an imaging system is the squared modulus of the Fourier
  transform of its pupil (with aberration phase); the optical transfer function is the
  transform of the PSF. Sampling the detector coarser than half the PSF width undersamples it.

## Fibre modes and dispersion

- Numerical aperture `NA = sqrt(n_core^2 - n_clad^2)`; normalised frequency
  `V = (2 pi a / lambda) NA` for core radius `a`. A step-index fibre is single-mode for `V`
  below 2.405. For `a = 4.1 micrometres`, `n_core = 1.4504`, `n_clad = 1.4447` at 1.55
  micrometres: `NA = 0.128` and `V = 2.14`, single-mode.
- Mode field radius (Marcuse approximation, valid for about `0.8 < V < 2.5`):
  `w / a = 0.65 + 1.619 V^(-3/2) + 2.879 V^(-6)`; at `V = 2.0` it gives 1.267.
- Dispersion: `D = -(2 pi c / lambda^2) beta2` (units ps per nm per km), with `beta2` the
  group-velocity dispersion. Pulse broadening of a spectral width `d lambda` over length `L`
  is about `|D| L d lambda`. Material and waveguide contributions add; zero dispersion near
  1.3 micrometres in silica fibre moves with design.
- Loss and bend loss are separate calculations; do not infer them from `V` alone.

## What to report

Conventions (sign, wavelength in medium), the paraxial assumption and its range, matrix order,
the grid and sampling checks for numerical propagation, and the analytic cross-check that
was run.

## Related guides

- `sympy.md`: symbolic derivations; use `lambdify` once the expression is final.
- `signals-and-spectra.md`: FFT conventions and windows used in numerical propagation.
- `numerical-experiments.md`: convergence of the grid and window.

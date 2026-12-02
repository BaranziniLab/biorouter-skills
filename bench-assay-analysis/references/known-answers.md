# Known answers and evidence

> **What this is.** The invented example files, the exact answer each gives, and the independent route that gives it. Written for Biorouter; nothing here is from an upstream.
> **Status:** Current, skill version 1.0.0.
> **Audience:** anyone changing a script, and the reviewer.

Every file in `assets/example-data/` is invented. `scripts/make_example_data.py --out-dir DIR` rebuilds all of them (it refuses a folder that already holds files). Files marked exact are noise-free, so the answer is known to many digits. Files marked noisy use a fixed seed.

`python3 -I scripts/test_bench.py` runs every row below, plus the refusals. It passed (73 tests) with Python 3.15.2 and, through `uv run`, Python 3.12, with NumPy 2.5.5 and SciPy 1.18.1; the unzipped archive passes too.

## Fits

| File | Answer | Independent route |
| --- | --- | --- |
| `dose_response_exact.csv` | relative EC50 2.5, slope 1.2, y0 100, yinf 0; absolute EC50 at level L is `2.5 (100/L - 1)^(1/1.2)` for L = 30, 50, 80 | generated from those parameters; closed form |
| `dose_response_noisy.csv` | relative EC50 0.791183; slope 1.246479 (SE 0.073285); residual sum of squares 14.83016 on 6 df; profile 95 percent interval of the EC50 [0.6956034, 0.9013263] | R 4.6.1 `nls` and `confint` (profile) on the same file, 2026-12-01; the script gave [0.695588, 0.901316] |
| a generated 5PL (`f` 2, `c` 3, slope 1.3, 25 points, noise-free) | relative EC50 `3 (2^(1/2) - 1)^(1/1.3)` | closed form, built inside the test |
| `dose_response_two_groups_noisy.csv` | EC50 ratio B over A close to 4, interval contains 4, parallelism test not significant | generated from EC50 values 1 and 4 with shared slope 1 |
| four generated experiments with EC50 0.9, 1.1, 1.0, 1.2 | geometric mean across experiments near `(0.9 * 1.1 * 1.0 * 1.2)^(1/4)` | closed form |
| `synergy_matrix.csv` | single agents recovered (Emax 0.9, D50 1, slope 1.5; D50 2 for B); Bliss and HSA expectations equal the closed forms; excess over Bliss 0.10 where the expected effect is under 0.88; the Loewe expected effect satisfies `da/Da(E) + db/Db(E) = 1` to 6 places | closed forms |
| `michaelis_menten_exact.csv` | Vmax 120, Km 10; kcat 240 per second at 0.5 enzyme; kcat over Km 24 | generated |
| `inhibition_competitive_noisy.csv` | best model competitive; Ki within 6 percent of 4; Km within 5 percent of 10; non-competitive and uncompetitive more than 10 AICc units worse | generated with 1 percent noise (seed 5) |
| Cheng-Prusoff | competitive `2 / (1 + 10/5)`; uncompetitive `2 / (1 + 5/10)`; non-competitive 2 | closed form |
| `growth_gompertz_exact.csv` | Gompertz `mu_max` 0.5, lag 3, plateau 1.2; model-free `mu_max` between 0.40 and 0.5 (a windowed slope cannot exceed the true maximum slope) | generated from the Zwietering form |

## qPCR

| File | Answer | Independent route |
| --- | --- | --- |
| `qpcr_efficiency_exact.csv` | slope `-log2(10)`, efficiency 1.0, r squared 1 | generated |
| `qpcr_cq_exact.csv` | `2^-ddCq` fold change 4 (target 25 against 23, reference 18); with measured efficiencies 0.9 and 1.0 the Pfaffl ratio is `1.9^2` | closed form |
| a generated two-gene set with a moved reference | Pfaffl ratio `1.95^2 / 1.9` and a finding that the reference moved by 1 cycle | closed form |
| `genorm_candidates.csv` | gene D ranks last; A and B first with M 0; the elimination step M values equal an independent numpy calculation to 9 places | second implementation inside the test |

## Standard curves, plates, blots

| File | Answer | Independent route |
| --- | --- | --- |
| `elisa_standards.csv`, `elisa_unknowns.csv` (with `--drop-standard 7.8`) | recovery 100 percent for every standard; LLOQ 15.6, ULOQ 2000; unknowns read 100 and 3000 (1500 in the well, dilution 2); one below the LLOQ and one above the ULOQ get no number | generated from a 4PL with slope 1.1, midpoint 200 |
| the same file without `--drop-standard` | the deliberately wrong 7.8 standard fails its recovery | built into the file |
| generated dilution and spike files | linearity CV 0 for an ideal sample and a failure when the corrected value drifts; spike recovery 100 and 50 percent | closed form |
| `plate_96.csv` | Z-prime 0.96, SSMD and signal to background as numpy gives them; edge wells 15 percent below inner sample wells; with `--subtract-blank` the control means are 80 and 980 | numpy, closed form |
| `blot_load_series.csv` | linear range load 1 to 16, slope 100 | generated (linear to 16, then compressing) |
| `blot_bands.csv` | fold change 2.0 | generated |
| `replicates_values.csv` | units 3 per group, means 11 and 22, SDs 1 and 2, difference 11 | closed form |

## What was checked by changing the code

A mutation run replaced one formula at a time in a scratch copy and ran the whole test file: the absolute-EC50 inverse, the profile cutoff, the 5PL EC50 transform, the Pfaffl reference sign, the efficiency formula, the Z-prime factor, Bliss, Cheng-Prusoff, the recovery ratio, the lag sign, the saturated-lane exclusion, the geNorm transform and the unit-collapsing of replicates. All thirteen were caught. Two (the standard-curve recovery ratio and the model-free lag sign) first survived because the example data hid them, and each now has a test built to expose it.

## What was not done

- drc (R) was not installed on the machine used, so the 4PL was cross-checked against base `nls` and `confint`, not drc's `ED`. The two should agree for the 4PL; the slope's sign convention differs.
- Synergy was checked against closed forms, not against SynergyFinder or `synergyfinder`.
- geNorm and the qPCR statistics were checked against a second implementation written for the test, not against `NormqPCR` or `pcr`.
- The thresholds in the scripts (Z-prime 0.5, CV 20 percent, recovery 80 to 120, efficiency 0.90 to 1.10, edge 10 percent, M 0.5) are conventions. They were not derived here and are printed with every result.
- Literature references were written from memory without network access and were not re-read. Check them before quoting. The MIQE 2.0 entry in particular is given without volume or pages.
- No real data were used. Behaviour on real plates (missing wells, saturated reads, mislabelled controls) is covered by the refusals, not by examples.

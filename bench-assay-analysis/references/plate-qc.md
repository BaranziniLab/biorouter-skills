# Plate-reader quality control

Biorouter-written. `scripts/plate_qc.py` reads one plate (96 or 384 wells) in long format: `well`, `type` (sample, positive, negative, blank, empty), `value`, and an optional `set` id for replicate wells.

## Measures

| Measure | Definition | Convention printed with the result |
| --- | --- | --- |
| Z-prime | `1 - 3 (sd_pos + sd_neg) / abs(mean_pos - mean_neg)` (Zhang et al. 1999) | at least 0.5 for a screening-quality assay; computed from at least 3 wells per control and flagged when under 8 |
| SSMD | `(mean_pos - mean_neg) / sqrt(var_pos + var_neg)` | larger means better separation |
| Signal to background | `mean_pos / mean_neg` | a window of 2 or more is typical; says little about variance |
| CV per replicate set | `sd / mean` of the wells sharing a `set` id | 20 percent flagged |
| Edge effect | outer-ring wells against inner wells, per type, with a Welch test | a difference above 10 percent and p under 0.05 is flagged |
| Position profile | median of control wells per row and per column | a 20 percent deviation is flagged |

`--subtract-blank` subtracts the mean of at least 2 blank wells from every other well before the measures. Z-prime is a function of the control wells only; it says nothing about whether the sample wells are well behaved. Z-prime from 3 to 5 wells is imprecise, and one outlier control well can move it a lot: look at the wells before quoting it.

## What the edge test can and cannot say

Edge wells lose liquid to evaporation and change temperature faster. Comparing the edge and the interior of the **same well type** shows whether that happened on this plate. If treatments sit on the edge, or in one block, the effect cannot be separated from the treatment afterwards: plan a randomised or balanced layout and a buffer-filled outer ring before the run (`experimental-design`; `laboratory-automation-planning` for the dispensing layout). QC cannot repair a confounded layout.

## Rules the script enforces

A duplicated well, an unknown type, a non-numeric value or wells outside a 96 or 384 plate stop the run. Empty wells are ignored. A column other than the ones named (for example a patient or sample id) is not read into the result.

## Reference

Zhang JH, Chung TD, Oldenburg KR. A simple statistical parameter for use in evaluation and validation of high throughput screening assays. J Biomol Screen 1999;4:67-73. Cited from memory of the literature, not re-read here.

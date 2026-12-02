# Worked example (invented numbers)

A method has three parts: a denoising step, a feature filter and a calibration step. A team claims all three help. Baseline B0 is the full method. Seeds 1 to 5 were fixed before any run; the comparison is the paired difference in area under the curve (AUC) on the same splits, with a decision rule of "a drop larger than the baseline's seed range".

Baseline B0, three invented datasets D1, D2, D3: AUC per dataset averaged over seeds: 0.81, 0.77, 0.79; seed range 0.012.

| run_id | claim | change | datasets | status | result (AUC difference vs B0) | reading |
|---|---|---|---|---|---|---|
| A1 | Removing denoising lowers AUC by more than 0.012 | denoise: on -> off | D1, D2, D3 | completed | -0.034, -0.029, -0.041 | supports, on all three |
| A2 | Removing the feature filter lowers AUC by more than 0.012 | filter: on -> off | D1, D2, D3 | completed | -0.004, +0.006, -0.002 | null: inside the seed range |
| A3 | Removing calibration lowers AUC by more than 0.012 | calibrate: on -> off | D1, D2, D3 | failed | none | untested: the run on D2 diverged at seed 3; reason in notes |
| A3b | Same as A3, after the fix, earlier run A3 | calibrate: on -> off | D1, D2, D3 | completed | -0.001, -0.002, 0.000 | null: calibration changes ranking not at all, as expected for AUC |
| A4 | Denoising helps only because of one dataset | denoise: on -> off | D4 (new cohort) | completed | -0.002 | contradicts the general claim: no effect on D4 |

What the register supports: denoising helps on three datasets and not on a fourth; the filter and calibration show no effect on this metric. What it does not support: "all three parts help". Calibration should be judged on a calibration metric, which is a new claim and a new row.

A sensitivity sweep on the filter threshold (0.1 to 0.5 in steps of 0.1) then shows AUC within the seed range at every point, so the null in A2 is stable over that range.

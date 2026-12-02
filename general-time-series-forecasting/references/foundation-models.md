# Pretrained forecasting models

Pretrained ("foundation") forecasters produce a forecast from a history with no task-specific training. They are a candidate to score against the baselines, not a replacement for the evaluation.

> This page rewrites, in Biorouter's words, the TimesFM guidance of the K-Dense `timesfm-forecasting` skill (Clayton Young / Superior Byte Works, LLC, Apache-2.0), reviewed there against timesfm 3.0.2. None of the code below was run in the Biorouter build of this page: it needs the package, PyTorch and a checkpoint download. Run the shape and finiteness checks yourself before relying on any output.

## What "zero-shot" does and does not mean

Zero-shot describes how the model is fitted (it is not). It does not show that your test period was absent from pretraining, and it does not show the model is accurate in your domain. Evaluate it the same way as any other candidate: your cutoffs, your baseline, your metrics.

Not for these jobs: causal effects of an intervention, a validated clinical alarm, or a physical model of a system whose governing equations you know.

## Choose the checkpoint, then the interface, then read the licence

The package version and the checkpoint version are separate things. For TimesFM, as the upstream skill records it at its review:

| Checkpoint | Interface | Quantile output | Weight licence |
|---|---|---|---|
| 2.5, about 200M parameters | `timesfm.TimesFM_2p5_200M_torch`, then `compile`, then `forecast` | point plus nine deciles (index 5 is the median) | Apache-2.0 |
| 3.0, about 330M parameters | a separate `timesfm3` forecaster with `predict` | nine deciles (index 4 is the median), no separate mean | TimesFM Non-Commercial License: downloaded weights are limited to non-commercial, non-production use |

The licence of the code and the licence of the weights are different documents. The 3.0 code is Apache-2.0 and its downloaded weights are not. Authorised Google Cloud use is under separate service terms, and a cloud entitlement does not change the licence of weights you download. This skill gives no 3.0 loading code for that reason: read the checkpoint's own licence file before using it, and keep the answer in your methods or compliance note. The same check applies to every pretrained forecaster you consider: code licence, weight licence, data-use terms for the training data, and whether the terms allow your use (research, clinical operation, a product).

## Workflow, whichever model

1. Establish cadence, units, forecast origin, horizon, covariates known at the origin, the evaluation cutoffs and the seasonal-naive baseline.
2. Validate a sorted, unique, regular grid (`scripts/check_grid.py`). Do not drop interior missing values; that changes the spacing. Either reject the series, or impute inside each training window and mark imputed points so they never count as actuals when scoring.
3. Check memory before downloading weights. Start with batch size 1 and measure peak use; a published hardware figure does not transfer to your context length.
4. Load a checkpoint at a recorded, immutable revision, not a moving branch name, and store the revision with the output.
5. Give a positive context length and horizon explicitly. In the 2.5 interface, a zero is not "use the maximum".
6. Check the output: shape, finite values, quantiles in order. Sorting quantiles enforces order, not calibration.
7. Score on rolling origins with preprocessing refitted at each origin (`references/backtesting-and-metrics.md`). Report error, interval coverage and width by horizon, and call the intervals nominal until measured.

## A minimal pattern for the 2.5 interface

```python
import numpy as np
import timesfm

model = timesfm.TimesFM_2p5_200M_torch.from_pretrained(
    "google/timesfm-2.5-200m-pytorch",
    revision="<record the immutable revision you used>",
)
model.compile(timesfm.ForecastConfig(
    max_context=512, max_horizon=128, per_core_batch_size=1,
    normalize_inputs=True, use_continuous_quantile_head=True,
    force_flip_invariance=True, infer_is_positive=False,
    fix_quantile_crossing=True,
))
histories = [np.asarray(train, dtype=np.float32)]      # one finite, regular series per array
point, q = model.forecast(horizon=24, inputs=list(histories))   # pass a fresh list: the call may pad it
# q[..., 5] is the median; q[..., 1] and q[..., 9] are the 10th and 90th percentiles,
# which form a nominal 80 percent interval.
```

- Set `infer_is_positive=True` only when the target cannot be negative.
- The 10th to 90th percentile band is a nominal 80 percent interval; the 20th to 80th is a nominal 60 percent one. An earlier release of the upstream skill labelled them 90 and 80 percent; if you inherit output from it, shift the labels.
- The continuous quantile head limits the horizon to 1,024 steps, and patch-rounded context plus horizon must stay within 16,384.
- Covariate regression ("XReg") needs the future values of every dynamic covariate over the horizon, known at the origin. Two orders exist (regression first, then the model on residuals, or the reverse); they give different forecasts, so pick one before looking at test scores.
- Using quantile exceedance as an anomaly flag is retrospective screening at best. Even calibrated 80 percent bands exclude about one ordinary point in five.

## Other pretrained forecasters

Several families exist (patch-based transformers, T5-style tokenised models, mixture-of-experts models). They differ in context limit, horizon limit, quantile or sample output, covariate support, handling of missing values, and licence. Ask the same questions of each: interface and version pinned, code licence, weight licence, training-data terms, hardware needs, output form, and what the model card says about domains it was not built for. Prefer comparing two or three on your own backtest over reading a leaderboard.

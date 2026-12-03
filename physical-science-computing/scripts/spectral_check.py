#!/usr/bin/env python3
"""Check a uniformly sampled signal before trusting its spectrum.

Reads a CSV with one column (samples) plus --fs, or two columns (time, value).
Reports the sampling interval and its regularity, the Nyquist frequency, the
largest peak of a Hann-windowed spectrum refined by parabolic interpolation, a
Welch power spectral density peak, and a Parseval check (time-domain power
against the integral of the density). It reads only the file you name and runs
no other code. Needs NumPy and SciPy.

--demo uses an invented 50 Hz tone in noise, for a quick self-test.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys

MAX_SAMPLES = 2_000_000
MAX_BYTES = 60_000_000


def load(path, fs):
    import numpy as np

    with open(path, "r", encoding="utf-8", newline="") as handle:
        text = handle.read(MAX_BYTES + 1)
    if len(text) > MAX_BYTES:
        raise SystemExit("input is larger than 60 MB")
    t, x = [], []
    for line in csv.reader(text.splitlines()):
        if not line or line[0].strip().startswith("#"):
            continue
        try:
            vals = [float(c) for c in line[:2]]
        except ValueError:
            continue  # a header line
        if len(vals) == 2:
            t.append(vals[0])
            x.append(vals[1])
        else:
            x.append(vals[0])
        if len(x) > MAX_SAMPLES:
            raise SystemExit("more than 2,000,000 samples")
    x = np.asarray(x, dtype=float)
    if len(x) < 16 or not np.all(np.isfinite(x)):
        raise SystemExit("need at least 16 finite samples")
    if t:
        t = np.asarray(t, dtype=float)
        dt = np.diff(t)
        if np.any(dt <= 0):
            raise SystemExit("time must strictly increase")
        spread = float((dt.max() - dt.min()) / dt.mean())
        fs_est = 1.0 / float(dt.mean())
    else:
        if fs is None or fs <= 0:
            raise SystemExit("a one-column file needs --fs (samples per time unit)")
        spread, fs_est = 0.0, fs
    return x, fs_est, spread


def parabolic(freqs, mag, k):
    if 0 < k < len(mag) - 1:
        a, b, c = math.log(mag[k - 1] + 1e-300), math.log(mag[k] + 1e-300), math.log(mag[k + 1] + 1e-300)
        den = a - 2 * b + c
        if den != 0:
            shift = 0.5 * (a - c) / den
            return float(freqs[k] + shift * (freqs[1] - freqs[0]))
    return float(freqs[k])


def analyse(x, fs, spread):
    import numpy as np
    from scipy import signal

    x = x - x.mean()
    n = len(x)
    win = np.hanning(n)
    spec = np.abs(np.fft.rfft(x * win)) * 2.0 / win.sum()
    freqs = np.fft.rfftfreq(n, 1.0 / fs)
    k = int(np.argmax(spec[1:])) + 1
    nper = min(n, 256 if n < 4096 else 1024)
    f_w, p_w = signal.welch(x, fs=fs, window="hann", nperseg=nper, noverlap=nper // 2, detrend="constant")
    kw = int(np.argmax(p_w[1:])) + 1
    f_p, p_p = signal.periodogram(x, fs=fs, window="boxcar", detrend=False)
    power_time = float(np.mean(x**2))
    trapezoid = getattr(np, "trapezoid", None) or np.trapz
    power_freq = float(trapezoid(p_p, f_p))
    return {
        "samples": n,
        "sampling_rate": fs,
        "nyquist": fs / 2.0,
        "time_step_spread_fraction": spread,
        "irregular_sampling_warning": spread > 1e-3,
        "fft_peak_hz": parabolic(freqs, spec, k),
        "fft_peak_amplitude": float(spec[k]),
        "welch_segment_length": nper,
        "welch_resolution_hz": fs / nper,
        "welch_peak_hz": float(f_w[kw]),
        "parseval_time_over_frequency": power_time / power_freq if power_freq else None,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("csv_file", nargs="?")
    ap.add_argument("--fs", type=float, default=None, help="sampling rate for a one-column file")
    ap.add_argument("--demo", action="store_true", help="run on an invented 50 Hz tone")
    args = ap.parse_args(argv)
    if args.demo:
        import numpy as np

        rng = np.random.default_rng(12345)
        fs = 1000.0
        tt = np.arange(4000) / fs
        x = np.sin(2 * np.pi * 50.0 * tt) + 0.2 * rng.standard_normal(tt.size)
        res = analyse(x, fs, 0.0)
    elif args.csv_file:
        res = analyse(*load(args.csv_file, args.fs))
    else:
        ap.error("give a CSV file or --demo")
    json.dump(res, sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()

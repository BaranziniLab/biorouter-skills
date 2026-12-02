# Adapted for Biorouter from oh-da/dataink, scripts/check_palette.py (MIT, commit
# 693df1e5eb8b9bc776b1421f756d113f17806b42, Copyright (c) 2026 Ohad Dahan). The
# Machado, Oliveira and Fernandes (2009) matrices and the pairwise colour-difference
# idea are kept; the command line, JSON report, named palettes, input checks and
# the exit codes are rewritten. See LICENSE-UPSTREAM.
"""Screen a palette for pairs of colours that merge under colour vision deficiency.

For every pair of colours it measures the CIE76 colour difference (delta E) under
normal vision and under simulated protanopia, deuteranopia and tritanopia (the
Machado, Oliveira and Fernandes 2009 matrices at severity 1.0, applied in linear
sRGB). A pair below the FAIL line in any condition is reported as one a reader may
not tell apart.

    python3 -I cvd_palette_check.py --colour '#E69F00' --colour '#0072B2' --colour '#009E73'
    python3 -I cvd_palette_check.py --palette okabe-ito --json
    python3 -I cvd_palette_check.py --list-palettes

Read the result as a screen, not a verdict. The 12 and 20 delta E lines are working
screening values from the upstream script, not a standard. Severity 1.0 models the
complete loss of one cone type, which is the strongest case; milder forms are more
common. Achromatopsia is not simulated. Lines, markers and direct labels should
back up colour whatever this reports. Standard library only, no network, no files
written.

Exit codes: 0 no pair below the FAIL line, 1 at least one pair below it,
2 bad input.
"""

from __future__ import annotations

import argparse
import importlib.util
import itertools
import json
import math
import re
import sys
from pathlib import Path

DELTA_E_FAIL = 12.0
DELTA_E_WARN = 20.0
MAX_COLOURS = 64
PALETTE_ASSET = Path(__file__).resolve().parent.parent / "assets" / "color_palettes.py"
HEX = re.compile(r"^#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

# Machado, Oliveira and Fernandes (2009), severity 1.0, applied in linear sRGB.
CVD_MATRICES = {
    "protanopia": (
        (0.152286, 1.052583, -0.204868),
        (0.114503, 0.786281, 0.099216),
        (-0.003882, -0.048116, 1.051998),
    ),
    "deuteranopia": (
        (0.367322, 0.860646, -0.227968),
        (0.280085, 0.672501, 0.047413),
        (-0.011820, 0.042940, 0.968881),
    ),
    "tritanopia": (
        (1.255528, -0.076749, -0.178779),
        (-0.078411, 0.930809, 0.147602),
        (0.004733, 0.691367, 0.303900),
    ),
}


def parse_hex(value: str) -> tuple[float, float, float]:
    text = value.strip()
    if not HEX.match(text):
        raise ValueError(f"not a hex colour: {value!r}")
    text = text.lstrip("#")
    if len(text) == 3:
        text = "".join(ch * 2 for ch in text)
    return tuple(int(text[i : i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


def canonical(rgb: tuple[float, float, float]) -> str:
    return "#" + "".join(f"{round(c * 255):02X}" for c in rgb)


def to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def to_srgb(c: float) -> float:
    c = min(1.0, max(0.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055


def simulate(rgb: tuple[float, float, float], matrix) -> tuple[float, float, float]:
    lin = [to_linear(c) for c in rgb]
    return tuple(to_srgb(sum(m * c for m, c in zip(row, lin))) for row in matrix)  # type: ignore[return-value]


def to_lab(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    r, g, b = (to_linear(c) for c in rgb)
    x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883

    def f(t: float) -> float:
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116

    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def delta_e(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.dist(to_lab(a), to_lab(b))


def check_palette(colours: list[str]) -> dict:
    """Return the closest pair and every flagged pair, per vision condition."""
    parsed = [parse_hex(c) for c in colours]
    names = [canonical(rgb) for rgb in parsed]
    if len(set(names)) != len(names):
        raise ValueError("the palette repeats a colour")
    conditions: dict[str, dict] = {}
    findings: list[dict] = []
    for condition in ("normal", *CVD_MATRICES):
        shown = parsed if condition == "normal" else [simulate(c, CVD_MATRICES[condition]) for c in parsed]
        closest = None
        for i, j in itertools.combinations(range(len(shown)), 2):
            de = delta_e(shown[i], shown[j])
            if closest is None or de < closest["delta_e"]:
                closest = {"a": names[i], "b": names[j], "delta_e": round(de, 1)}
            if de < DELTA_E_FAIL:
                level = "fail"
            elif de < DELTA_E_WARN:
                level = "warn"
            else:
                continue
            findings.append({"condition": condition, "level": level, "a": names[i], "b": names[j], "delta_e": round(de, 1)})
        conditions[condition] = {"closest_pair": closest}
    fails = [f for f in findings if f["level"] == "fail"]
    return {
        "colours": names,
        "fail_below_delta_e": DELTA_E_FAIL,
        "warn_below_delta_e": DELTA_E_WARN,
        "conditions": conditions,
        "findings": findings,
        "status": "fail" if fails else ("warn" if findings else "ok"),
        "note": "A screening result: pair colour with a marker, line style or direct label whatever it says.",
    }


def named_palettes() -> dict[str, list[str]]:
    spec = importlib.util.spec_from_file_location("_figure_qa_color_palettes", PALETTE_ASSET)
    if spec is None or spec.loader is None:
        raise ValueError(f"cannot load {PALETTE_ASSET}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    palettes = getattr(module, "PALETTES", None)
    if not isinstance(palettes, dict):
        raise ValueError("assets/color_palettes.py does not define PALETTES")
    return {n: [canonical(parse_hex(c)) for c in cs] for n, cs in palettes.items() if isinstance(cs, (list, tuple))}


def render(report: dict) -> str:
    lines = []
    for condition, info in report["conditions"].items():
        pair = info["closest_pair"]
        lines.append(f"{condition:<13} closest pair {pair['a']} and {pair['b']}  delta E {pair['delta_e']}")
    for f in report["findings"]:
        lines.append(f"  {f['level'].upper():<4} [{f['condition']}] {f['a']} and {f['b']}  delta E {f['delta_e']}")
    lines.append(f"status: {report['status']}  (fail below {DELTA_E_FAIL:g}, warn below {DELTA_E_WARN:g}; a screen, not a standard)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Screen a palette under simulated colour vision deficiency.")
    parser.add_argument("--colour", "--color", action="append", default=[], dest="colours", help="hex colour; repeat for each colour")
    parser.add_argument("--palette", help="a palette name from assets/color_palettes.py (see --list-palettes)")
    parser.add_argument("--list-palettes", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.list_palettes:
            print("\n".join(sorted(named_palettes())))
            return 0
        colours = list(args.colours)
        if args.palette:
            palettes = named_palettes()
            key = args.palette.replace("-", "_")
            if key not in palettes:
                raise ValueError(f"unknown palette {args.palette!r}; try --list-palettes")
            colours = palettes[key] + colours
        if len(colours) < 2:
            raise ValueError("give at least two colours (--colour, or --palette)")
        if len(colours) > MAX_COLOURS:
            raise ValueError(f"at most {MAX_COLOURS} colours")
        report = check_palette(colours)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.json else render(report))
    return 1 if report["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())

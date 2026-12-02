#!/usr/bin/env python3
"""Write a figure fact sheet: the values a figure displays, beside its export.

A provenance manifest says how a file was made. A fact sheet says what the
figure shows: the numbers a reader can read off its marks, bars, error bars and
cells, the axis labels and scales, and what the author states about the
uncertainty and the unit of replication. A reviewer or the claim-evidence-
integrity skill can then compare the sentences of a paper with the figure
without reading pixels.

The values are read from the Matplotlib artists, so they are what was drawn,
not what the script meant to draw. The claim, uncertainty, n and notes are
supplied by the author and are marked as such.

Network-free. Writes one JSON file, atomically, and refuses to overwrite
unless ``force`` is set. Matplotlib is imported only when a figure is read.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Any

from _common import CliError, checked_output_file, emit_json

SCHEMA = "figure-facts/1"
DEFAULT_MAX_POINTS = 5000
MAX_IMAGE_CELLS = 2500
MAX_TEXTS = 200


def _number(value: Any) -> Any:
    """A JSON-safe scalar: finite float, string for dates and labels, or None."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None if value is None else str(value)
    return number if math.isfinite(number) else None


def _series(values: Any, limit: int) -> tuple[list[Any], bool]:
    items = [_number(v) for v in list(values)]
    return (items[:limit], True) if len(items) > limit else (items, False)


def _visible_ticks(axis: Any) -> list[str]:
    """Labels of the ticks that fall inside the view, as drawn."""
    lo, hi = sorted(axis.get_view_interval())
    span = hi - lo
    labels = []
    for tick in axis.get_major_ticks():
        if lo - span * 1e-6 <= tick.get_loc() <= hi + span * 1e-6:
            text = tick.label1.get_text()
            if text:
                labels.append(text)
    return labels


def _color(value: Any) -> str | None:
    try:
        from matplotlib import colors

        return colors.to_hex(value)
    except (ValueError, TypeError, ImportError):
        return None


def _errorbar_sizes(container: Any, limit: int, centers: list[tuple[float, float]] | None = None) -> dict[str, Any]:
    """Error sizes per point, matched to points by position, not by list index.

    Matplotlib leaves an empty segment for a point it could not draw (NaN), and
    an error bar drawn with ``fmt="none"`` has no data line. The centre of each
    segment is taken from the data line when there is one, else from a bar at
    the same position (``centers``); with neither, the segment's own ends are
    reported and no size is claimed. Matplotlib draws one segment per data
    point in order, so when the counts agree the k-th segment belongs to the
    k-th point even if two points share a position; only when the counts differ
    is a point found by position, and a position shared by points with
    different centres is then left without a size.
    """
    out: dict[str, Any] = {}
    data_line = container.lines[0]
    xs = list(data_line.get_xdata()) if data_line is not None else []
    ys = list(data_line.get_ydata()) if data_line is not None else []
    bars = container.lines[2] if len(container.lines) > 2 else ()
    for collection in bars:
        segments = list(collection.get_segments())
        real = [seg for seg in segments if len(seg) == 2]
        vertical = bool(real) and all(seg[0][0] == seg[1][0] for seg in real)
        axis = 1 if vertical else 0
        fixed = 0 if vertical else 1
        along = ys if vertical else xs
        across = xs if vertical else ys
        position: list[Any] = []
        lower: list[Any] = []
        upper: list[Any] = []
        low_end: list[Any] = []
        high_end: list[Any] = []
        for seg in segments:
            if len(seg) != 2:  # a point matplotlib did not draw (missing data)
                for column in (position, lower, upper, low_end, high_end):
                    column.append(None)
                continue
            where = float(seg[0][fixed])
            lo, hi = sorted((float(seg[0][axis]), float(seg[1][axis])))
            center = None
            index = len(position)
            if len(across) == len(segments) and len(along) == len(segments):
                if _same(across[index], where):
                    center = along[index]
            else:
                found = [along[k] for k, value in enumerate(across)
                         if k < len(along) and _same(value, where)]
                if found and all(_same(c, found[0]) for c in found):
                    center = found[0]
            if center is None and centers is not None and vertical:
                if len(centers) == len(segments) and _same(centers[index][0], where):
                    center = centers[index][1]
                else:
                    found = [c for pos, c in centers if _same(pos, where)]
                    if found and all(_same(c, found[0]) for c in found):
                        center = found[0]
            position.append(_number(where))
            low_end.append(_number(lo))
            high_end.append(_number(hi))
            lower.append(_number(center - lo) if center is not None else None)
            upper.append(_number(hi - center) if center is not None else None)
        key = "y_error" if vertical else "x_error"
        out[key] = {
            "position": position[:limit],
            "lower_size": lower[:limit],
            "upper_size": upper[:limit],
            "low_end": low_end[:limit],
            "high_end": high_end[:limit],
            "note": (
                "sizes are distances from the plotted point, not endpoints; "
                "null means the point was not drawn or its centre could not be found, "
                "and low_end and high_end then hold the bar's own ends"
            ),
        }
    return out


def _same(a: Any, b: float) -> bool:
    try:
        return math.isclose(float(a), b, rel_tol=1e-9, abs_tol=1e-12)
    except (TypeError, ValueError):
        return False


def collect_facts(
    fig: Any,
    *,
    claim: str | None = None,
    uncertainty: str | None = None,
    n: Any = None,
    unit_of_replication: str | None = None,
    notes: list[str] | None = None,
    max_points: int = DEFAULT_MAX_POINTS,
) -> dict[str, Any]:
    """Read the displayed values from a drawn Matplotlib figure."""
    try:
        import matplotlib as mpl
        import matplotlib.container as mcont
        from matplotlib.collections import PathCollection
        import numpy as np
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise CliError("Matplotlib and NumPy are required to read a figure") from exc
    if max_points < 1:
        raise CliError("max_points must be at least 1")

    fig.canvas.draw()  # autoscale, tick labels and legends settle at draw time
    width, height = fig.get_size_inches()
    axes_facts: list[dict[str, Any]] = []
    for index, ax in enumerate(fig.axes):
        entry: dict[str, Any] = {
            "index": index,
            "role": "colorbar" if getattr(ax, "_colorbar", None) is not None else "axes",
            "title": ax.get_title() or None,
            "xlabel": ax.get_xlabel() or None,
            "ylabel": ax.get_ylabel() or None,
        }
        if ax.name == "rectilinear":
            entry.update(
                xscale=ax.get_xscale(),
                yscale=ax.get_yscale(),
                xlim=[_number(v) for v in ax.get_xlim()],
                ylim=[_number(v) for v in ax.get_ylim()],
                xtick_labels=_visible_ticks(ax.xaxis),
                ytick_labels=_visible_ticks(ax.yaxis),
            )
        series: list[dict[str, Any]] = []
        truncated = False
        in_container: set[int] = set()
        for container in ax.containers:
            label = container.get_label()
            label = None if label.startswith("_") else label
            if isinstance(container, mcont.BarContainer):
                horizontal = container.orientation == "horizontal"
                patches = list(container.patches)
                pos = [p.get_y() + p.get_height() / 2 if horizontal else p.get_x() + p.get_width() / 2 for p in patches]
                val = [p.get_width() if horizontal else p.get_height() for p in patches]
                base = [p.get_x() if horizontal else p.get_y() for p in patches]
                positions, t1 = _series(pos, max_points)
                values, t2 = _series(val, max_points)
                bases, t3 = _series(base, max_points)
                truncated |= t1 or t2 or t3
                series.append({
                    "kind": "bar", "label": label,
                    "orientation": container.orientation,
                    "position": positions, "value": values, "baseline": bases,
                    "colors": [_color(p.get_facecolor()) for p in patches[:max_points]],
                })
            elif isinstance(container, mcont.ErrorbarContainer):
                line = container.lines[0]
                centers: list[tuple[float, float]] = []
                for other in ax.containers:  # bar tops, for error bars drawn with fmt="none"
                    if isinstance(other, mcont.BarContainer) and other.orientation != "horizontal":
                        for p in other.patches:
                            centers.append((p.get_x() + p.get_width() / 2, p.get_y() + p.get_height()))
                item = {"kind": "errorbar", "label": label}
                if line is not None:
                    in_container.add(id(line))
                    xs, t1 = _series(line.get_xdata(), max_points)
                    ys, t2 = _series(line.get_ydata(), max_points)
                    truncated |= t1 or t2
                    item.update(x=xs, y=ys)
                else:
                    item["note"] = "drawn without a data line (fmt='none'); only the error bars are read"
                item.update(_errorbar_sizes(container, max_points, centers))
                series.append(item)
                for cap in container.lines[1]:
                    in_container.add(id(cap))
        for line in ax.lines:
            if id(line) in in_container:
                continue
            xs, t1 = _series(line.get_xdata(), max_points)
            ys, t2 = _series(line.get_ydata(), max_points)
            truncated |= t1 or t2
            if not xs:
                continue
            label = line.get_label()
            series.append({
                "kind": "line", "label": None if label.startswith("_") else label,
                "x": xs, "y": ys,
                "linestyle": line.get_linestyle(), "marker": line.get_marker(),
                "color": _color(line.get_color()),
            })
        for coll in ax.collections:
            if not isinstance(coll, PathCollection):
                continue  # error-bar segments and fills are not marks
            pts = np.asarray(coll.get_offsets())
            if pts.ndim != 2 or pts.shape[0] == 0 or pts.shape[1] != 2:
                continue
            label = coll.get_label()
            xs, t1 = _series(pts[:, 0], max_points)
            ys, t2 = _series(pts[:, 1], max_points)
            truncated |= t1 or t2
            series.append({
                "kind": "scatter", "label": None if label.startswith("_") else label,
                "x": xs, "y": ys, "count": int(pts.shape[0]),
            })
        for image in ax.images:
            arr = np.ma.filled(np.ma.asarray(image.get_array()).astype(float), np.nan)
            finite = arr[np.isfinite(arr)]
            norm = image.norm
            item = {
                "kind": "image", "shape": list(arr.shape),
                "cmap": image.cmap.name,
                "norm": type(norm).__name__,
                "vmin": _number(norm.vmin), "vmax": _number(norm.vmax),
                "data_min": _number(finite.min()) if finite.size else None,
                "data_max": _number(finite.max()) if finite.size else None,
                "missing_cells": int(arr.size - finite.size),
            }
            if arr.ndim == 2 and arr.size <= MAX_IMAGE_CELLS:
                item["values"] = [[_number(v) for v in row] for row in arr]
            series.append(item)
        entry["series"] = series
        texts = [
            {"text": t.get_text(), "x": _number(t.get_position()[0]), "y": _number(t.get_position()[1])}
            for t in ax.texts[:MAX_TEXTS] if t.get_text().strip()
        ]
        if texts:
            entry["texts"] = texts
        legend = ax.get_legend()
        if legend is not None:
            entry["legend"] = [t.get_text() for t in legend.get_texts()]
        axes_facts.append(entry)

    sheet: dict[str, Any] = {
        "schema": SCHEMA,
        "matplotlib": mpl.__version__,
        "figure_size_inches": [_number(width), _number(height)],
        "suptitle": fig._suptitle.get_text() if getattr(fig, "_suptitle", None) else None,
        "read_from_artists": axes_facts,
        "truncated": bool(truncated),
        "stated_by_author": {
            "claim": claim,
            "uncertainty": uncertainty,
            "n": n,
            "unit_of_replication": unit_of_replication,
            "notes": notes or [],
        },
        "notice": (
            "The values under read_from_artists are what the figure draws. The "
            "block stated_by_author is typed by whoever wrote the figure and "
            "has not been checked against the data."
        ),
    }
    return sheet


def write_fact_sheet(
    fig: Any,
    output: str | Path,
    *,
    force: bool = False,
    **kwargs: Any,
) -> Path:
    """Write ``<output>`` (a ``.facts.json`` path) next to an exported figure."""
    path = Path(output)
    if not path.name.endswith(".facts.json"):
        raise CliError("a fact sheet file name must end with .facts.json")
    target = checked_output_file(path, force=force)
    emit_json(collect_facts(fig, **kwargs), output=target, force=force)
    return target


def _demo(directory: str) -> int:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(3.5, 2.4), layout="constrained")
    ax.errorbar([0, 1, 2], [0.71, 0.78, 0.80], yerr=[[0.02, 0.03, 0.02], [0.03, 0.02, 0.02]],
                fmt="o", label="invented model")
    ax.set(xlabel="Components kept", ylabel="Score (higher is better)")
    ax.legend()
    path = write_fact_sheet(
        fig, out / "demo.facts.json",
        claim="Score rises with the number of components kept (invented data).",
        uncertainty="95% interval across 5 invented splits",
        n=5, unit_of_replication="split",
    )
    plt.close(fig)
    print(path)
    return 0


def _self_check() -> int:
    """Error-bar cases that once lost or crashed the fact sheet."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    def errors(fig: Any) -> dict[str, Any]:
        series = collect_facts(fig)["read_from_artists"][0]["series"]
        return next(item for item in series if item["kind"] == "errorbar")["y_error"]

    fig, ax = plt.subplots()
    ax.bar([0, 1], [5, 6])
    ax.errorbar([0, 1], [5, 6], yerr=[0.5, 0.6], fmt="none")
    sizes = errors(fig)["lower_size"]
    assert [round(v, 6) for v in sizes] == [0.5, 0.6], sizes
    plt.close(fig)

    fig, ax = plt.subplots()
    ax.errorbar([1, 2, 3], [3, float("nan"), 4], yerr=[0.1, 0.2, 0.3], fmt="o")
    got = errors(fig)
    assert got["lower_size"][1] is None and round(got["lower_size"][2], 6) == 0.3, got
    plt.close(fig)
    print("figure_facts self check passed")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--demo", metavar="DIR", help="write a demo fact sheet into DIR")
    parser.add_argument("--self-check", action="store_true", help="run the built-in error-bar checks")
    args = parser.parse_args(argv)
    try:
        if args.self_check:
            return _self_check()
        if args.demo:
            return _demo(args.demo)
        parser.print_help()
        return 0
    except CliError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

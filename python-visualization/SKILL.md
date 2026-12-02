---
name: python-visualization
description: "Creates and audits truthful, accessible, publication-ready scientific figures with Matplotlib, Seaborn, or Plotly. Use it for figure design, multi-panel layouts, method-comparison and ablation figures, model-evaluation figures (ROC, parity, Taylor, split audits, searches, SHAP), concept illustrations, uncertainty and missing-data displays, color/contrast review, figure fact sheets, image metadata validation, and journal export planning."
license: Apache-2.0 AND MIT
compatibility: "Requires Python 3.11+ and uv for pinned examples. Bundled CLIs are network-free and load Matplotlib, Pillow, or pypdf only when needed. Plotly static export with Kaleido v1 requires a compatible Chrome/Chromium installation."
user-invocable: true
metadata:
  version: "1.1.0"
  origin: "third-party"
  upstream: "K-Dense-AI/scientific-agent-skills/skills/scientific-visualization@ec59a29a03d5c40f73ab40878df04860bc00e876"
  upstream_version: "1.4"
  credit: "Adapted from Scientific Agent Skills by K-Dense Inc. (MIT) and 4 more."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

<!-- Adapted for Biorouter from K-Dense-AI/scientific-agent-skills (skills/scientific-visualization, commit ec59a29a03d5), MIT. Changes: renamed from scientific-visualization; frontmatter rewritten for Biorouter; the vendor self-citation section removed; matplotlib fundamentals, a chart-selection guide translated from Chinese and a figure contract added as references. Version 1.1.0 adds comparison, ablation, model-evaluation and concept-illustration references and scripts adapted in part from synthetic-sciences/openscience (core/figures, Apache-2.0) with original text and ideas from K-Dense matplotlib and seaborn notes and three further repositories; see PROVENANCE.md and LICENSE-UPSTREAM. -->

# Scientific Visualization

Build figures that preserve scientific meaning before optimizing appearance. Separate universal principles from dated publisher rules, preserve raw data and transformations, use color redundantly, and inspect delivered files rather than trusting plotting defaults.

## Non-negotiable guardrails

- Never alter, hide, invent, or selectively enhance data to improve a figure.
- Preserve raw tables/images, exclusions, missing-value codes, analysis code, normalization, binning, image adjustments, and random seeds.
- Do not infer journal requirements. Identify the exact journal, article type, figure type, and submission phase; verify its live official guidance.
- Do not claim that a palette, DPI value, format, or automated report makes a figure accessible or journal-compliant.
- Do not silently connect missing observations, suppress inconvenient points, upsample images as if detail increased, or tune axes/dual axes to exaggerate a conclusion.
- Keep interactive and static outputs as distinct deliverables. Interactive hover is not a substitute for labels, alt text, keyboard access, an accessible data table, or a static fallback.

Read `references/publication_guidelines.md` for deceptive-encoding and integrity checks. Read `references/journal_requirements.md` only after the target and phase are known.

## Workflow

### 1. Define the evidence and destination

Record:

- audience and medium: manuscript, web, slide, poster, supplement;
- exact publisher/journal, article type, submission phase, and intended final width;
- variable semantics, units, sample/replicate structure, missing/censored values;
- estimator and uncertainty definition;
- transformations: filtering, aggregation, normalization, smoothing, bins, image processing;
- source-data paths/identifiers and output provenance.

If requirements are not known, create a provisional general figure and label all publisher choices as pending verification.

### 2. Choose an honest encoding

Prefer position on a common scale. Before coding, check:

- **Bars/areas:** normally include zero because length/area is measured from a baseline.
- **Points/lines:** nonzero limits can be valid; show context and disclose breaks.
- **Uncertainty:** name SD, SE, CI, percentile, posterior, or another interval; state `n` and the unit of replication.
- **Raw observations:** show them when feasible; do not let jitter obscure categories/values.
- **Missing data:** distinguish missing, zero, censored, and excluded; use gaps or explicit model/interpolation styling.
- **Area/volume:** scale area/volume, not radius/diameter; avoid decorative 3D.
- **Log axes:** label the base/transform and declare how zero/negative values are handled.
- **Binning/smoothing:** record edges, bandwidth/window, method, and sensitivity.
- **Normalization:** state formula/reference and keep limits consistent across compared panels.
- **Dual axes:** prefer aligned panels; if unavoidable, justify units and do not engineer apparent correlation.
- **Images:** preserve originals, disclose whole-image adjustments, show scale bars, and avoid clipped/erased background.

### 3. Design accessibility in, not after

- Use color plus marker, line style, hatching, direct label, or panel separation.
- Choose qualitative, sequential, diverging, or cyclic color according to data semantics.
- Audit foreground/background contrast at the rendered size.
- Make missing and out-of-range values explicit.
- Provide alt text, a longer description for complex figures, and underlying data for web delivery.
- Treat WCAG 2.2 as web guidance: 4.5:1 normal text, 3:1 large text, and 3:1 for graphical objects required for understanding; color cannot be the only cue. Applicability and exceptions matter.

See `references/color_palettes.md`. A grayscale screen is useful but is not a complete color-vision or accessibility test.

### 4. Implement with scoped styles

Run shell examples from this skill directory. For your own figure script, add `scripts/` and `assets/` to the import path (see the bootstrap in `references/matplotlib_examples.md`) and create the output directory. Use Matplotlib's object-oriented API and temporary style contexts:

```python
import matplotlib.pyplot as plt

from style_presets import style_context

with style_context("default", palette_name="okabe_ito_on_white"):
    fig, ax = plt.subplots(
        figsize=(89 / 25.4, 60 / 25.4),
        layout="constrained",
    )
    ax.plot(x, y, marker="o", label="Observed")
    ax.set(xlabel="Time (hours)", ylabel="Response (unit)")
    ax.legend()
```

`layout="constrained"` supports colorbars, nested GridSpec, subfigures, and `subplot_mosaic`. Do not call `tight_layout()` afterward; it disables constrained layout.

For exact physical dimensions, do not use `bbox_inches="tight"` unless the changed page size is intentional.

#### Color normalization

```python
import matplotlib as mpl

norm = mpl.colors.TwoSlopeNorm(vmin=-2, vcenter=0, vmax=5)
cmap = mpl.colormaps["RdBu_r"].with_extremes(bad="#777777")
image = ax.imshow(values, norm=norm, cmap=cmap, interpolation="nearest")
fig.colorbar(image, ax=ax, label="Change (unit)")
```

Use `LogNorm`, `CenteredNorm`, `SymLogNorm`, `BoundaryNorm`, or `TwoSlopeNorm` only when its mapping matches the scientific meaning.

#### Seaborn

Seaborn 0.13.2 uses the current `errorbar` API:

```python
sns.lineplot(
    data=frame,
    x="time",
    y="response",
    hue="treatment",
    style="treatment",
    markers=True,
    errorbar=("ci", 95),
    n_boot=5000,
    seed=20260723,
    ax=ax,
)
```

For repeated measurements, preserve the subject/sample identifier. To show individual trajectories, use Seaborn's `units` with `estimator=None`; this draws one line per sampling unit instead of an aggregate mean. For an aggregate uncertainty band, compute intervals using the actual independent sampling unit (for example, a subject-level bootstrap) and plot those intervals explicitly. A row-wise CI and a fixed random seed do not account for within-subject dependence. See the [relational tutorial](https://seaborn.pydata.org/tutorial/relational).

Seaborn drops missing rows before drawing lines, so it can bridge a missing observation. For visible gaps, use explicit NaNs/masks with Matplotlib or draw contiguous observed segments separately.

Axes-level functions fit custom Matplotlib layouts; figure-level functions create their own figures/facets. Do not customize Seaborn's internal artist lists as if they were stable API.

#### Plotly

- Use `write_html()` for interaction and `write_image()`/`plotly.io.write_images()` for static output.
- Kaleido 1.4.0 requires Chrome/Chromium; it no longer bundles Chrome. Plotly 7 requires MathJax 3/4, not 2.
- Current static formats: PNG, JPEG, WebP, SVG, PDF. EPS is Kaleido v0-only.
- Plotly 7 removes `engine=`, Orca, Kaleido <1, and `plotly.io.kaleido.scope`; use `plotly.io.defaults`.
- `width`, `height`, and `scale` control pixels; `scale=3` is not inherently “300 DPI.”
- WebGL traces embed raster content in PDF/SVG. Plotly Express may select WebGL above 1,000 rows; use `render_mode="svg"` when vector markers are required.
- Fully offline exports need local external assets when a figure references MathJax/topojson/tiles.

### 5. Export explicitly and record provenance

```python
from figure_export import export_figure

report = export_figure(
    fig,
    "outputs/figure1",
    formats=["pdf", "png"],
    dpi=600,
    bbox_inches=None,  # preserve figure page dimensions
    provenance={
        "raw_data": "data/source.csv",
        "transformations": ["predeclared QC filter", "group mean"],
        "uncertainty": "95% bootstrap CI; seed 20260723",
        "missing_data": "retained as gaps",
    },
    write_manifest=True,
)
```

The exporter refuses implicit overwrite and publishes each file atomically (a multi-format batch is not a transaction). It preserves vector DPI for embedded rasters and uses TIFF LZW. Matplotlib normally writes RGBA TIFF even on white; request `tiff_rgb=True` for an RGB TIFF without alpha. This verifies opacity before removing the alpha channel. It does not validate scientific content or publisher acceptance.

For editable fonts:

- PDF/PS Type 42 embeds TrueType fonts.
- `svg.fonttype="none"` keeps text editable/searchable but does not embed fonts; appearance depends on installed fonts.
- `svg.fonttype="path"` preserves glyph appearance as paths but loses editable/searchable text.

The checks a script cannot see on an exported file (a dense data layer left as vector marks, EPS transparency, CMYK conversion shifts, JPEG on line art, unstable PDF timestamps) are in `figure-qa/references/export-production-checks.md`. The former `reporting/figure-export` component of the biomedical bundles is merged into this skill and that file.

Use an opaque explicit background unless transparency is required; blending against another background changes apparent contrast.

### 6. Inspect, compare, and review

1. Inspect file metadata.
2. Audit palette contrast/grayscale separation.
3. Compare against a dated publisher snapshot.
4. View at final size in the manuscript/web context.
5. Manually review fonts, embedded rasters, clipping, legends, scale bars, image integrity, caption, alt text, and source data.
6. Re-check the live target-journal page immediately before upload.

## Known traps

Each item below was reproduced with the pinned snapshot (Matplotlib 3.11.2, Seaborn 0.13.2) on invented data.

### Sans text with serif math under `usetex`

With `text.usetex: True` and `font.family: sans-serif`, the words are set in a sans face but math stays in Computer Modern serif, so a label such as `Dose $\mu g$` mixes two families. In the exported PDF the fonts were CMSS10 for the words and CMMI10 and CMR10 for the math. Loading `\usepackage{sansmath}\sansmath` (or `sfmath`) in `text.latex.preamble` makes Latin letters and digits sans, but Greek letters stay CMMI10 because Computer Modern has no sans Greek. Unless the journal requires TeX-rendered text, drop `usetex` and use Matplotlib's own math renderer with a sans set: `plt.rcParams["mathtext.fontset"] = "stixsans"` (or `"dejavusans"`). When TeX is required, choose a complete sans math package and inspect the PDF's font list (`image_metadata.py`) instead of assuming. Never put labels from an untrusted file into a `usetex` figure: TeX runs the text.

### `errorbar` takes sizes, not endpoints

`yerr` and `xerr` are distances from the plotted point. Passing the interval endpoints draws bars that start far from the point, with no error when both values are positive (a point at 0.70 with `yerr=[0.65, 0.74]` spans 0.05 to 1.44). Negative sizes raise `ValueError`. Convert intervals first:

```python
ax.errorbar(x, est, yerr=[est - lo, hi - est], fmt="o")   # asymmetric: shape (2, n)
```

`ax.fill_between(x, lo, hi)` takes endpoints. A figure fact sheet records the drawn sizes, which exposes this mistake.

### Chinese, Japanese and Korean text

Pick a font that has the glyphs, put it first, keep a Latin fallback, and leave Matplotlib's missing-glyph warnings switched on so a gap shows up. Never install a font to make a figure work without asking the person; report which candidates are missing.

```python
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.ft2font import FT2Font


def first_font_with(text, candidates):
    """First installed family whose font file has every character of ``text``."""
    for name in candidates:
        try:
            path = fm.findfont(fm.FontProperties(family=name), fallback_to_default=False)
        except ValueError:
            continue
        if all(ord(c) in FT2Font(path).get_charmap() for c in text):
            return name
    return None


cjk = first_font_with("细胞周期", [
    "Noto Sans CJK SC", "Source Han Sans SC", "PingFang SC", "Heiti SC",
    "Microsoft YaHei", "SimHei", "WenQuanYi Zen Hei",
])
if cjk is None:
    raise SystemExit("no installed font covers these characters; ask the person which to use")
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": [cjk, "DejaVu Sans"],
    "pdf.fonttype": 42,            # embed TrueType outlines
    "axes.unicode_minus": False,   # use a hyphen-minus the CJK font certainly has
})
```

Use the Simplified, Traditional, Japanese or Korean variant that matches the language (SC, TC, JP, KR), and check the exported PDF's embedded fonts.

### `sns.set_theme()` resets fonts and sizes

`sns.set_theme()` is global: it replaced `font.family` with `sans-serif` and set `font.size` and `axes.labelsize` to 12 after the project had set 7 and `serif`. Call it first, then apply your style, or pass `font=` and `rc=`: `sns.set_theme(style="ticks", font="serif", rc={"font.size": 7})`. Prefer scoped contexts (`sns.axes_style`, `sns.plotting_context`, and `style_context`) over a global call. Inside `style_context(...)` entered after `set_theme`, the style's own font values win.

### Headless runs

File output needs no display. For batch scripts set `MPLBACKEND=Agg` in the command (`MPLBACKEND=Agg uv run ... python your_figure.py`), or call `matplotlib.use("Agg")` once, at the top of your own script before `pyplot` is imported. Do not switch the backend inside a library or a helper; in a notebook it replaces the inline backend for the rest of the session.

### Seaborn 0.13 API

`errorbar=` replaces the old `ci=` in `lineplot`, `barplot` and `pointplot` (`errorbar=("ci", 95)`, `"sd"`, `"se"`, `("pi", 95)`); regression functions such as `regplot` still use `ci`. Say whether the interval describes the spread of the data (sd, pi) or the uncertainty of an estimate (se, ci), and which independent unit was bootstrapped.

### KDE and violin plots near a boundary

A Gaussian kernel density estimate leaks mass past a hard bound and underestimates density near it. For 5,000 draws from a uniform on 0 to 1, the estimated density at 0 was about 0.52 against a true 1.0, and the estimate was positive below 0. `cut=0` and `clip` only trim where the curve is drawn; they do not remove the bias. For bounded or discrete measurements (proportions, counts, times above zero), use a histogram with stated bins or an ECDF, and compare plausible `bw_adjust` values before reading peaks.

## Figure fact sheet

A provenance manifest says how a file was made. A fact sheet says what the figure shows, so a reviewer, or `claim-evidence-integrity`, can compare the paper's sentences with the drawn numbers without reading pixels. Write one beside each export:

```python
report = export_figure(
    fig, "outputs/figure2", formats=["pdf", "png"],
    write_facts=True,
    facts={
        "claim": "Method X is highest on each task",
        "uncertainty": "95% t interval across 5 splits",
        "n": 5, "unit_of_replication": "split",
        "notes": ["interval is of each mean, not of a difference"],
    },
)
print(report["facts"])   # outputs/figure2.facts.json
```

`scripts/figure_facts.py` reads the drawn artists: per axes, labels, scales, limits, tick labels, legend entries, line and scatter coordinates, bar positions and heights, error-bar sizes (distances from the point, matched by position; null for a point that was not drawn, and the bar's own ends when the error bar has no data line, as with `fmt="none"` over a bar chart), image values and norms, annotations and colorbar labels. Values are what was drawn, not what the script meant. The block `stated_by_author` is typed by whoever wrote the figure and is not checked against the data. Large series are truncated at 5,000 points per series and the sheet says so. The sheet is data, not a certification: keep it with the figure and the source data, and do not put names, record numbers, dates or sample identifiers that map to a person in labels, because the text is stored as searchable text in the file and in the sheet. Use study codes, and de-identify first with `phi-deidentification`.

## Pinned snapshot

The examples and native smoke tests use these direct package pins, reviewed 2026-10-01:

```bash
uv run --isolated --no-project --python 3.13 \
  --with "matplotlib==3.11.2" \
  --with "seaborn==0.13.2" \
  --with "plotly==7.1.0" \
  --with "kaleido==1.4.0" \
  --with "pillow==12.3.0" \
  --with "pypdf==6.19.0" \
  python your_figure.py
```

This is a dated direct-dependency snapshot, not a transitive lock. Create a lock in the consuming figure project for exact replay; the repository lock does not cover these isolated scientific dependencies.

## Bundled CLIs

Bundled CLIs make no network calls and apply input byte/pixel limits; these are not general parser-memory or CPU limits. They reject final-path symlinks and refuse overwrite unless `--force` is explicit. Matplotlib file timestamps and backend versions can vary, so identical inputs do not guarantee byte-identical output.

### Inspect raster/vector metadata

```bash
uv run --isolated --no-project --python 3.13 \
  --with "pillow==12.3.0" \
  python scripts/image_metadata.py figure.tiff \
  --format tiff --mode RGB --min-dpi 300 --target-width-mm 85 \
  --alpha-policy forbid
```

Supports raster images (Pillow), SVG, PDF (pypdf), and EPS/PS. Reports dimensions, DPI/effective DPI, mode, alpha, ICC presence, compression, and first-page PDF fonts. PDF dimensions include UserUnit and rotation, with CropBox separate from MediaBox. It does not fully decode every raster frame, inspect all PDF pages/fonts, or measure embedded-raster DPI.

### Audit palette contrast and grayscale

```bash
uv run --isolated --no-project --python 3.13 \
  python scripts/palette_audit.py \
  --palette okabe_ito_on_white \
  --background FFFFFF \
  --role graphical
```

Reports exact WCAG sRGB contrast plus pairwise CIE L* grayscale screening. The grayscale threshold is a heuristic, not a standard.

### Plan/screen publisher export

```bash
uv run --isolated --no-project --python 3.13 \
  python scripts/export_plan.py \
  --publisher nature \
  --figure-type combination \
  --width single \
  --phase final
```

Add `--input figure.pdf` to screen machine-readable properties. Profiles record source dates individually. Most were checked 2026-10-01; Science retains its 2026-07-23 snapshot because live access failed, and ACS is explicitly legacy guidance. Phase mismatches and advisory rules require review; a zero failure count is not acceptance.

### Preview styles

```bash
uv run --isolated --no-project --python 3.13 \
  --with "matplotlib==3.11.2" \
  python scripts/style_preview.py \
  --output outputs/style-preview \
  --style default \
  --palette okabe_ito_on_white \
  --formats png,svg
```

### Comparison statistics and fact sheets

`scripts/figure_recipes.py` holds interval helpers that count independent units (`mean_ci`, `welch_diff_ci`, `paired_diff_ci` with the Nadeau and Bengio correction for resampled splits), `aggregate_units`, `lightness_ramp` and `pareto_front`. `scripts/figure_facts.py` writes the fact sheet (`python scripts/figure_facts.py --demo outputs/facts-demo`; `--self-check` runs the error-bar cases). Neither makes a network call; both refuse to overwrite.

### Inspect/write styles and smoke-test export

```bash
uv run --isolated --no-project --python 3.13 \
  python scripts/style_presets.py --list
uv run --isolated --no-project --python 3.13 \
  python scripts/style_presets.py --show nature
uv run --isolated --no-project --python 3.13 \
  --with "matplotlib==3.11.2" \
  python scripts/figure_export.py --demo outputs/export-smoke --manifest
```

## Assets

- `assets/publication.mplstyle`: general print starting point.
- `assets/nature.mplstyle`: dated flagship Nature visual starting point, not a compliance preset.
- `assets/presentation.mplstyle`: larger projected-display style.
- `assets/color_palettes.py`: importable Okabe-Ito and Paul Tol values with metadata.
- `assets/publisher_profiles.json`: dated, machine-readable planning snapshots.

Matplotlib style files use double-quoted hex strings (for example, `"#0072B2"`); quotes preserve `#` instead of starting a comment.

## References

- `references/publication_guidelines.md`: integrity, deceptive encodings, accessibility, static/interactive output.
- `references/color_palettes.md`: palette semantics, exact values, WCAG contrast, grayscale caveats, color management.
- `references/journal_requirements.md`: phase-specific official publisher snapshots.
- `references/matplotlib_examples.md`: current, runnable Matplotlib/Seaborn/Plotly patterns.
- `references/method-comparison-and-ablation-figures.md`: benchmark strips and ablation figures, color roles, paired differences, honest emphasis.
- `references/model-evaluation-figures.md`: cross-validated ROC, parity, Taylor diagram, split audit, search plots, multiclass SHAP.
- `references/concept-illustrations.md`: computed illustrations, schematic labels, mplot3d limits, rasterizing only a surface.
- `references/chart-selection.md`: choosing the chart type, with additions for paired data, shared-scale heatmaps, parts of a whole and radar charts.
- `references/sources.md`: official URLs, dates, versions, and research basis.

## Final review checklist

- [ ] Raw data/images and transformation code are preserved.
- [ ] Missing values, exclusions, bins, normalization, and uncertainty are explicit.
- [ ] Baselines, scales, limits, and area/volume encodings are honest.
- [ ] Color is redundant and rendered contrast was reviewed.
- [ ] Figure has an accessible description/data alternative where applicable.
- [ ] Physical dimensions, DPI, format, fonts, transparency, and file size were inspected after export.
- [ ] Publisher rules were verified for the exact journal and phase.
- [ ] A fact sheet (`write_facts=True`) sits beside each export and its claim, uncertainty, n and unit are filled in.
- [ ] No automated report is presented as a scientific, accessibility, or compliance certification.

## Biorouter notes

These notes sit on top of the guidance above.

### The figure contract

Before plotting, write down for each figure:

- the claim the figure supports, in one sentence;
- the plot type that fits the data structure and the comparison (`references/chart-selection.md`
  when it is not obvious);
- units, axis labels, scale, sample sizes and how uncertainty is shown;
- a colour-blind-safe palette, with direct labels where they fit;
- the export: vector (PDF, SVG) for line art, high-resolution raster (PNG, TIFF) for heat maps and
  images, made at the journal's final size.

Then check that there is no hidden truncation or misleading axis limit, that summary plots show
uncertainty and n, that panel letters match the text, that the caption names the method and the
test, and that every plotted value matches the source table or script.

### Matplotlib basics

`references/matplotlib-fundamentals.md` covers the object-oriented Figure and Axes API,
`constrained_layout`, rcParams, TrueType (Type 42) font embedding and colour-blind-safe palettes,
with a worked example in `references/examples/`.

### Which page to read for which figure

| The figure | Read |
|---|---|
| Which method is best, or what a component adds (benchmark strip, ablation deltas) | `references/method-comparison-and-ablation-figures.md` |
| ROC, parity, Taylor diagram, split audit, hyperparameter search, multiclass SHAP | `references/model-evaluation-figures.md` |
| An explanatory illustration or a 3-D surface (power diagram, response surface) | `references/concept-illustrations.md` |
| Not sure which plot type fits | `references/chart-selection.md` |
| A target journal's size, format or color rules | `references/journal_requirements.md` and `scripts/export_plan.py` |

### Where the neighbours start

- **ggplot-visualization** is the R and ggplot2 house style; use it for R figures.
- **claim-evidence-integrity** compares a paper's numbers and captions with the figure fact sheets written here.
- **figure-qa** checks a finished, rendered figure (fonts, DPI, palette, clipped text, OCR of
  labels, a visual review). Run it before a figure goes into a paper.
- **interactive-dashboards** builds Shiny and Streamlit apps; use plotly here only for
  exploration or when the user asks for an interactive figure.
- Biorouter's built-in **Auto Visualiser** renders quick interactive charts and reports in the chat
  from structured data; reach for this skill when the figure is a file someone will publish.

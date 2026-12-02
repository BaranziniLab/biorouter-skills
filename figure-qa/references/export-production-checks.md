# Export production checks

These are the export problems a journal's production desk finds and a rendered-PNG review does not. They complement `publication-checklist.md` (what the figure must show) and `journal-specs.md` (limits per journal); the file-level inspection and the journal profiles are in the `python-visualization` skill. Written for Biorouter, with the topics first collected in the former `reporting/figure-export` component of the biomedical bundles (merged into `python-visualization` and this skill).

## A figure is four layers

Vector structure (axes, ticks, lines, error bars, annotations), a raster data layer (dense scatter, heatmap, micrograph), type, and the colour encoding. Check that each layer has the representation it needs.

## Checks

- **Dense data layer.** A scatter with 100,000 points or more drawn as vector marks gives a very large PDF that some editors and typesetters cannot open. Rasterize only that layer (matplotlib `rasterized=True`, or `ax.set_rasterization_zorder(0)` for everything below a z-order; `ggrastr::rasterise()` in R) and keep axes and text vector.
- **Resolution on vector files.** A vector PDF has no resolution. `dpi` on save sets only the embedded raster layer. The size control is the physical figure size: design at the journal's column width from the start, because rescaling a 300 dpi raster to 200 percent halves its effective resolution.
- **Fonts.** Matplotlib writes Type 3 fonts into PDF and PostScript by default, which editors import as outlined shapes. Set `pdf.fonttype` and `ps.fonttype` to 42 for editable TrueType text. `svg.fonttype = "none"` keeps SVG text selectable but does not embed the font, so the viewer needs it; `"path"` is portable but not editable. In R use `cairo_pdf` for PDF (the base `pdf()` device handles fonts and transparency poorly) and `ragg` for PNG and TIFF.
- **Transparency.** EPS has no alpha channel; overlapping translucent marks become opaque and lose density information. Use PDF or SVG when transparency carries meaning, or rasterize that layer, or show density with hexbin or a 2-D density.
- **Colour space.** Matplotlib and ggplot2 work in RGB. A journal's conversion to CMYK shifts saturated colours (pure blue and vivid green or cyan darken). Keep colours a little off full saturation, submit RGB unless the journal says otherwise, and soft-proof downstream if the colour matters. Do not claim a CMYK figure from a library that only writes RGB.
- **Raster formats.** JPEG is lossy and rings around text and thin lines: use it for photographs only. TIFF with LZW suits 8-bit figures; for 16-bit use ZIP, because LZW can enlarge them.
- **Hairlines.** Strokes thinner than about 0.25 pt (0.1 mm) can drop out or thicken at the printer's raster image processor even in a vector file; keep lines at or above the journal's minimum weight.
- **Reproducible files.** Matplotlib stamps a creation date into each PDF, so identical runs differ byte for byte; pass `metadata={"CreationDate": None}` to `savefig`, or set `SOURCE_DATE_EPOCH`. `bbox_inches="tight"` recomputes the box from drawn content, so the size depends on font metrics and a figure meant to be exactly one column wide can come out a few millimetres off; design to size with `constrained_layout=True` and save without it. Pin or record the font, since another machine's substitute font changes widths and line breaks. Use the Agg backend on a machine without a display.

## What to report

For each item that fails, report the file, the measured value and the one-line fix. A passing check on the PNG preview says nothing about fonts, layers, colour space or file size, so state which of these were inspected on the exported file and which were not.

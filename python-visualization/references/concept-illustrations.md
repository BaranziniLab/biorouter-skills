# Concept illustrations

Use this page for figures that explain an idea instead of reporting data: two overlapping distributions that define power, a response surface that shows what an optimizer does, a geometric construction. They are easy to draw by hand and easy to get quietly wrong. The rule is to compute what you draw and to label what is not data.

Blocks start with `# Uses the setup block` where they depend on the setup block below.

## Setup block

```python
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np

skill_root = Path.cwd()  # run from the skill directory
sys.path[:0] = [str(skill_root / "scripts"), str(skill_root / "assets")]
Path("outputs").mkdir(exist_ok=True)

from figure_export import export_figure
from style_presets import style_context

mm = 1 / 25.4
```

## Rules

1. **Compute what you draw.** A curve comes from a function evaluated at numbers; a shaded area comes from the same function integrated or summed; a threshold is a number in the script. When the figure prints a value ("Type I error = 0.050", "power = 0.80"), that value is computed from the drawn distributions, and the script asserts it against the stated design (for example that a one-sided critical value of 1.645 gives 0.05). Hand-sketched curves that only look right are how a power diagram ends up with a threshold at the wrong place.
2. **Label toy data as a schematic.** If the numbers are illustrative, write "Schematic" and the fact that no data were used on the figure itself, where it survives being copied into a slide. Never reuse an illustration's invented values in a Results section.
3. **State parameters.** Effect size in standard errors, sample size, variance, random seed: whatever produced the curves goes in the caption or the script header so a reader can reproduce it.
4. **One idea per figure.** If a second idea needs a second axis or a second color scale, make a second figure.
5. **Keep the same encodings as the data figures**: the same palette roles, the same fonts and the same print width. An illustration that looks like a different paper's figure breaks the reading.
6. **Diagrams of methods and pipelines are not drawn here.** Use the diagram guidance in `scientific-artifacts`, which keeps the content on the machine. No external image model is called from this skill.

```python
# Uses the setup block above.
# Concept illustration: compute what you draw. Tail areas come from the same
# distributions that are plotted; the figure is labelled as a schematic.
import math

def normal_pdf(x, mu, sd):
    return np.exp(-0.5 * ((x - mu) / sd) ** 2) / (sd * math.sqrt(2 * math.pi))

def normal_sf(x, mu, sd):                      # upper-tail probability, no SciPy needed
    return 0.5 * math.erfc((x - mu) / (sd * math.sqrt(2)))

mu0, mu1, sd = 0.0, 2.5, 1.0                  # illustrative effect, in standard errors
crit = 1.645                                  # one-sided test at alpha = 0.05
alpha = normal_sf(crit, mu0, sd)
power = normal_sf(crit, mu1, sd)
assert abs(alpha - 0.05) < 1e-3               # the drawn threshold matches the stated alpha

x = np.linspace(-4, 7, 600)
with style_context("default", palette_name="okabe_ito_on_white"):
    fig, ax = plt.subplots(figsize=(89 * mm, 55 * mm), layout="constrained")
    ax.plot(x, normal_pdf(x, mu0, sd), color="#7F7F7F", label="Null")
    ax.plot(x, normal_pdf(x, mu1, sd), color="#0072B2", label="Alternative")
    tail = x >= crit
    ax.fill_between(x[tail], normal_pdf(x[tail], mu0, sd), color="#D55E00", alpha=0.45, lw=0,
                    label=f"Type I error = {alpha:.3f}")
    ax.fill_between(x[tail], normal_pdf(x[tail], mu1, sd), color="#0072B2", alpha=0.2, lw=0,
                    label=f"Power = {power:.2f}")
    ax.axvline(crit, color="black", lw=0.6, ls="--")
    ax.set(xlabel="Test statistic (standard errors)", ylabel="Density", yticks=[])
    ax.text(0.02, 0.98, "Schematic:\nillustrative parameters,\nno data", transform=ax.transAxes,
            ha="left", va="top", fontsize=6, style="italic")
    ax.legend(loc="center right", fontsize=6, bbox_to_anchor=(1.0, 0.62))
    export_figure(fig, "outputs/concept_power", formats=["pdf", "png"], overwrite=True)
    plt.close(fig)
print(round(alpha, 4), round(power, 4))
```

## 3-D surfaces with mplot3d

Matplotlib's `mplot3d` projects 3-D objects onto a 2-D canvas and sorts them by a per-object depth, not per pixel. Surfaces that intersect, thin bars and overlapping translucent objects can therefore draw in the wrong order. Use it for a single surface or a single curve, not for a scene.

- Fix the camera with `view_init(elev, azim)` and state it, or the next run may differ after an edit; set `set_box_aspect` so the proportions are chosen, not defaulted.
- Set every axis limit. Autoscaling a surface leaves unrelated margins and changes between runs.
- Avoid 3-D bar charts and 3-D pie charts for data; they hide values behind each other. A heatmap or small multiples read better.
- Colored surfaces need a labelled colorbar; a single color with shading needs none but then the height is read from the z axis only.
- Constrained layout does not include 3-D axis labels in its measurement. Place the axes by hand and leave room for the z label, as in the example.
- **Rasterize only the shaded surface.** `rasterized=True` on the surface keeps the file size small and the shading smooth while axes, ticks and text stay vector. Do not rasterize the whole figure to avoid a slow viewer; a vector figure with one embedded image is a normal result. Check the exported PDF in a viewer at the final size.

```python
# Uses the setup block above.
# mplot3d: one surface, fixed camera, rasterised surface only, vector axes and text.
u = np.linspace(-2, 2, 60)
X, Y = np.meshgrid(u, u)
Z = np.exp(-(X**2 + Y**2) / 1.5) * np.cos(2 * X)    # a computed function, labelled schematic
with style_context("default", palette_name="okabe_ito_on_white"):
    # mplot3d labels are not part of constrained layout: place the axes by hand and
    # leave room for the z label on the right.
    fig = plt.figure(figsize=(89 * mm, 75 * mm))
    ax = fig.add_axes((0.02, 0.02, 0.85, 0.88), projection="3d")
    ax.plot_surface(X, Y, Z, color="#56B4E9", linewidth=0, antialiased=True,
                    shade=True, rasterized=True)       # raster only the shaded surface
    ax.set(xlabel="x (a.u.)", ylabel="y (a.u.)", zlabel="Response (a.u.)",
           xlim=(-2, 2), ylim=(-2, 2), zlim=(-1, 1))   # set every limit; no autoscale surprises
    ax.view_init(elev=28, azim=-60)                    # record the angle in the caption
    ax.set_box_aspect((1, 1, 0.6))
    ax.set_xticks([-2, 0, 2]); ax.set_yticks([-2, 0, 2])
    ax.set_title("Schematic: computed from f(x, y), no data", fontsize=7)
    export_figure(fig, "outputs/concept_surface", formats=["pdf", "png"], dpi=300,
                  overwrite=True)
    plt.close(fig)
```

## Checklist

- [ ] Every value printed on the figure is computed from the plotted objects.
- [ ] The figure says "schematic" and "no data" when it is one.
- [ ] Parameters are in the caption or the script.
- [ ] A 3-D figure has fixed limits, a fixed camera and a stated box aspect, and only the surface is rasterized.
- [ ] Fonts, palette roles and width match the paper's data figures.

## Related pages

- `chart-selection.md` for data figures; `method-comparison-and-ablation-figures.md` and `model-evaluation-figures.md` for result figures.
- `scientific-artifacts` for method and pipeline diagrams and for slides and posters.

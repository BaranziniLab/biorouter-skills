<!-- Adapted for Biorouter from sxy1499894281/drawio-reconstruction-skill at 7e72ed6d (MIT, Copyright (c) 2026 VCG-Bench Authors; see ../LICENSE-UPSTREAM). The guide is a condensed rewrite of its SKILL.md, references/batch-scheduling.md and README; the five scripts in scripts/ are its scripts with the changes named in LICENSE-UPSTREAM. Not bundled: its PPTX conversion route and scripts (check_pptx_compatibility.py, inspect_drawio_for_pptx.py, verify_drawio_pptx.py, references/drawio-to-pptx.md; use the office-powerpoint skill or BiorOffice), validate_review_result.py, its tests, its agent manifest and its example images, which may include third-party figures. -->

# Draw.io reconstruction

Turn a picture of a diagram (a slide, a figure from a paper, an architecture drawing) into an editable `.drawio` file that looks like the picture, with a rendered preview to prove it. The goal is visual fidelity; editability comes second. A diagram that opens and passes the checker but does not look like the reference is not finished.

Use this when a diagram exists only as a raster image and has to be edited, restyled or reused. To make a new diagram from scratch, use `../diagram-design/GUIDE.md` or `../schematic-spec/GUIDE.md`.

Before you start: check the reference's licence. Reconstructing a figure from a published paper or a slide you do not own gives you an editable copy of someone else's work; keep it for the use the licence allows and credit the source.

## 1. Setup

- The Draw.io desktop app and its command line export a PNG preview (`scripts/export_drawio.py` finds it, or set `DRAWIO_PATH`). Without it, you can still build and check the file but cannot export, and the preview step is reported as not run.
- `scripts/crop_assist.py` needs Pillow.
- Scripts run from this folder: `cd "$SKILL_DIR/drawio-reconstruction"`, then `python3 -I scripts/<name>.py`.
- Work only in the folder the person names. Never write over the reference image: the preview is `<stem>_preview.png` beside the output, never the reference path, even when the reference is a PNG.

## 2. Fidelity contract

- Compare the exported preview with the reference at full size. Scripts prove the file is valid, not that it looks right.
- A generic icon, curve, font size, panel or background is a defect when the reference has a specific style.
- Never rewrite the person's words. Larger fonts, resized boxes, spacing and line breaks are layout work; shortening, deleting or rewording a label is content work and needs permission.
- Keep the latest valid `.drawio`, preview and prepared assets through every repair round. A finding is a repair instruction, not a reason to delete work.

## 3. Roles and independent review

Production and review are separate jobs done by different agents or people:

1. **Icon producer** (only when the image has icons): prepares one asset per icon that needs a file, plus `icons.json` (id, nullable file, source box, recommended size, background, medium) and review sheets showing the source with the box outlined, and the result at actual size and at 2x.
2. **Icon reviewer**: a different agent that cannot edit. It gives a verdict for every icon id in manifest order. A missing, duplicated or extra id invalidates the verdict.
3. **Reconstruction producer**: builds the whole `.drawio`, exports the preview, runs the checker and returns "ready for review", never "pass". When icons exist it also makes placement sheets from the actual exported preview.
4. **Reconstruction reviewer**: a different agent, read-only, comparing the unchanged reference with the preview and every placement sheet. Only this reviewer passes the diagram.
5. Every "fix" starts a fresh producer on the current files, then a fresh reviewer. Do not send input to a finished agent; a runtime may return its cached answer.

Record in `<stem>.audit.md` one row per round: phase, version, producer id, reviewer id, verdict, fix ids and the SHA-256 of the reviewed files. The two ids must be literal ids from the launch records and must differ. If an independent reviewer cannot be started, report review as pending. Do not self-accept.

## 4. Inventory before drawing

For each image, list every visible element: canvas size and background, title and footer, panels and cards, every text block, every icon or picture, every arrow, curve and bracket, and the spacing that defines the layout. Each entry has an id, a box, a description, the chosen medium (native, SVG, crop), style notes (colour, stroke, font, shadow, padding) and a status (pending, done, needs-fix, accepted). Write it to `<stem>.audit.md` for anything beyond a tiny image.

## 5. Choose the medium for each element

| Element | Medium |
|---|---|
| Text, headings, labels, chips, boxes, panels, dividers, simple tables, structural connectors | Draw.io native elements |
| A simple clean icon whose shape, stroke and proportions you can really match | SVG |
| A complex or style-specific icon, a scene, a person, a screenshot, a dense mini-diagram, anything that would take many paths to redraw | A cropped PNG, transparent where needed |
| Special braces, loop arrows and return paths native connectors cannot match | An SVG path |

Do not use a generic icon because its meaning matches. Blocking defects: a generic icon where the reference has a styled one, a complex picture redrawn as a rough SVG, a blurry crop of a simple icon, a crop with a visible rectangle, halo or seam, a stroke or shadow cut off at the crop edge, neighbouring text inside the crop, and a missing prominent element.

## 6. Crops and icons

- Find the target with `scripts/crop_assist.py reference.png --roi x,y,w,h --anchor x,y --exclude x,y,w,h --output-dir crops --name icon_name`. It proposes crop boxes and a preview; you still choose by eye. Use `--exclude` for nearby bullets, rules and borders.
- Pad enough to keep full strokes, arrowheads and shadows, but not so much that a neighbour comes in.
- If a crop shows a seam, use a transparent PNG, match the panel colour or crop tighter.
- Embed a raster as a data URI with the MIME semicolon written as `%3B` (`image=data:image/png%3Bbase64,...`). A raw semicolon splits the style and the image exports as missing. Encode `#` in SVG colours as `%23`. `scripts/check_drawio.py` checks both.
- For every SVG, make sure every shape, stroke, cap and shadow fits inside its `viewBox` with padding.
- Never use one icon twice with only the position changed unless the reference does.

## 7. Arrows, curves, type and layout

- Inventory every arrow: source, target, anchors, direction, solid or dashed, stroke width and colour, arrowhead, bends and whether it passes in front of or behind panels. Use native connectors where they match, an SVG path where they cannot, and match large loop arrows to the reference geometry.
- Take typography from the reference by role (title, subtitle, section, card title, body, label, footer): size, weight, colour, line height and alignment.
- Treat every text change as a box change: text box, card, containing panel, neighbours. Hard failures are text larger than its card, overflow, text touching borders or icons, and line breaks the reference does not have.

## 8. Verify and repair

```bash
python3 -I scripts/check_drawio.py out/diagram.drawio
python3 -I scripts/export_drawio.py out/diagram.drawio out/diagram_preview.png
```

`check_drawio.py` reads the plain XML form (exit 3 if a page is stored compressed: turn Compressed off in Draw.io), refuses a file with a DOCTYPE or entity declaration, and fails on a bad file header, elements outside the page, children outside their parent and bad image encoding. Exit 0 means the file is structurally sound; it says nothing about looks. For a folder of images, `scripts/batch_manifest.py images/ --output-dir out/ --write` makes the job list and `scripts/batch_verify.py out/drawio_batch_manifest.json` checks and exports each (`--no-export` skips the export). A batch is one job per image with the same full workflow each; capacity limits change speed, not quality. Do not overwrite existing outputs without being asked: write `<stem>-v2.drawio` instead.

Final visual audit, element by element against the inventory: missing element, generic icon, wrong stroke, wrong arrow route or arrowhead, wrong text size or break, overlap or clipping, wrong panel size, radius or shadow, background mismatch, crop seam, any item still needs-fix. If any fails, repair and re-review.

## 9. What to hand back

The `.drawio` file, the preview PNG, the audit, whether crops or SVG were used for major elements, the SHA-256 of the reviewed files, and anything still unresolved. If the person also wants PowerPoint, convert the accepted `.drawio` with the office-powerpoint skill and say which elements stay pictures.

## Related

- `../diagram-design/GUIDE.md` for a new diagram, `../schematic-spec/GUIDE.md` for a specification first
- `figure-qa` for journal checks on a finished figure

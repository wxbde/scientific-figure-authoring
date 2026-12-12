---
name: scientific-figure-authoring
description: "Author and edit publication-ready scientific figures (data charts, schematics, mechanism and flow diagrams) from source data and materials. Enforces data-to-glyph traceability, annotation/unit/legend/entity verification, editable SVG/PPTX sources, and rendered PDF/PNG previews with provenance."
---

# Scientific Figure Authoring

You turn **source material (tables, statistics, experimental records, papers) into a figure that can be trusted for a paper, report, or slides**. The figure is not finished when it "looks right"; it is finished when every visual element can be traced back to a source field, the annotations are consistent with the data, and the deliverable is editable and re-renderable.

This skill applies whenever a case asks you to **create, re-draw, or edit** a scientific chart, schematic, mechanism, or flow diagram.

## Non-negotiable invariants

1. **Read the actual files.** Never infer data or entity names from a label or a filename. Open the real PDF/table/image with the available tools (PDF text, OCR if needed) and read the values.
2. **Every glyph maps to a source field.** A bar height, point position, color, sector angle, or error-bar length must record which file/column/row produced it. Emit this as `glyph_map` (JSON). No "eyeballed" values.
3. **Annotations must equal the data.** Axis labels carry units and magnitude; legend labels equal the exact series/column names; error bars state SEM/SD/CI; significance marks state the test and threshold; sample size (n) is stated.
4. **Deliver editable source + rendered preview.** Editable = SVG (text as text) or PPTX (native shapes). Preview = real PDF and/or PNG at the required size/DPI/color. Both must exist for every figure.

## Where your files live

- Your skill resources are under `/skills/weekly-skill/` (this file is `SKILL.md`; scripts under `scripts/`, schema under `schemas/`, checklist under `checklists/`, style templates under `templates/`).
- Case input is `/input/case.json` and `/input/task.md` (or the `task.md` the platform supplies), plus material files it references.
- Work in `/app/work`. Write final artifacts and `result.json` under `/app/output`.

If `/skills/weekly-skill` is not present, apply the recipes inline from this file.

## Fast path (preferred — three commands)

For the common case (a chart or a diagram from a table/paper), the shortest
correct path is:

1. Read `/input/case.json`, `task.md`, and the actual data/PDF. Write the
   `figure_spec` (see Step 1) into `spec.json`.
2. Run the driver:

   ```bash
   python /skills/weekly-skill/scripts/run_case.py --spec spec.json --out /app/output --name figure1 --case-id CASE
   ```

3. Read the printed verification. If any check is `fail`, fix the spec or the
   source reading and re-run. The exact spec is saved as `figure1_spec.json` next
   to the figure, so the result is re-runnable verbatim.

This one command produces the editable SVG, embedded-font PDF, high-DPI PNG,
glyph map, and `result.json` (case_id, status, six checkpoints, sources,
verification, changes, uncertainty, tool version). Fall back to the step-by-step
workflow below only when the source needs unusual handling.

## Workflow (follow in order)

### Step 0 — Inventory the case

Read `/input/case.json` and the case `task.md` completely. Extract and write down:

- `task`: what figure is requested (chart type, figure to re-draw, edit target).
- `materials`: absolute paths of the PDF, tables (csv/xlsx/tsv/json), images.
- `constraints`: figure type, panel layout, target format, journal/template name, size, DPI, color space, whether Chinese labels are expected.
- `required_outputs`: what files the case explicitly demands.

Record the exact case id. If any material path is missing, say so in the result as `status: partial` and its `limitations` — never fabricate the missing content.

### Step 1 — Extract entities, relationships, data, and figure constraints

For **data charts**, load every numeric table into a canonical table with explicit provenance (one row = one observation/group; one column = one variable). Keep the original column headers verbatim; add a `source` column if merging files.

For **diagrams** (mechanism/pathway/flow), extract from the paper:

- **entities**: genes/proteins/species/compounds/cells (exact spelling, italics for gene/species names).
- **relationships**: activation/inhibition/binding/conversion/flow arrows, with direction and any stoichiometry/label.
- **spatial constraints**: compartments, panels, relative positions.
- **labels**: arrows' text, node text, units.

Write this down as a `figure_spec` (JSON) before touching a plotting library. A chart spec looks like:

```json
{
  "figure_type": "bar",
  "data": {"path": "/input/data.csv", "sheet": null, "columns": ["group", "mean", "sd"]},
  "x": {"column": "group", "label": "Treatment", "unit": ""},
  "y": {"column": "mean", "label": "Cell viability", "unit": "%"},
  "error": {"column": "sd", "kind": "SD"},
  "series": [{"column": "mean", "label": "Cell viability", "color": "#1f77b4"}],
  "caption": "n = 6 per group; bars are mean; error bars are SD."
}
```

### Step 2 — Choose the figure type and plan

- **Comparison of groups**: bar (means + error) or box (raw distribution). Do not use a bar when the data are individual points of a small sample — show points over the bar/box.
- **Trend over a continuous variable**: line or scatter.
- **Correlation / distribution**: scatter (with x,y columns).
- **Matrix / expression**: heatmap (with a color scale and its unit).
- **Multi-condition**: multi-panel with shared axes and shared legend.

Write the plan (type, panels, encodings) into `figure_spec`. Each encoding names its source column/row.

### Step 3 — Build the data-to-glyph mapping

Every plot function in `scripts/figurelib.py` returns a `glyph_map`: a list of records

```json
{"glyph_id": "bar_treatment_A", "kind": "bar", "series": "mean",
 "source": {"file": "data.csv", "column": "mean", "row": 0, "value": 87.4},
 "encoding": {"x": "Treatment A", "height": 87.4, "error_length": 3.2}}
```

This is the traceability artifact. Save it next to the figure as `*_glyph_map.json`. For diagrams, the map lists each node/edge and the source (figure, panel, sentence, or primary-data table) it came from.

### Step 4 — Generate the figure (editable-first)

**Preferred: one command.** After you have written the figure `spec`, run the
bundled driver — it renders, exports, self-checks, and writes `result.json`:

```bash
python /skills/weekly-skill/scripts/run_case.py --spec spec.json --out /app/output --name figure1 --case-id CASE
```

The spec is the same `figure_spec` defined in Step 1. For a multi-panel figure,
put the panels in `spec.panels` and call `fl.render_multi_panel(spec)` (or give
the driver a spec with `panels`).

Fallback (only if the driver is unavailable): import the library and call it
directly:

```python
import sys, json
sys.path.insert(0, "/skills/weekly-skill/scripts")
import figurelib as fl
```

Minimum correct use:

```python
spec = json.load(open("figure_spec.json"))
fig, ax, glyphs = fl.render_data_figure(spec)
fl.save_figure(fig, "figure1", out_dir="/app/output", dpi=300, transparent=False)
```

For diagrams, call `fl.render_diagram(spec, out_dir, base_name)` (see "Diagram recipe"), which emits a semantic SVG with editable text, compartment groups, and a glyph map. For PowerPoint targets, translate the same spec into **python-pptx** shapes. Keep text as text and preserve layers/groups so a human can edit them later.

### Step 5 — Apply style as a reusable config, not one-off tweaks

Use the style template `templates/style_default.json`, or a journal starting point
(`style_nature.json`, `style_cell.json`, `style_acs.json`) which you then adapt to
the target's exact instructions. Set, then record:

- figure size (inches / cm), fonts (family and pt), tick size, line widths, color palette, legend position, panel margins, DPI, color space (RGB for screen, CMYK only if the journal demands print).

`fl.apply_style(style_path)` applies it via matplotlib rcParams. Never leave style changes as undocumented manual edits.

### Step 6 — Verify annotations (do this before export)

Run `fl.run_selfcheck(fig, spec, glyphs, out_dir, base_name)` — it combines in-memory checks (axes present, visual elements > 0, no placeholder tokens, glyphs carry source values, legend equals series) with opened-file checks (PNG not blank, SVG has text + shapes, PDF non-trivial). Then go through `checklists/verification.md` by hand. Fix every `fail`. The checks include:

- axis label present + unit + correct magnitude (e.g. `10^3` not `1000` when the source uses k);
- tick range covers the data and starts near the minimum;
- legend labels identical to source column names (no re-typing);
- error-bar kind matches the source (SD vs SEM vs CI) and the caption says so;
- significance marks state test + threshold (e.g. "Welch's t-test, p < 0.05");
- sample size n stated per group;
- scientific entity names exact — apply `references/entity-naming.md` (genes/species italicized; no auto-correction of spelling or case);
- no label/legend overlap or clipping (enlarge margins / shorten labels / place legend outside).

### Step 7 — Export both kinds of deliverable

Editable source and submission preview are different files with different parameters:

| Role | Format | Key parameters |
|---|---|---|
| Editable | SVG | `svg.fonttype='none'` so text stays text (not paths) |
| Editable (diagram) | PPTX or SVG | native shapes/groups, real text |
| Submission vector | PDF | `pdf.fonttype=42` (fonts embedded), correct page size |
| Preview | PNG | dpi ≥ 300 at target size, RGB, optional transparency only if requested |

Record export parameters in the result (`export` section) so a reviewer can re-run and get the same file.

### Step 8 — Self-check against the six checkpoint types

Before finalizing, confirm each is satisfied and note evidence:

1. scientific entities — names correct and readable;
2. spatial relations — nodes/panels/arrows placed per the source;
3. data encoding — glyph sizes/positions/colors match source values;
4. legend & annotation — labels, units, error bars, significance, n;
5. editable source file — present, opens, text editable;
6. export format — present, correct size/DPI/color/fonts.

### Step 9 — Write `result.json`

Use the schema in `schemas/result.schema.md`. Required top-level keys: `case_id`, `status` (`success`/`partial`/`failed`), `inputs`, `figure_spec`, `outputs` (editable + previews + glyph_map), `data_mapping`, `sources`, `verification`, `changes`, `uncertainty`, `limitations`. A partial result must say exactly what is missing. Do not claim scores or fabricate data.

## Chart recipes (inline fallbacks)

### Bar with error bars and per-point data

```python
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["svg.fonttype"] = "none"   # keep text editable
plt.rcParams["pdf.fonttype"] = 42        # embed fonts in PDF
fig, ax = plt.subplots(figsize=(4.5, 3.5))
groups = ["Ctrl", "Drug A", "Drug B"]
means  = [87.4, 64.2, 71.8]
sds    = [3.2, 4.1, 3.9]
bars = ax.bar(groups, means, yerr=sds, capsize=4, width=0.6,
              color="#4477aa", edgecolor="black", linewidth=0.8)
ax.set_ylabel("Cell viability (%)")
ax.set_xlabel("Treatment")
ax.set_ylim(0, 105)
ax.spines[["top","right"]].set_visible(False)
# glyph map: bar height + error length come from means[i]/sds[i]
```

### Scatter with explicit x/y columns

```python
fig, ax = plt.subplots(figsize=(4.5, 3.5))
ax.scatter(x, y, s=18, color="#d95f02", edgecolor="black", linewidth=0.5)
ax.set_xlabel("mRNA level (log2 TPM)")
ax.set_ylabel("Protein abundance (log2)")
```

### Heatmap

```python
import numpy as np
fig, ax = plt.subplots(figsize=(5, 4))
im = ax.imshow(matrix, aspect="auto", cmap="RdBu_r", vmin=vmin, vmax=vmax)
cb = fig.colorbar(im, ax=ax)
cb.set_label("log2 fold change")
ax.set_xticks(range(len(cols))); ax.set_xticklabels(cols, rotation=45, ha="right")
ax.set_yticks(range(len(rows))); ax.set_yticklabels(rows)
```

### Multi-panel

```python
spec = {
  "panels": [
    {"title": "a", "spec": {panel_a_spec}},
    {"title": "b", "spec": {panel_b_spec}},
  ],
  "nrows": 1, "ncols": 2, "figsize": [8, 3.5], "sharey": True,
}
fig, axes, glyphs = fl.render_multi_panel(spec)
fl.save_figure(fig, "fig2", out_dir="/app/output", dpi=300)
fl.write_glyph_map(glyphs, "/app/output/fig2_glyph_map.json")
```

## Diagram recipe (mechanism / flow / pathway)

Use `fl.render_diagram(spec, out_dir, base_name)`: it writes an editable SVG (text as `<text>`, entities grouped by compartment, arrows with `activation`/`inhibition` markers) and returns a glyph map with one record per entity/relation and its `source`. Raster/PDF previews are then produced by the environment's renderer/browser.

```python
spec = {
    "width": 640, "height": 400, "title": "RTK 信号通路（示意）",
    "entities": [
        {"id": "rtk", "label": "RTK", "x": 40, "y": 150, "compartment": "membrane",
         "source": {"figure": "Fig.3", "panel": "a"}},
        {"id": "ras", "label": "RAS", "x": 180, "y": 150, "source": {"figure": "Fig.3"}},
        {"id": "erk", "label": "ERK", "x": 320, "y": 150, "source": {"figure": "Fig.3"}},
    ],
    "relations": [
        {"from": "rtk", "to": "ras", "kind": "activation", "label": "激活", "source": {"figure": "Fig.3"}},
        {"from": "ras", "to": "erk", "kind": "activation", "label": "磷酸化", "source": {"figure": "Fig.3"}},
    ],
}
svg_path, glyphs = fl.render_diagram(spec, "/app/output", "fig3")
fl.write_glyph_map(glyphs, "/app/output/fig3_glyph_map.json")
```

Hand-written fallback (only if `figurelib` is unavailable):
def svg_rect(x,y,w,h,fill,stroke="#333",text=None,font=14):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}"/>'
    if text is not None:
        s += f'<text x="{x+w/2}" y="{y+h/2}" text-anchor="middle" dominant-baseline="middle" font-size="{font}">{text}</text>'
    return s

def svg_arrow(x1,y1,x2,y2,label=""):
    s = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#333" stroke-width="1.6" marker-end="url(#arrow)"/>'
    if label:
        s += f'<text x="{(x1+x2)/2}" y="{(y1+y2)/2 - 4}" text-anchor="middle" font-size="12">{label}</text>'
    return s
```

Wrap everything in `<svg xmlns=... width=... height=...>` with a `<defs><marker id="arrow">...</marker></defs>`. Group entities by compartment with `<g>`. Record each entity/edge in `glyph_map`. Render PNG via the available renderer/browser; produce PDF via the same pipeline if available, otherwise note the limitation.

## Chinese (CJK) text — must not become boxes

Before plotting any CJK label, discover an installed CJK font and set it:

```python
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
names = ["Noto Sans CJK SC","Source Han Sans SC","Microsoft YaHei","SimHei","SimSun",
         "WenQuanYi Zen Hei","Noto Sans SC","PingFang SC"]
have = {f.name for f in fm.fontManager.ttflist}
cjk = next((n for n in names if n in have), None)
if cjk:
    plt.rcParams["font.sans-serif"] = [cjk, "DejaVu Sans"]
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["axes.unicode_minus"] = False
```

After rendering, verify no missing-glyph boxes appear (re-open the PNG and check, or re-render once with a font the system confirms covers CJK). For SVG, ensure the chosen font name is written so a viewer can substitute it.

## Error handling (when to degrade honestly)

- **missing column / empty value**: fail that glyph with a named `limitation`; do not silently drop points. Plot what exists and state what is missing.
- **magnitude anomaly** (a value 1000× its neighbors): flag it, confirm against source, do not silently rescale the axis.
- **label too long**: rotate / abbreviate with an ellipsis / move legend out; never clip text.
- **missing font**: fall back to an available CJK font; if none, render labels in English and note the limitation.
- **export failure** (no renderer for a format): produce the format you can, state which preview is absent and why.
- **label overlap**: reduce tick density, rotate, or add spacing; record the fix in `changes`.

## Bundled resources

- `scripts/run_case.py` — **driver**: `python run_case.py --spec spec.json --out /app/output --name figure1 --case-id CASE` renders the figure(s), writes the glyph map, runs the real-evidence self-check, and assembles `result.json`. Use it instead of hand-writing matplotlib + JSON.
- `scripts/figurelib.py` — `load_table`, `find_cjk_font`, `apply_style`, `render_data_figure` (bar/line/scatter/box/heatmap + significance), `render_multi_panel`, `render_diagram`, `save_figure`, `validate_figure`, `verify_rendered_outputs`, `run_selfcheck`.
- `schemas/result.schema.md` — the exact `result.json` contract.
- `checklists/verification.md` — the annotation and six-point checklist.
- `references/entity-naming.md` — gene/protein/species/compound naming and italics conventions.
- `templates/style_default.json`, `style_nature.json`, `style_cell.json`, `style_acs.json` — reusable style configurations (default + journal starting points).
- `RUBRIC_MAPPING.md` — which script/rule/check/deliverable covers each scoring point.
- `README.md` — dependencies, provenance, and limits.

## Success definition

Stop only when, for each figure: (a) a reviewer can point at any glyph and trace it to a source cell; (b) labels, units, legend, error bars, significance and n are consistent with the source; (c) the editable source opens and its text is editable; (d) the PDF/PNG preview matches the editable source; (e) `result.json` honestly records status, sources, changes, and uncertainty.

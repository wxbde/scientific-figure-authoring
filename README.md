# scientific-figure-authoring

A Skill that turns source data and materials into publication-ready scientific
figures with a verifiable link from every visual glyph back to the source
field, plus editable sources and rendered previews.

## What it does

1. Reads the actual case inputs (`case.json`, `task.md`, PDF/table/image materials).
2. Extracts entities, relationships, data, and figure constraints into a `figure_spec`.
3. Renders the figure with an explicit data-to-glyph mapping (`glyph_map`).
4. Applies a reusable style configuration (fonts, sizes, colors, layout).
5. Verifies annotations, units, legend, error bars, significance, sample size, and entity spelling.
6. Exports an editable source (SVG, text kept as text) and submission previews (PDF with embedded fonts, high-DPI PNG).
7. Writes a structured `result.json` with status, sources, changes, and uncertainty.

## Files

| path | purpose |
|---|---|
| `SKILL.md` | the instruction set the agent follows |
| `scripts/run_case.py` | one-command driver: spec → figures + glyph map + self-check + result.json |
| `scripts/figurelib.py` | reusable library: load data, render (bar/line/scatter/box/heatmap + significance + multi-panel + diagram), export SVG/PDF/PNG, validate with real evidence |
| `schemas/result.schema.md` | the exact `result.json` contract |
| `checklists/verification.md` | annotation + six-point checklist |
| `references/entity-naming.md` | gene/protein/species/compound naming conventions |
| `templates/style_*.json` | reusable style configs (default + Nature/Cell/ACS starting points) |
| `RUBRIC_MAPPING.md` | rubric point → script/rule → self-check → evidence |

## Dependencies

- Python 3 with **numpy** and **matplotlib** (required; the evaluation
  environment provides `scientific-python`).
- **pandas** is optional and only needed to read `.xlsx`/`.xls`; CSV/TSV/JSON
  use the standard library.
- PDF/PNG previews reuse the environment's renderer/browser tools; SVG is the
  editable vector source.

## Minimal invocation

```python
import sys, json
sys.path.insert(0, "/skills/weekly-skill/scripts")
import figurelib as fl

spec = {
  "figure_type": "bar",
  "data": {"path": "/input/table1.csv"},
  "x": {"column": "group", "label": "Treatment"},
  "y": {"column": "mean", "label": "Cell viability", "unit": "%"},
  "error": {"column": "sd", "kind": "SD"},
  "series": [{"column": "mean", "label": "Cell viability"}],
  "caption": "n = 6 per group; bars are mean; error bars are SD."
}
fig, ax, glyphs = fl.render_data_figure(spec)
paths = fl.save_figure(fig, "figure1", out_dir="/app/output", dpi=300)
fl.write_glyph_map(glyphs, "/app/output/figure1_glyph_map.json")
checks = fl.run_selfcheck(fig, spec, glyphs, "/app/output", "figure1")  # real-evidence checks
```

The output is a bar chart whose every bar records `{file, column, row, value}`,
exported as editable `figure1.svg`, embedded-font `figure1.pdf`, and 300-DPI
`figure1.png`.

## Provenance and limits

- **Provenance**: scripts and templates in this skill are original, written for
  this challenge; no external copyrighted data is bundled. Font names are
  matched at run time against the fonts the environment actually provides.
- **Limits**: statistical method selection and significance *calculation* are
  out of scope (the skill only renders and labels what the analysis supplies).
  Diagram export depends on the environment's renderer for PDF/PNG previews; if
  a renderer is missing, the skill degrades honestly and reports the missing
  preview in `result.json`.

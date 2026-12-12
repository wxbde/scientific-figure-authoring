# Figure verification checklist

Run every applicable item before writing `result.json`. Fix `fail` items;
record `warn` items in `changes` or `limitations`.

## 1. Scientific entities

- [ ] Gene / protein / species / compound names match the source exactly.
- [ ] Genes and species are italicized where the source requires it.
- [ ] No auto-correction changed a name (e.g. `PTEN` never became `Pten`).
- [ ] Abbreviations are defined in the caption or figure.

## 2. Spatial relations

- [ ] Nodes / compartments / panels are arranged as in the source.
- [ ] Arrows point the right way and carry the right label (activation vs inhibition).
- [ ] Multi-panel layouts share axes/scale where intended.

## 3. Data encoding

- [ ] Bar height / point position / color / sector angle / error-bar length equals the source value (re-check at least 3 random glyphs against the raw table).
- [ ] Color scale (heatmap) has a legend with units and a stated range.
- [ ] Error bars use the right kind (SD / SEM / CI) and the source column.

## 4. Legend & annotation

- [ ] Axis label present and includes unit + magnitude (e.g. `10^3` when the source is in thousands).
- [ ] Tick range covers the data and starts near the minimum (no misleading zoom).
- [ ] Legend labels equal the exact source column/series names.
- [ ] Significance marks state the test and threshold (e.g. `Welch t, p < 0.05`).
- [ ] Sample size n stated per group (in caption or axis).
- [ ] No text clipped, overlapping, or turned into boxes (CJK).

## 5. Editable source file

- [ ] SVG has text as `<text>` (not paths) — set `svg.fonttype = "none"`.
- [ ] PPTX/SVG opens in a real editor and text is selectable/editable.
- [ ] Layers/groups are preserved for diagrams.

## 6. Export format

- [ ] PDF has embedded fonts (`pdf.fonttype = 42`) and correct page size.
- [ ] PNG dpi ≥ 300 at target size; color space RGB (CMYK only if the journal demands print).
- [ ] Preview renders match the editable source (same layout, no clipped labels).

## Six checkpoint types (evidence to note in the result)

1. scientific entities — names correct
2. spatial relations — placement correct
3. data encoding — glyphs match source values
4. legend & annotation — labels/units/legend/error/significance/n consistent
5. editable source file — present and editable
6. export format — present, correct size/DPI/color/fonts

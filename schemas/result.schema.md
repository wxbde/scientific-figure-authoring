# `result.json` schema

Write one `result.json` per case under `/app/output/`. All fields are
strings/arrays/objects; keep values concrete and machine-readable. Do not
invent scores or fabricate data.

## Required top-level keys

| key | type | meaning |
|---|---|---|
| `case_id` | string | the case identifier from `/input/case.json` |
| `status` | string | `success` \| `partial` \| `failed` |
| `inputs` | object | what was read (case file, material paths, versions) |
| `figure_spec` | object | the plan: figure type, data columns, encodings, constraints |
| `outputs` | object | produced files (editable, previews, glyph map) |
| `data_mapping` | array | glyph-to-source records (or a path to the glyph_map file) |
| `sources` | array | source files with role and version/hash |
| `verification` | object | checks run and their results |
| `checkpoints` | object | six-checkpoint status derived from the checks |
| `tool_version` | string | version of the rendering library used (for exact re-runs) |
| `changes` | array | edits made and why |
| `uncertainty` | string | what is uncertain and how it could be wrong |
| `limitations` | string | what is missing / not done (empty if none) |

## Field details

### `inputs`

```json
{
  "case": "/input/case.json",
  "task": "/input/task.md",
  "materials": ["/input/fig3.pdf", "/input/table1.csv"],
  "source_versions": {"fig3.pdf": "sha256:...", "table1.csv": "sha256:..."}
}
```

`source_versions` records a hash (sha256) or a declared version for each
material so a reviewer can re-run against the identical source.

### `figure_spec`

For a chart:

```json
{
  "figure_type": "bar",
  "data": {"path": "/input/table1.csv", "sheet": null},
  "x": {"column": "group", "label": "Treatment", "unit": ""},
  "y": {"column": "mean", "label": "Cell viability", "unit": "%"},
  "error": {"column": "sd", "kind": "SD"},
  "series": [{"column": "mean", "label": "Cell viability", "color": "#4477aa"}],
  "caption": "n = 6 per group; bars are mean; error bars are SD."
}
```

For a diagram, `figure_spec` lists `entities`, `relations`, and the
`source` (figure/panel/sentence) of each.

### `outputs`

```json
{
  "editable": [{"path": "figure1.svg", "format": "svg", "text_editable": true}],
  "previews": [
    {"path": "figure1.pdf", "format": "pdf", "fonts_embedded": true, "page_size_in": [4.5, 3.5]},
    {"path": "figure1.png", "format": "png", "dpi": 300, "color": "RGB"}
  ],
  "glyph_map": {"path": "figure1_glyph_map.json", "count": 18}
}
```

### `data_mapping`

One record per glyph (or the full array inlined):

```json
[
  {"glyph_id": "bar_0", "kind": "bar", "series": "Cell viability",
   "source": {"file": "table1.csv", "column": "mean", "row": 0, "value": 87.4},
   "encoding": {"x": "Control", "height": 87.4, "error_length": 3.2, "error_kind": "SD"}}
]
```

### `verification`

```json
{
  "checks": [
    {"name": "y_unit", "status": "pass", "detail": "unit % declared"},
    {"name": "legend_matches_series", "status": "pass", "detail": "legend == series columns"}
  ],
  "summary": "all checks pass"
}
```

### `checkpoints`

The six required checkpoint classes, each derived from the actual checks (so a
`pass` here is backed by a real check, not a claim):

```json
{
  "scientific_entities": "pass",
  "spatial_relations": "pass",
  "data_encoding": "pass",
  "legend_annotation": "pass",
  "editable_source": "pass",
  "export_format": "pass"
}
```

### Reproducibility

`run_case.py` writes the exact spec it consumed to `<name>_spec.json` next to the
figure, and records `tool_version`. A reviewer re-runs the identical figure with:

```bash
python run_case.py --spec figure1_spec.json --out /app/output --name figure1 --case-id CASE
```

### `changes`

Each record says what changed, why, and the source that motivated it:

```json
[{"what": "rotated x labels 45 deg", "why": "long group names overlapped", "source": "table1.csv column group"}]
```

## Honesty rules

- `status` is `partial` whenever any required output or check is missing;
  `limitations` must then name each missing item.
- Never report a check as `pass` you did not actually run.
- Never claim a platform/benchmark score; the platform records scores.

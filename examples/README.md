# Minimal invocation example

> **示例（EXAMPLE）**：以下输入、调用和输出均为本 Skill 的最小演示，
> 用于说明接口与完整流程，**不是**任何正式案例的结果。

## 1. Input (`/input/table1.csv`)

```csv
group,mean,sd
Control,87.4,3.2
Drug A,64.2,4.1
Drug B,71.8,3.9
```

## 2. Invocation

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
fl.save_figure(fig, "figure1", out_dir="/app/output", dpi=300)
fl.write_glyph_map(glyphs, "/app/output/figure1_glyph_map.json")
checks = fl.validate_figure(fig, spec, glyphs)
```

## 3. Illustrative output

- `figure1.svg` — editable vector, text kept as `<text>`.
- `figure1.pdf` — embedded fonts, page size from the style config.
- `figure1.png` — 300 DPI preview.
- `figure1_glyph_map.json` — one record per bar, e.g.:

```json
{"glyph_id": "bar_0", "kind": "bar", "series": "Cell viability",
 "source": {"file": "table1.csv", "column": "mean", "row": 0, "value": 87.4},
 "encoding": {"x": "Control", "height": 87.4, "error_length": 3.2, "error_kind": "SD"}}
```

- Validation: `y_label_present`, `y_unit`, `error_kind_recorded`,
  `glyphs_have_source_value`, `no_null_glyphs`, `legend_matches_series` all `pass`.

# Rubric → implementation → self-check → evidence

This file maps every scoring point in the challenge statement (`task.md`, section 2)
to the concrete script/rule that implements it, the self-check that verifies it,
and the deliverable that proves it. Entries marked **boundary** are scored by the
platform's A/B comparison or the native judge at run time, not by this submission
alone; the Skill provides the evidence those comparisons need.

## 1. 实际效果 (40)

| 评分点 | 负责的脚本/规则 | 自检项 | 产物证据 |
|---|---|---|---|
| 任务完成度 15 — 走通“读源数据→出图→调样式→校验→交付可编辑文件” | `SKILL.md` Workflow Step 0–9；`run_case.py` 一键驱动（spec→图+glyph_map+自检+result.json）；`figurelib.load_table`→`render_data_figure`/`render_multi_panel`/`render_diagram`→`apply_style`→`run_selfcheck` | `run_selfcheck` 全部项 | `figure.svg/pdf/png` + `result.json` |
| 结果正确性 15 — 数值↔图元、刻度/单位量级、误差线、显著性、图例↔系列、实体命名 | `figurelib`：`render_data_figure` 逐图元写 `source.value`；`add_significance` 记录 test/label；`_decorate_axes` 加单位；`find_cjk_font`；`validate_figure` 读回渲染柱高与源值比对 | `glyphs_have_source_value`、`bar_heights_match_source`、`no_null_glyphs`、`y_unit_or_declared`、`error_kind_recorded`、`significance_has_source`、`legend_matches_series`、`no_placeholder_labels` | `*_glyph_map.json`（每图元含 file/column/row/value） |
| 结果完整性 5 — 六类检查点齐备 | `checklists/verification.md`（六类逐项）；`render_diagram` 记录实体/关系；`run_case.py` 在 `result.json.checkpoints` 显式输出六类状态 | `run_selfcheck` + `checkpoints`（六类→对应自检项的 pass/fail） | `result.json.checkpoints`（scientific_entities/spatial_relations/data_encoding/legend_annotation/editable_source/export_format） |
| 结果可核验性 5 — 源数据版本、字段映射、脚本、导出参数、可重跑 | `result.schema.md` 的 `sources`(hash)、`data_mapping`、`outputs`；`save_figure` 固定导出参数；`run_case.py` 保存 `<name>_spec.json` + 记录 `tool_version` | `result.json` 含 `sources`/`data_mapping`/`changes`/`tool_version` | `result.json` + `<name>_spec.json`（一条命令原样复跑）+ `figurelib.py` + `*_glyph_map.json` |

## 2. 使用增益 (25)

| 评分点 | 负责的脚本/规则 | 自检项 | 产物证据 |
|---|---|---|---|
| 质量增益 15 — 科学正确性、标注完整性、可编辑性提升 | **boundary**：平台对基础 Agent 与 Skill Agent 的对照。Skill 通过强制 glyph-map、校验清单、可编辑 SVG（`svg.fonttype='none'`）提升基线 | 对照跑分由平台记录 | 本次提交的 trace + 同一 `figurelib` 在同输入下复跑 |
| 效率增益 5 — 耗时、改图条目、重绘轮次下降 | **boundary**：`run_case.py` 一条命令完成机械步骤；`figurelib` + 样式模板减少手工调参 | — | `run_case.py`、`templates/style_*.json`、`figurelib.py` 复用 |
| 增益可验证性 5 — 同输入/同版本/同导出参数公平对照 | `result.schema.md` 强制记录 `source_versions`(hash) 与导出参数；`save_figure` 参数显式 | `result.json` 含 `sources` 与 `outputs` 参数 | `result.json` 可逐字段复现 |

## 3. 创新增益 (15)

| 评分点 | 负责的脚本/规则 | 自检项 | 产物证据 |
|---|---|---|---|
| 新增能力 5 — 图元↔源双向映射、图例系列对齐、中文回退、可编辑矢量导出、多面板、期刊预设 | `figurelib`：`_glyph` 每图元带 `source`；`legend_matches_series`；`find_cjk_font`；`svg.fonttype='none'`；`render_multi_panel`；`templates/style_*.json` | `glyphs_have_source_value`、`legend_matches_series`、`svg_has_text` | `*_glyph_map.json`、`*.svg`（文本可编辑）、`style_*.json` |
| 方法改进 5 — 数据→图元映射建模、样式规则化、标注校验策略 | `figure_spec`(JSON) 作为唯一作图接口；`style_default.json` 规则化；`run_selfcheck` 程序化校验 | `run_selfcheck` 全部项 | `figure_spec` + `style_default.json` + `checklists/verification.md` |
| 创新证据 5 — 相对已有方案的边界与价值 | `README.md` 的 Provenance and limits；`RUBRIC_MAPPING.md` 本表 | — | 文档 |

## 4. 可靠体验 (10)

| 评分点 | 负责的脚本/规则 | 自检项 | 产物证据 |
|---|---|---|---|
| 调用与易用性 3 — 正确触发、按说明从数据走到成图 | `SKILL.md` Workflow + `examples/README.md` 最小示例 | `examples/README.md` 可复跑 | 示例 |
| 运行稳定性 4 — 不同规模/图型/字体下重复运行稳定 | `figurelib` 支持 bar/line/scatter/box/heatmap + diagram；`find_cjk_font` 动态探测字体；无 pandas 也可读 CSV/TSV/JSON | `run_selfcheck`（含空图/空值探测） | 本地验证：5 图型 + 示意图 + CJK 全通过 |
| 异常处理 3 — 缺列/空值/量级异常/标签过长/字体缺失/导出失败/遮挡 | `SKILL.md` Error handling；`load_table` 缺列报错；`no_null_glyphs` 抓空值；`no_magnitude_anomaly` 抓量级异常（>1000× 中位数）；单系列去图例避免遮挡；字体回退 | `no_null_glyphs`、`no_magnitude_anomaly`、`y_unit_or_declared`、`no_placeholder_labels`、`png_not_blank` | `result.json.limitations` 如实记录 |

## 5. 生态贡献 (10)

| 评分点 | 负责的脚本/规则 | 自检项 | 产物证据 |
|---|---|---|---|
| 文档完整性 3 — 说明/依赖/字体来源/配置/示例/范围限制 | `README.md`（依赖、来源、限制）+ `SKILL.md`（工作流、异常） | — | 文档 |
| 资源可复用性 4 — 脚本/样式模板/校验清单/导出预设可复用 | `figurelib.py`、`style_default.json`、`verification.md`、`result.schema.md` | — | 上述文件均可独立复用 |
| 分享推广价值 3 — 图型案例/样式规范/校验经验 | `examples/README.md` + 五种图型配方 + CJK 字体清单 | — | 文档与配方 |

## 明确边界（不假装覆盖）

- **统计方法选择与显著性计算**不在本 Skill 范围（题面明确由数据分析方向负责）；本 Skill 只负责把分析给出的结果**正确渲染并标注**（test + threshold + 来源）。
- **效率/质量增益的最终数值**由平台对基础 Agent 与 Skill Agent 的对照得出；本 Skill 通过同输入复跑所需的版本/参数记录来**使对照可行**。
- **示意图的 PNG/PDF 预览**依赖评测环境的渲染器/浏览器；若渲染器缺失，`result.json.limitations` 会如实标注缺少哪个预览，SVG 可编辑源始终交付。
- **真实案例输入被组织方隐藏**（仅在评测时注入）；本提交的本地验证使用覆盖三类场景（源数据表→图表、生物机制图、多系列数据图）的高仿样本，不冒充正式案例结果。

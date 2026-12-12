#!/usr/bin/env python3
"""figurelib: source-bound scientific figure helpers.

Intent: keep a hard link between every plotted glyph and the source data
field that produced it, and export both an editable source (SVG, text kept
as text) and submission previews (PDF with embedded fonts, high-DPI PNG).

Dependencies: numpy + matplotlib (required).  pandas is used only when an
.xlsx/.xls file must be read and is imported lazily; CSV/TSV/JSON use the
standard library so the module works without pandas.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402

__version__ = "0.2.0"

# --------------------------------------------------------------------------- #
# Style
# --------------------------------------------------------------------------- #

DEFAULT_STYLE: Dict[str, Any] = {
    "figure": {"dpi": 300, "transparent": False, "width_in": 4.5, "height_in": 3.5},
    "font": {"family": "sans-serif", "size": 10, "cjk": None},
    "axes": {"linewidth": 0.8, "spines": ["top", "right"], "grid": False},
    "lines": {"linewidth": 1.2, "markersize": 4},
    "color": {"palette": ["#4477aa", "#ee6677", "#228833", "#ccbb44", "#66ccee", "#aa3377"]},
    "legend": {"loc": "best", "frameon": False},
    "save": {"svg_fonttype": "none", "pdf_fonttype": 42},
}

_CJK_CANDIDATES = [
    "Noto Sans CJK SC", "Source Han Sans SC", "Source Han Sans CN",
    "Microsoft YaHei", "SimHei", "SimSun", "WenQuanYi Zen Hei",
    "Noto Sans SC", "PingFang SC", "AR PL UMing CN",
]


def find_cjk_font() -> Optional[str]:
    """Return the name of an installed CJK font, or None."""
    available = {f.name for f in fm.fontManager.ttflist}
    for name in _CJK_CANDIDATES:
        if name in available:
            return name
    return None


def apply_style(style: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Merge `style` over the defaults, set matplotlib rcParams, return merged."""
    merged = _deep_merge(DEFAULT_STYLE, style or {})
    f = merged["font"]
    family = f.get("family", "sans-serif")
    size = float(f.get("size", 10))
    cjk = f.get("cjk") or find_cjk_font()
    plt.rcParams["font.family"] = family
    if family == "sans-serif":
        sans = [cjk, "DejaVu Sans"] if cjk else ["DejaVu Sans"]
        plt.rcParams["font.sans-serif"] = sans
    plt.rcParams["font.size"] = size
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["axes.linewidth"] = float(merged["axes"].get("linewidth", 0.8))
    plt.rcParams["lines.linewidth"] = float(merged["lines"].get("linewidth", 1.2))
    plt.rcParams["lines.markersize"] = float(merged["lines"].get("markersize", 4))
    plt.rcParams["svg.fonttype"] = merged["save"].get("svg_fonttype", "none")
    plt.rcParams["pdf.fonttype"] = int(merged["save"].get("pdf_fonttype", 42))
    return merged


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = value
    return out


# --------------------------------------------------------------------------- #
# Data loading
# --------------------------------------------------------------------------- #

def load_table(path: str, sheet: Optional[str] = None) -> Dict[str, Any]:
    """Read a table into {columns, rows, path}. rows are dicts keyed by header.

    CSV/TSV use the stdlib csv module.  JSON must be a list of objects or
    {"columns": [...], "rows": [[...]]}.  Excel requires pandas (lazy import).
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"table not found: {path}")
    lower = path.lower()
    if lower.endswith((".xlsx", ".xls", ".xlsm")):
        try:
            import pandas as pd  # type: ignore
        except ImportError as exc:
            raise RuntimeError("pandas is required to read Excel files; install it or convert to CSV") from exc
        frame = pd.read_excel(path, sheet_name=sheet)
        rows = frame.where(pd.notnull(frame), None).to_dict(orient="records")
        return {"path": path, "columns": [str(c) for c in frame.columns], "rows": rows}

    if lower.endswith(".json"):
        data = json.load(open(path, encoding="utf-8"))
        if isinstance(data, dict) and "columns" in data and "rows" in data:
            columns = [str(c) for c in data["columns"]]
            rows = [dict(zip(columns, r)) for r in data["rows"]]
        elif isinstance(data, list):
            columns = _ordered_keys(data)
            rows = [{k: d.get(k) for k in columns} for d in data]
        else:
            raise ValueError("JSON table must be a list of objects or {columns, rows}")
        return {"path": path, "columns": columns, "rows": rows}

    # CSV / TSV
    delimiter = "\t" if lower.endswith((".tsv", ".tab")) else ","
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        columns = [c for c in (reader.fieldnames or [])]
        rows = [{k: _coerce(v) for k, v in row.items()} for row in reader]
    return {"path": path, "columns": columns, "rows": rows}


def _ordered_keys(records: List[dict]) -> List[str]:
    keys: List[str] = []
    for rec in records:
        for k in rec.keys():
            if k not in keys:
                keys.append(k)
    return keys


def _coerce(value: Optional[str]) -> Any:
    if value is None:
        return None
    text = value.strip()
    if text == "":
        return None
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        return value


# --------------------------------------------------------------------------- #
# Glyph map
# --------------------------------------------------------------------------- #

def _glyph(kind: str, series: str, source: Dict[str, Any], encoding: Dict[str, Any]) -> Dict[str, Any]:
    return {"glyph_id": f"{kind}_{len(_GLYPHS)}", "kind": kind, "series": series,
            "source": source, "encoding": encoding}


_GLYPHS: List[Dict[str, Any]] = []


def _reset_glyphs() -> None:
    _GLYPHS.clear()


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #

def render_data_figure(spec: Dict[str, Any], ax=None, reset: bool = True) -> tuple:
    """Render one figure from a `spec`; return (fig, ax, glyphs).

    spec keys:
      figure_type: bar | line | scatter | box | heatmap
      data: {path, sheet?}
      x / y / error: {column, label, unit}
      series: [{column, label, color?}]        (bar/line/scatter use it)
      style: optional style overrides

    Pass an existing `ax` with reset=False to compose a multi-panel figure;
    the caller runs fig.tight_layout() once after all panels.
    """
    if reset:
        _reset_glyphs()
    style = apply_style(spec.get("style"))
    table = load_table(spec["data"]["path"], spec["data"].get("sheet"))
    ftype = (spec.get("figure_type") or "bar").lower()
    created = ax is None
    if created:
        figsize = (float(style["figure"].get("width_in", 4.5)),
                   float(style["figure"].get("height_in", 3.5)))
        fig, ax = plt.subplots(figsize=figsize)
    else:
        fig = ax.figure

    xcol = spec.get("x", {}).get("column")
    ycol = spec.get("y", {}).get("column")
    series = spec.get("series") or [{"column": ycol, "label": (spec.get("y") or {}).get("label", ycol)}]

    if ftype == "bar":
        _render_bar(ax, table, xcol, ycol, spec.get("error"), series, style)
    elif ftype == "line":
        _render_line(ax, table, xcol, ycol, series, style)
    elif ftype == "scatter":
        _render_scatter(ax, table, xcol, ycol, series, style)
    elif ftype == "box":
        _render_box(ax, table, xcol, ycol, style)
    elif ftype == "heatmap":
        _render_heatmap(ax, table, spec, style)
    else:
        raise ValueError(f"unsupported figure_type: {ftype}")

    _decorate_axes(ax, spec, style)
    _GLYPHS.extend(add_significance(ax, spec))
    if created:
        fig.tight_layout()
    return fig, ax, list(_GLYPHS)


def render_multi_panel(spec: Dict[str, Any]) -> tuple:
    """Render several chart panels on one figure; return (fig, axes, glyphs).

    spec = {"panels": [{"spec": {...}, "title": "a"}, ...],
            "nrows": 1, "ncols": 2, "figsize": [10, 4], "sharex": false, "sharey": false}
    """
    _reset_glyphs()
    panels = spec.get("panels") or []
    nrows = int(spec.get("nrows", 1))
    ncols = int(spec.get("ncols", max(1, len(panels))))
    figsize = spec.get("figsize") or [ncols * 4.5, nrows * 3.5]
    fig, axes = plt.subplots(nrows, ncols, figsize=figsize,
                             sharex=bool(spec.get("sharex")),
                             sharey=bool(spec.get("sharey")))
    axes_arr = np.atleast_1d(axes).ravel()
    for i, panel in enumerate(panels):
        sub = panel.get("spec") or panel
        ax = axes_arr[i]
        render_data_figure(sub, ax=ax, reset=False)
        if panel.get("title"):
            ax.set_title(panel["title"])
    for j in range(len(panels), len(axes_arr)):
        axes_arr[j].set_visible(False)
    fig.tight_layout()
    return fig, axes, list(_GLYPHS)


def add_significance(ax, spec: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Draw significance brackets between categorical groups and record them.

    spec.significance = [{between: [labelA, labelB], label: "p<0.05",
                          test: "Welch t", y: optional height, source: optional provenance}]
    """
    sigs = spec.get("significance") or []
    added: List[Dict[str, Any]] = []
    if not sigs:
        return added
    label2x = {}
    for t in ax.get_xticklabels():
        pos = t.get_position()
        label2x[t.get_text()] = pos[0]
    lo, top = ax.get_ylim()
    span = top - lo
    for si, s in enumerate(sigs):
        a, b = s.get("between", [None, None])
        if a not in label2x or b not in label2x:
            continue
        x1, x2 = label2x[a], label2x[b]
        y = float(s.get("y", top * 0.95 - span * 0.04 * si))
        h = span * 0.02
        ax.plot([x1, x1, x2, x2], [y, y + h, y + h, y], color="black", lw=0.8)
        ax.text((x1 + x2) / 2, y + h, s.get("label", ""), ha="center", va="bottom", fontsize=9)
        added.append({"glyph_id": f"significance_{si}", "kind": "significance",
                      "series": f"{a} vs {b}",
                      "source": s.get("source", {}),
                      "encoding": {"between": [a, b], "label": s.get("label"), "test": s.get("test")}})
    return added


def _rows(table: Dict[str, Any]) -> List[Dict[str, Any]]:
    return table["rows"]


def _render_bar(ax, table, xcol, ycol, error, series, style):
    rows = _rows(table)
    palette = style["color"]["palette"]
    n = len(rows)
    width = 0.8 / max(1, len(series))
    offsets = np.linspace(-0.4 + width / 2, 0.4 - width / 2, len(series)) if len(series) > 1 else [0.0]
    xlabels = [str(r.get(xcol)) for r in rows]
    xpos = np.arange(n)
    for si, ser in enumerate(series):
        col = ser["column"]
        label = ser.get("label", col)
        color = ser.get("color") or palette[si % len(palette)]
        vals = [_num(r.get(col)) for r in rows]
        errs = None
        if error and error.get("column"):
            errs = [_num(r.get(error["column"])) for r in rows]
        ax.bar(xpos + offsets[si], vals, yerr=errs, width=width, capsize=3,
               label=label, color=color, edgecolor="black", linewidth=0.7)
        for ri, (r, v) in enumerate(zip(rows, vals)):
            _GLYPHS.append(_glyph("bar", label,
                                  {"file": table["path"], "column": col, "row": ri, "value": v},
                                  {"x": xlabels[ri], "height": v,
                                   "error_length": errs[ri] if errs else None,
                                   "error_kind": (error or {}).get("kind")}))
    ax.set_xticks(xpos)
    ax.set_xticklabels(xlabels)


def _render_line(ax, table, xcol, ycol, series, style):
    rows = _rows(table)
    palette = style["color"]["palette"]
    for si, ser in enumerate(series):
        col = ser["column"]
        label = ser.get("label", col)
        color = ser.get("color") or palette[si % len(palette)]
        xs = [_num(r.get(xcol)) for r in rows]
        ys = [_num(r.get(col)) for r in rows]
        ax.plot(xs, ys, marker="o", label=label, color=color)
        for ri, (x, y) in enumerate(zip(xs, ys)):
            _GLYPHS.append(_glyph("linepoint", label,
                                  {"file": table["path"], "column": col, "row": ri, "value": y},
                                  {"x": x, "y": y}))


def _render_scatter(ax, table, xcol, ycol, series, style):
    rows = _rows(table)
    palette = style["color"]["palette"]
    for si, ser in enumerate(series):
        col = ser["column"]
        label = ser.get("label", col)
        color = ser.get("color") or palette[si % len(palette)]
        xs = [_num(r.get(xcol)) for r in rows]
        ys = [_num(r.get(col)) for r in rows]
        ax.scatter(xs, ys, s=18, label=label, color=color, edgecolor="black", linewidth=0.5)
        for ri, (x, y) in enumerate(zip(xs, ys)):
            _GLYPHS.append(_glyph("point", label,
                                  {"file": table["path"], "column": col, "row": ri, "value": y},
                                  {"x": x, "y": y}))


def _render_box(ax, table, xcol, ycol, style):
    rows = _rows(table)
    groups = []
    for r in rows:
        key = str(r.get(xcol))
        if key not in [g[0] for g in groups]:
            groups.append([key, []])
        groups[[g[0] for g in groups].index(key)][1].append(_num(r.get(ycol)))
    palette = style["color"]["palette"]
    for gi, (key, vals) in enumerate(groups):
        bp = ax.boxplot(vals, positions=[gi], widths=0.6, patch_artist=True)
        color = palette[gi % len(palette)]
        for patch in bp["boxes"]:
            patch.set_facecolor(color)
        _GLYPHS.append(_glyph("box", str(key),
                              {"file": table["path"], "column": ycol, "group": key, "n": len(vals)},
                              {"values": vals}))
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels([g[0] for g in groups])


def _render_heatmap(ax, table, spec, style):
    rows = _rows(table)
    cols = spec.get("columns") or table["columns"]
    rowlabels = spec.get("row_labels", {}).get("column")
    if rowlabels:
        row_ids = [str(r.get(rowlabels)) for r in rows]
    else:
        row_ids = [str(i) for i in range(len(rows))]
    mat = [[_num(r.get(c)) for c in cols] for r in rows]
    vmin = spec.get("vmin"); vmax = spec.get("vmax")
    if vmin is None:
        flat = [x for row in mat for x in row if x is not None]
        vmin, vmax = (min(flat), max(flat)) if flat else (0, 1)
    cmap = spec.get("cmap", "RdBu_r")
    im = ax.imshow(mat, aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax)
    cb = ax.figure.colorbar(im, ax=ax)
    cb.set_label(spec.get("colorbar_label", ""))
    ax.set_xticks(range(len(cols))); ax.set_xticklabels(cols, rotation=45, ha="right")
    ax.set_yticks(range(len(row_ids))); ax.set_yticklabels(row_ids)
    for ri, row in enumerate(rows):
        for ci, c in enumerate(cols):
            _GLYPHS.append(_glyph("cell", str(c),
                                  {"file": table["path"], "column": c, "row": ri, "value": row.get(c)},
                                  {"x": ci, "y": ri, "color": mat[ri][ci]}))


def _num(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


def _decorate_axes(ax, spec, style):
    x = spec.get("x") or {}
    y = spec.get("y") or {}
    xlabel = _label_with_unit(x.get("label"), x.get("unit"))
    ylabel = _label_with_unit(y.get("label"), y.get("unit"))
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    ax.set_title(spec.get("title", ""))
    for spine in style["axes"].get("spines", []):
        ax.spines[spine].set_visible(False)
    if style["axes"].get("grid"):
        ax.grid(True, linestyle=":", linewidth=0.5, alpha=0.6)
    handles, labels = ax.get_legend_handles_labels()
    n_series = len(spec.get("series") or [])
    # A single series is already identified by the axis label; drawing a legend
    # only risks overlapping the data.  Keep it when there are >=2 series or
    # the caller explicitly asks for one.
    if handles and (n_series > 1 or spec.get("show_legend")):
        ax.legend(loc=style["legend"].get("loc", "best"), frameon=style["legend"].get("frameon", False))


def _label_with_unit(label: Optional[str], unit: Optional[str]) -> str:
    if not label:
        return ""
    if unit:
        return f"{label} ({unit})"
    return str(label)


# --------------------------------------------------------------------------- #
# Export
# --------------------------------------------------------------------------- #

def save_figure(fig, base_name: str, out_dir: str, dpi: int = 300,
                transparent: Optional[bool] = None, formats: Sequence[str] = ("svg", "pdf", "png")) -> List[str]:
    """Save editable SVG + embedded-font PDF + high-DPI PNG; return written paths."""
    os.makedirs(out_dir, exist_ok=True)
    written: List[str] = []
    if transparent is None:
        transparent = bool(DEFAULT_STYLE["figure"]["transparent"])
    for fmt in formats:
        path = os.path.join(out_dir, f"{base_name}.{fmt}")
        kwargs = {"format": fmt}
        if fmt == "png":
            kwargs["dpi"] = int(dpi)
        if fmt in ("svg", "pdf"):
            kwargs["transparent"] = bool(transparent)
        fig.savefig(path, bbox_inches="tight", **kwargs)
        written.append(path)
    plt.close(fig)
    return written


def write_glyph_map(glyphs: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"count": len(glyphs), "glyphs": glyphs}, handle, ensure_ascii=False, indent=2)


def render_diagram(spec: Dict[str, Any], out_dir: str, base_name: str) -> tuple:
    """Render a mechanism/flow/pathway diagram as a semantic, editable SVG.

    spec keys:
      width, height, title (optional),
      entities: [{id, label, x, y, w?, h?, fill?, compartment?, source?}],
      relations: [{from, to, kind: activation|inhibition|binding|flow, label?, source?}]

    Text stays as <text> (editable). Entities are grouped by compartment and
    each entity/relation is recorded in the returned glyph map. Returns
    (svg_path, glyphs). Raster/PDF previews are produced separately by the
    environment's renderer/browser (see SKILL.md).
    """
    w = float(spec.get("width", 640))
    h = float(spec.get("height", 480))
    ents = {e["id"]: e for e in spec.get("entities", [])}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
             f'viewBox="0 0 {w} {h}" font-family="Arial, sans-serif">']
    parts.append('<defs>'
                 '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                 'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#333"/></marker>'
                 '<marker id="tbar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
                 'orient="auto-start-reverse"><path d="M0,1 L8,1 L8,9 L0,9 z" fill="#333"/></marker>'
                 '</defs>')
    parts.append(f'<rect x="0" y="0" width="{w}" height="{h}" fill="white"/>')
    glyphs: List[Dict[str, Any]] = []

    comps: Dict[str, List[Dict[str, Any]]] = {}
    for e in spec.get("entities", []):
        comps.setdefault(e.get("compartment", ""), []).append(e)

    for comp, es in comps.items():
        if comp:
            parts.append(f'<g id="compartment-{comp}" stroke="#999" stroke-dasharray="4,4" fill="none">'
                         f'<rect x="10" y="10" width="{w - 20}" height="{h - 20}" rx="10"/></g>')
        parts.append(f'<g id="entities-{comp or "default"}">')
        for e in es:
            x, y = float(e["x"]), float(e["y"])
            ew, eh = float(e.get("w", 120)), float(e.get("h", 44))
            fill = e.get("fill", "#eef")
            parts.append(f'<rect x="{x}" y="{y}" width="{ew}" height="{eh}" rx="6" '
                         f'fill="{fill}" stroke="#333" stroke-width="1.2"/>')
            parts.append(f'<text x="{x + ew / 2}" y="{y + eh / 2}" text-anchor="middle" '
                         f'dominant-baseline="middle" font-size="13">{e["label"]}</text>')
            glyphs.append({"glyph_id": f"entity_{e['id']}", "kind": "entity", "series": e["id"],
                           "source": e.get("source", {}),
                           "encoding": {"label": e["label"], "x": x, "y": y, "w": ew, "h": eh,
                                        "compartment": comp}})
        parts.append('</g>')

    parts.append('<g id="relations">')
    for ri, r in enumerate(spec.get("relations", [])):
        a = ents.get(r["from"]); b = ents.get(r["to"])
        if not a or not b:
            continue
        x1 = float(a["x"]) + float(a.get("w", 120)) / 2
        y1 = float(a["y"]) + float(a.get("h", 44)) / 2
        x2 = float(b["x"]) + float(b.get("w", 120)) / 2
        y2 = float(b["y"]) + float(b.get("h", 44)) / 2
        marker = 'url(#tbar)' if r.get("kind") in ("inhibition", "blocks") else 'url(#arrow)'
        parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#333" '
                     f'stroke-width="1.6" marker-end="{marker}"/>')
        if r.get("label"):
            parts.append(f'<text x="{(x1 + x2) / 2}" y="{(y1 + y2) / 2 - 5}" '
                         f'text-anchor="middle" font-size="11">{r["label"]}</text>')
        glyphs.append({"glyph_id": f"relation_{ri}", "kind": "relation",
                       "series": f'{r["from"]}->{r["to"]}',
                       "source": r.get("source", {}),
                       "encoding": {"from": r["from"], "to": r["to"], "kind": r.get("kind"),
                                    "label": r.get("label")}})
    parts.append('</g>')

    if spec.get("title"):
        parts.append(f'<text x="{w / 2}" y="24" text-anchor="middle" font-size="15" '
                     f'font-weight="bold">{spec["title"]}</text>')
    parts.append('</svg>')

    os.makedirs(out_dir, exist_ok=True)
    svg_path = os.path.join(out_dir, f"{base_name}.svg")
    with open(svg_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))
    return svg_path, glyphs


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #

PLACEHOLDER_TOKENS = ("TODO", "PLACEHOLDER", "TBD", "XXX", "Lorem", "lorem", "{", "}")
DATA_KINDS = {"bar", "point", "linepoint", "cell", "box"}


def _collect_texts(fig, spec: Dict[str, Any]) -> List[str]:
    """Collect every human-visible text in the figure and spec for placeholder checks."""
    texts: List[str] = []
    for ax in fig.axes:
        if ax.get_xlabel():
            texts.append(str(ax.get_xlabel()))
        if ax.get_ylabel():
            texts.append(str(ax.get_ylabel()))
        if ax.get_title():
            texts.append(str(ax.get_title()))
        texts += [str(t.get_text()) for t in ax.get_xticklabels() + ax.get_yticklabels()]
        leg = ax.get_legend()
        if leg is not None:
            texts += [str(t.get_text()) for t in leg.get_texts()]
    texts.append(str(spec.get("title") or ""))
    texts.append(str(spec.get("caption") or ""))
    for s in spec.get("series") or []:
        texts.append(str(s.get("label") or ""))
    return [t for t in texts if t.strip()]


def _visual_element_count(ax) -> int:
    n = 0
    n += len(getattr(ax, "patches", None) or [])
    n += len(getattr(ax, "lines", None) or [])
    n += len(getattr(ax, "collections", None) or [])
    n += len(getattr(ax, "images", None) or [])
    return n


def validate_figure(fig, spec: Dict[str, Any], glyphs: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Checks that fail on a blank/placeholder figure, not only on missing config.

    Real-evidence checks: axes present, visual elements > 0, no placeholder tokens,
    glyphs carry source values, legend equals series. Return [{name, status, detail}].
    """
    checks: List[Dict[str, str]] = []
    x = spec.get("x") or {}
    y = spec.get("y") or {}

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "status": "pass" if ok else "fail", "detail": detail})

    # rendered-content checks (fail on an empty figure)
    if not fig.axes:
        check("axes_present", False, "figure has no axes")
        return checks
    check("axes_present", True, f"{len(fig.axes)} axes")
    vcount = sum(_visual_element_count(ax) for ax in fig.axes)
    check("visual_elements_present", vcount > 0, f"{vcount} visual elements (bars/lines/points/images)")

    # placeholder checks
    bad = [t for t in _collect_texts(fig, spec) if any(tok in t for tok in PLACEHOLDER_TOKENS)]
    check("no_placeholder_labels", not bad, f"placeholder tokens in: {bad or 'none'}")

    # data glyphs must carry a numeric source value; annotation glyphs (significance)
    # carry a reference instead and are checked separately. Applies to single and
    # multi-panel figures alike.
    data_glyphs = [g for g in glyphs if g.get("kind") in DATA_KINDS]
    non_nan = [g for g in data_glyphs if isinstance(g.get("source", {}).get("value"), (int, float))]
    check("glyphs_have_source_value", len(non_nan) > 0, f"{len(non_nan)} data glyphs carry a source value")
    n_missing = sum(1 for g in data_glyphs if g.get("source", {}).get("value") is None)
    check("no_null_glyphs", n_missing == 0, f"{n_missing} data glyphs have a null source value")
    sig_glyphs = [g for g in glyphs if g.get("kind") == "significance"]
    if sig_glyphs:
        n_sig_src = sum(1 for g in sig_glyphs if g.get("source"))
        check("significance_has_source", n_sig_src == len(sig_glyphs),
              f"{n_sig_src}/{len(sig_glyphs)} significance marks carry a source")

    # bidirectional mapping: rendered bar heights must equal the recorded source values
    bar_glyphs = [g for g in glyphs if g.get("kind") == "bar"]
    if bar_glyphs:
        patches = [p for ax in fig.axes for p in ax.patches if hasattr(p, "get_height")]
        heights = sorted(round(float(p.get_height()), 6) for p in patches)
        src_vals = sorted(round(float(g["source"]["value"]), 6) for g in bar_glyphs
                          if isinstance(g.get("source", {}).get("value"), (int, float)))
        ok = (len(heights) == len(src_vals)
              and all(abs(a - b) <= 1e-4 for a, b in zip(heights, src_vals)))
        check("bar_heights_match_source", ok,
              f"rendered {len(heights)} bar heights vs {len(src_vals)} source values: "
              f"{'MATCH' if ok else 'MISMATCH'}")

    # magnitude anomaly heuristic: a value >1000x the median of the rest is a red flag
    mags = [abs(float(g["source"]["value"])) for g in glyphs
            if g.get("kind") in DATA_KINDS and isinstance(g.get("source", {}).get("value"), (int, float))]
    mags = [m for m in mags if m > 0]
    if len(mags) >= 3:
        med = sorted(mags)[len(mags) // 2]
        if med > 0:
            outliers = sorted(m for m in mags if m > 1000 * med)
            check("no_magnitude_anomaly", not outliers,
                  f"values >1000x median ({med:.3g}): {outliers or 'none'}")

    # per-axes annotation checks (single-panel vs multi-panel)
    panels = spec.get("panels")
    if panels:
        for i, p in enumerate(panels):
            sub = p.get("spec") or p
            yy = sub.get("y") or {}
            if yy.get("unit"):
                check(f"panel_{i}_y_unit_or_declared", True, f"panel {i} y unit: {yy.get('unit')}")
            elif yy.get("dimensionless"):
                check(f"panel_{i}_y_unit_or_declared", True, f"panel {i} y dimensionless")
            else:
                check(f"panel_{i}_y_unit_or_declared", False, f"panel {i} y unit missing")
    else:
        ax = fig.axes[0]
        has_label = bool(ax.get_ylabel())
        check("y_label_present", has_label, "y axis label present" if has_label else "missing y label")
        if y.get("unit"):
            check("y_unit_or_declared", True, f"y unit: {y.get('unit')}")
        elif y.get("dimensionless"):
            check("y_unit_or_declared", True, "y dimensionless (explicitly declared)")
        else:
            check("y_unit_or_declared", False, "y unit missing (empty; confirm dimensionless vs omitted)")
        if spec.get("error"):
            err_kind = (spec.get("error") or {}).get("kind")
            check("error_kind_recorded", bool(err_kind),
                  f"error kind: {err_kind or 'MISSING (error column declared but kind not stated)'}")
        series_labels = [s.get("label", s.get("column")) for s in (spec.get("series") or [])]
        legend_labels = [t.get_text() for t in ax.get_legend().get_texts()] if ax.get_legend() else []
        if not legend_labels and len(series_labels) <= 1 and not spec.get("show_legend"):
            check("legend_matches_series", True, "legend intentionally omitted for a single series")
        else:
            check("legend_matches_series", set(legend_labels) == set(series_labels),
                  f"legend={legend_labels} vs series={series_labels}")
    return checks


def verify_rendered_outputs(out_dir: str, base_name: str) -> List[Dict[str, str]]:
    """Open the produced files and check real evidence, not just their existence.

    PNG must not be blank; SVG must contain text + shapes; PDF must be non-trivial.
    Fails when a file is missing or empty.
    """
    checks: List[Dict[str, str]] = []

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "status": "pass" if ok else "fail", "detail": detail})

    png_path = os.path.join(out_dir, f"{base_name}.png")
    if not os.path.exists(png_path):
        check("png_exists", False, "missing PNG preview")
    else:
        arr = plt.imread(png_path)
        rgb = arr[..., :3] if arr.ndim == 3 else arr[..., None]
        nonwhite = float((rgb < 0.95).any(axis=-1).mean()) if arr.ndim == 3 else float((arr < 0.95).mean())
        std = float(rgb.std())
        check("png_not_blank", nonwhite > 0.005, f"non-white pixel fraction {nonwhite:.4f}")
        check("png_has_variation", std > 0.01, f"pixel std {std:.4f}")

    svg_path = os.path.join(out_dir, f"{base_name}.svg")
    if not os.path.exists(svg_path):
        check("svg_exists", False, "missing SVG editable source")
    else:
        raw = open(svg_path, encoding="utf-8").read()
        ntext = raw.count("<text")
        nshape = sum(raw.count(t) for t in ("<rect", "<path", "<circle", "<line", "<polygon", "<ellipse"))
        check("svg_has_text", ntext > 0, f"{ntext} <text> elements")
        check("svg_has_shapes", nshape > 0, f"{nshape} shape elements")

    pdf_path = os.path.join(out_dir, f"{base_name}.pdf")
    if not os.path.exists(pdf_path):
        check("pdf_exists", False, "missing PDF export")
    else:
        sz = os.path.getsize(pdf_path)
        check("pdf_non_trivial", sz > 500, f"PDF size {sz} bytes")

    return checks


def run_selfcheck(fig, spec, glyphs, out_dir: str, base_name: str) -> List[Dict[str, str]]:
    """Unified self-check: in-memory figure checks + opened-file checks."""
    checks = validate_figure(fig, spec, glyphs)
    checks += verify_rendered_outputs(out_dir, base_name)
    return checks


def write_result(result: Dict[str, Any], path: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)

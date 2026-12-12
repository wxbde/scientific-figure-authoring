#!/usr/bin/env python3
"""run_case.py — turn one figure spec into verified figure(s) + result.json.

One command does the mechanical half of the workflow, so the agent spends its
requests on understanding the source (which only it can do), not on re-writing
plot/export/self-check code:

    python run_case.py --spec spec.json --out /app/output --name figure1 --case-id CASE

The spec follows SKILL.md. Charts: figure_type + data + x/y/error/series +
significance. Diagrams: entities + relations.  Produces:
  <name>.svg/.pdf/.png, <name>_glyph_map.json, result.json

result.json contains case_id, status, inputs, figure_spec, outputs, data_mapping,
sources, verification, changes, uncertainty, limitations — the fields required by
the runtime contract, assembled from the spec and the real self-check results.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figurelib as fl  # noqa: E402


def _collect_files(out_dir: str, name: str, glyphs: list) -> dict:
    outputs = {"editable": [], "previews": [], "glyph_map": {"path": f"{name}_glyph_map.json", "count": len(glyphs)}}
    for fname, role in (("svg", "editable"), ("pdf", "previews"), ("png", "previews")):
        p = os.path.join(out_dir, f"{name}.{fname}")
        if os.path.exists(p):
            outputs[role].append({"path": f"{name}.{fname}", "format": fname})
    return outputs


def render_one(spec: dict, out_dir: str, name: str) -> tuple:
    """Render one spec; return (glyphs, checks, warnings)."""
    warnings: list = []
    if "entities" in spec:  # diagram path
        svg_path, glyphs = fl.render_diagram(spec, out_dir, name)
        fl.write_glyph_map(glyphs, os.path.join(out_dir, f"{name}_glyph_map.json"))
        checks = fl.verify_rendered_outputs(out_dir, name)
        if not any(c["name"] == "pdf_exists" and c["status"] == "pass" for c in checks):
            warnings.append("diagram PDF/PNG preview requires the environment renderer/browser; editable SVG delivered")
    else:  # chart path
        fig, ax, glyphs = fl.render_data_figure(spec)
        fl.save_figure(fig, name, out_dir=out_dir, dpi=int(spec.get("dpi", 300)))
        fl.write_glyph_map(glyphs, os.path.join(out_dir, f"{name}_glyph_map.json"))
        checks = fl.run_selfcheck(fig, spec, glyphs, out_dir, name)
    return glyphs, checks, warnings


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True, help="path to the figure spec JSON")
    ap.add_argument("--out", required=True, help="output directory")
    ap.add_argument("--name", default="figure", help="base name for the figure files")
    ap.add_argument("--case-id", default=None, help="case id override (else spec.case_id)")
    args = ap.parse_args()

    spec = json.load(open(args.spec, encoding="utf-8"))
    case_id = args.case_id or spec.get("case_id") or "unknown"
    os.makedirs(args.out, exist_ok=True)

    status = "success"
    limitations: list = list(spec.get("limitations") or [])
    all_glyphs: list = []
    all_checks: list = []

    try:
        figures = spec.get("figures") or [{"name": args.name, "spec": spec}]
        for item in figures:
            sub = item.get("spec") or item
            nm = item.get("name", args.name)
            glyphs, checks, warnings = render_one(sub, args.out, nm)
            all_glyphs.extend(glyphs)
            all_checks.extend(checks)
            limitations.extend(warnings)
    except Exception as exc:  # noqa: BLE001 — report honestly, never crash silently
        status = "failed"
        limitations.append(f"{type(exc).__name__}: {exc}")
        all_checks.append({"name": "run", "status": "fail", "detail": str(exc)})

    fails = [c for c in all_checks if c.get("status") == "fail"]
    if fails and status == "success":
        status = "partial"
    if fails:
        limitations.append("selfcheck fails: " + ", ".join(c["name"] for c in fails))

    result = {
        "case_id": case_id,
        "status": status,
        "inputs": spec.get("inputs", {}),
        "figure_spec": spec,
        "outputs": _collect_files(args.out, args.name, all_glyphs),
        "data_mapping": all_glyphs,
        "sources": spec.get("sources", []),
        "verification": {
            "checks": all_checks,
            "summary": f"{len(all_checks) - len(fails)}/{len(all_checks)} pass",
        },
        "changes": spec.get("changes", []),
        "uncertainty": spec.get("uncertainty", ""),
        "limitations": limitations,
    }
    fl.write_result(result, os.path.join(args.out, "result.json"))
    print(json.dumps({"status": status, "case_id": case_id, "outputs": result["outputs"],
                      "verification": result["verification"]["summary"],
                      "fails": [c["name"] for c in fails]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

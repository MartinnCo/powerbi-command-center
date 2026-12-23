"""
Layout and field checker for the report plan and for PBIR report folders.

Usage:
  python scripts/check_layout.py docs/report-plan.json
  python scripts/check_layout.py powerbi/CommandCenter.Report

Checks:
  - every JSON file parses; PBIR folder names match the "name" property
  - every visual sits inside the canvas
  - no two visuals overlap (except background layers whose id ends in "_bg"); neighbouring visuals keep a gap of at least --gap px (default 16)
  - every column reference Table[column] exists in the CSV headers in ./data
  - lists every measure referenced, so it can be compared with the model (via MCP)
Exits with code 1 on any error.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("target", type=Path)
ap.add_argument("--gap", type=int, default=16)
ap.add_argument("--data", type=Path, default=ROOT / "data")
args = ap.parse_args()

errors: list[str] = []
warnings: list[str] = []
measures: set[str] = set()

# ---- model columns from CSV headers -------------------------------------------------
columns: dict[str, set[str]] = {}
for p in args.data.glob("*.csv"):
    with p.open(encoding="utf-8-sig") as fh:
        columns[p.stem] = set(next(csv.reader(fh)))


def check_field(ref: str, where: str) -> None:
    m = re.fullmatch(r"(\w+)\[(.+)\]", ref)
    if not m:
        errors.append(f"{where}: unreadable field reference '{ref}'")
        return
    table, field = m.groups()
    if table == "_Measures":
        measures.add(field)
    elif table not in columns:
        errors.append(f"{where}: table '{table}' not found in {args.data}")
    elif field not in columns[table]:
        errors.append(f"{where}: column '{table}[{field}]' not found")


# ---- load pages ----------------------------------------------------------------------
pages: list[dict] = []  # {name, width, height, visuals:[{id, x, y, w, h, fields:[...]}]}


def load_plan(path: Path) -> None:
    plan = json.loads(path.read_text(encoding="utf-8"))
    cw, ch = plan["canvas"]["width"], plan["canvas"]["height"]
    for pg in plan["pages"]:
        vis = []
        for v in pg["visuals"]:
            pos = v["position"]
            refs = [r for refs in v.get("fields", {}).values() for r in refs]
            vis.append({"id": v["id"], "x": pos["x"], "y": pos["y"], "w": pos["width"], "h": pos["height"], "fields": refs})
        pages.append({"name": pg["name"], "width": cw, "height": ch, "visuals": vis})


def projections(node) -> list[str]:
    """Collect Entity[Property] refs from a PBIR queryState."""
    out = []
    if isinstance(node, dict):
        for kind in ("Measure", "Column"):
            if kind in node and isinstance(node[kind], dict):
                ent = node[kind].get("Expression", {}).get("SourceRef", {}).get("Entity")
                prop = node[kind].get("Property")
                if ent and prop:
                    out.append(f"{'_Measures' if kind == 'Measure' and ent == '_Measures' else ent}[{prop}]")
                    if kind == "Measure" and ent != "_Measures":
                        warnings.append(f"measure '{prop}' lives in table '{ent}', not _Measures")
        for v in node.values():
            out += projections(v)
    elif isinstance(node, list):
        for v in node:
            out += projections(v)
    return out


def load_pbir(report: Path) -> None:
    pages_dir = report / "definition" / "pages"
    if not pages_dir.is_dir():
        errors.append(f"{pages_dir} not found (is this a PBIR report folder?)")
        return
    for pdir in sorted(p for p in pages_dir.iterdir() if p.is_dir()):
        try:
            page = json.loads((pdir / "page.json").read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{pdir / 'page.json'}: {exc}")
            continue
        if page.get("name") != pdir.name:
            errors.append(f"{pdir}: folder name differs from page name '{page.get('name')}'")
        vis = []
        for vdir in sorted((pdir / "visuals").glob("*")) if (pdir / "visuals").is_dir() else []:
            try:
                vj = json.loads((vdir / "visual.json").read_text(encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{vdir / 'visual.json'}: {exc}")
                continue
            if vj.get("name") != vdir.name:
                errors.append(f"{vdir}: folder name differs from visual name '{vj.get('name')}'")
            pos = vj.get("position", {})
            refs = projections(vj.get("visual", {}).get("query", {}))
            vis.append({"id": vdir.name, "x": pos.get("x", 0), "y": pos.get("y", 0),
                        "w": pos.get("width", 0), "h": pos.get("height", 0), "fields": refs})
        pages.append({"name": page.get("displayName", pdir.name), "width": page.get("width", 1280),
                      "height": page.get("height", 720), "visuals": vis})


if args.target.is_file():
    load_plan(args.target)
else:
    load_pbir(args.target)

# ---- geometry ------------------------------------------------------------------------
for pg in pages:
    vs = pg["visuals"]
    ids = [v["id"] for v in vs]
    for d in {i for i in ids if ids.count(i) > 1}:
        errors.append(f"[{pg['name']}] duplicate visual id '{d}'")
    for v in vs:
        where = f"[{pg['name']}] {v['id']}"
        if v["x"] < 0 or v["y"] < 0 or v["x"] + v["w"] > pg["width"] or v["y"] + v["h"] > pg["height"]:
            errors.append(f"{where}: outside the {pg['width']}x{pg['height']} canvas")
        for f in v["fields"]:
            check_field(f, where)
    for i, a in enumerate(vs):
        for b in vs[i + 1:]:
            if a["id"].endswith("_bg") or b["id"].endswith("_bg"):
                continue  # background layers (ids ending in _bg) may sit under other visuals
            gap_x = max(b["x"] - (a["x"] + a["w"]), a["x"] - (b["x"] + b["w"]))
            gap_y = max(b["y"] - (a["y"] + a["h"]), a["y"] - (b["y"] + b["h"]))
            if gap_x < 0 and gap_y < 0:
                errors.append(f"[{pg['name']}] {a['id']} overlaps {b['id']}")
            elif max(gap_x, gap_y) < args.gap and (gap_x < 0 or gap_y < 0):
                errors.append(f"[{pg['name']}] {a['id']} and {b['id']} are {max(gap_x, gap_y)} px apart (< {args.gap})")

# ---- report --------------------------------------------------------------------------
print(f"Checked {len(pages)} page(s), {sum(len(p['visuals']) for p in pages)} visual(s).")
print("Measures referenced:", ", ".join(sorted(measures)) or "none")
for w in warnings:
    print("WARNING:", w)
if errors:
    print("ERRORS:")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print("Layout OK.")

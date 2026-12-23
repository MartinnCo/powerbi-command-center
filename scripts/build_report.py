"""Build PBIR pages and visuals from docs/report-plan.json.

Usage (Power BI Desktop must be closed):
    python scripts/build_report.py                      # writes into powerbi/CommandCenter.Report
    python scripts/build_report.py --out build/Report   # writes somewhere else for review

The script only adds or replaces the pages named in the plan. Other pages stay
untouched and keep their place at the end of pages.json.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VISUAL_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.7.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json"
PAGES_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json"

COLORS = {
    "panel": "#131A2E",
    "sidebar": "#0F162A",
    "input": "#1B2440",
    "kpi_border": "#1F6F8B",
    "border": "#253256",
    "accent": "#00F0FF",
    "text": "#F1F5F9",
    "muted": "#94A3B8",
}

# Plan role names that differ from the role names Power BI Desktop writes.
ROLE_ALIASES = {"ColumnY": "Y"}
FIELD_RE = re.compile(r"^(?P<table>[^\[]+)\[(?P<name>[^\]]+)\]$")


# ---------------------------------------------------------------- helpers
def lit(value) -> dict:
    """Literal expression in PBIR format."""
    if isinstance(value, bool):
        v = "true" if value else "false"
    elif isinstance(value, int):
        v = f"{value}L"
    elif isinstance(value, float):
        v = f"{value}D"
    else:
        v = "'" + str(value).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": v}}}


def color(hex_code: str) -> dict:
    return {"solid": {"color": lit(hex_code)}}


def measure_names(tmdl_dir: Path) -> set[str]:
    path = tmdl_dir / "_Measures.tmdl"
    if not path.exists():
        return set()
    names = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*measure\s+('([^']+)'|([^\s=]+))\s*=", line)
        if m:
            names.add(m.group(2) or m.group(3))
    return names


def parse_field(ref: str, measures: set[str]) -> dict:
    m = FIELD_RE.match(ref)
    if not m:
        raise ValueError(f"Bad field reference: {ref}")
    table, name = m["table"], m["name"]
    kind = "Measure" if table == "_Measures" or name in measures else "Column"
    return {kind: {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}


def projection(ref: str, measures: set[str], active: bool) -> dict:
    field = parse_field(ref, measures)
    m = FIELD_RE.match(ref)
    proj = {
        "field": field,
        "queryRef": f"{m['table']}.{m['name']}",
        "nativeQueryRef": m["name"],
    }
    if "Column" in field and active:
        proj["active"] = True
    return proj


def container_title(text: str | None, show: bool = True) -> dict:
    props = {"show": lit(bool(show and text))}
    if text:
        props["text"] = lit(text)
        props["fontColor"] = color(COLORS["text"])
    return {"title": [{"properties": props}],
            "subTitle": [{"properties": {"show": lit(False)}}]}


def accent_border() -> dict:
    return {"border": [{"properties": {"show": lit(True), "color": color(COLORS["accent"]), "radius": lit(12.0)}}],
            "dropShadow": [{"properties": {"show": lit(True), "color": color(COLORS["accent"]),
                                           "transparency": lit(75.0), "preset": lit("Center")}}]}


def gradient(measure_ref: str, measures: set[str], low: str, high: str) -> dict:
    """Conditional colour (fx) from low to high by a measure, for every data point."""
    return {"solid": {"color": {"expr": {"FillRule": {
        "Input": parse_field(measure_ref, measures),
        "FillRule": {"linearGradient2": {
            "min": {"color": {"Literal": {"Value": f"'{low}'"}}},
            "max": {"color": {"Literal": {"Value": f"'{high}'"}}},
            "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}}


ALL_POINTS = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}


def no_chrome() -> dict:
    return {"background": [{"properties": {"show": lit(False)}}],
            "border": [{"properties": {"show": lit(False)}}],
            "title": [{"properties": {"show": lit(False)}}],
            "dropShadow": [{"properties": {"show": lit(False)}}],
            "padding": [{"properties": {"top": lit(0.0), "bottom": lit(0.0), "left": lit(0.0), "right": lit(0.0)}}]}


def textbox_objects(text: str, size: str, colour: str, bold: bool = True) -> dict:
    family = "'Segoe UI Semibold', wf_segoe-ui_semibold, helvetica, arial, sans-serif" if bold \
        else "'Segoe UI', wf_segoe-ui_normal, helvetica, arial, sans-serif"
    return {"general": [{"properties": {"paragraphs": [{"textRuns": [{
        "value": text, "textStyle": {"fontFamily": family, "fontSize": size, "color": colour}}]}]}}]}


def topn_filter(spec: dict, category_ref: str, measures: set[str]) -> dict:
    """Visual-level Top N filter on the category column, ranked by a measure. [MISSING/ASSUMED] shape."""
    cat = FIELD_RE.match(category_ref)
    by = FIELD_RE.match(spec["by"])
    return {
        "name": "topn_" + re.sub(r"\W", "_", cat["name"]),
        "field": parse_field(category_ref, measures),
        "type": "TopN",
        "filter": {
            "Version": 2,
            "From": [
                {"Name": "subquery", "Type": 2, "Expression": {"Subquery": {"Query": {
                    "Version": 2,
                    "From": [{"Name": "c", "Entity": cat["table"], "Type": 0},
                             {"Name": "m", "Entity": by["table"], "Type": 0}],
                    "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": cat["name"]},
                                "Name": "field"}],
                    "OrderBy": [{"Direction": 2, "Expression": {"Measure": {
                        "Expression": {"SourceRef": {"Source": "m"}}, "Property": by["name"]}}}],
                    "Top": spec["n"],
                }}}},
                {"Name": "c", "Entity": cat["table"], "Type": 0},
            ],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": cat["name"]}}],
                "Table": {"SourceRef": {"Source": "subquery"}},
            }}}],
        },
    }


# ---------------------------------------------------------------- visuals
def build_visual(v: dict, order: int, measures: set[str]) -> dict:
    vtype = v["visualType"]
    pos = dict(v["position"])
    pos.update({"z": order * 1000, "tabOrder": order * 1000})
    visual: dict = {"visualType": vtype}
    objects: dict = {}
    vco: dict = {}
    container: dict = {"$schema": VISUAL_SCHEMA, "name": v["id"], "position": pos, "visual": visual}

    # Data roles
    fields = v.get("fields") or {}
    if fields:
        state = {}
        for role, refs in fields.items():
            role = ROLE_ALIASES.get(role, role)
            if vtype == "cardVisual" and role != "Data":
                continue  # reference labels and sparklines are added by hand in Desktop
            state[role] = {"projections": [projection(r, measures, active=True) for r in refs]}
        visual["query"] = {"queryState": state}
        # Sort bars by value (descending) and time series by category (ascending)
        if vtype in ("clusteredBarChart", "barChart") and "Y" in state:
            first = state["Y"]["projections"][0]["field"]
            visual["query"]["sortDefinition"] = {"sort": [{"field": first, "direction": "Descending"}],
                                                 "isDefaultSort": True}
        if vtype in ("lineChart", "lineClusteredColumnComboChart") and "Category" in state:
            first = state["Category"]["projections"][0]["field"]
            visual["query"]["sortDefinition"] = {"sort": [{"field": first, "direction": "Ascending"}],
                                                 "isDefaultSort": True}

    # Per-type formatting
    if vtype == "shape":
        objects.update({
            "shape": [{"properties": {"tileShape": lit("rectangle")}}],
            "fill": [{"properties": {"show": lit(False)}}],
            "outline": [{"properties": {"show": lit(False)}}],
        })
        vco.update(no_chrome())
        vco["background"] = [{"properties": {"show": lit(True), "color": color(COLORS["sidebar"]),
                                             "transparency": lit(0.0)}}]
    elif vtype == "textbox":
        is_brand = v["id"].endswith("_brand")
        objects.update(textbox_objects(v.get("text", ""), "18pt" if is_brand else "22pt",
                                       COLORS["accent"] if is_brand else COLORS["text"]))
        if is_brand:
            objects["general"][0]["properties"]["paragraphs"].append({"textRuns": [{
                "value": "E-Commerce & Smart Logistics",
                "textStyle": {"fontFamily": "'Segoe UI', wf_segoe-ui_normal, helvetica, arial, sans-serif",
                              "fontSize": "11pt", "color": COLORS["muted"]}}]})
        vco.update(no_chrome())
    elif vtype == "pageNavigator":
        objects["layout"] = [{"properties": {"orientation": lit(1.0)}}]
        objects["fill"] = [
            {"properties": {"show": lit(True), "fillColor": color(COLORS["sidebar"]), "transparency": lit(0.0)},
             "selector": {"id": "default"}},
            {"properties": {"fillColor": color(COLORS["input"])}, "selector": {"id": "hover"}},
            {"properties": {"fillColor": color("#0E3A4F")}, "selector": {"id": "selected"}},
        ]
        objects["text"] = [
            {"properties": {"show": lit(True), "fontColor": color(COLORS["muted"]), "fontSize": lit(13.0),
                            "horizontalAlignment": lit("left")}, "selector": {"id": "default"}},
            {"properties": {"fontColor": color(COLORS["text"])}, "selector": {"id": "hover"}},
            {"properties": {"fontColor": color(COLORS["accent"]), "bold": lit(True)}, "selector": {"id": "selected"}},
        ]
        objects["shape"] = [{"properties": {"tileShape": lit("rectangleRounded"), "roundEdge": lit(8)}}]
        objects["outline"] = [
            {"properties": {"show": lit(True), "lineColor": color(COLORS["sidebar"])},
             "selector": {"id": "default"}},
            {"properties": {"lineColor": color(COLORS["accent"])}, "selector": {"id": "selected"}},
        ]
        vco.update(no_chrome())
    elif vtype == "slicer":
        objects["data"] = [{"properties": {"mode": lit("Dropdown")}}]
        objects["header"] = [{"properties": {"show": lit(True), "text": lit((v.get("title") or "").upper()),
                                             "fontColor": color(COLORS["muted"]), "textSize": lit(12.0),
                                             "outlineStyle": lit(0.0)}}]
        objects["items"] = [{"properties": {"fontColor": color(COLORS["text"]), "textSize": lit(14.0),
                                            "background": color(COLORS["input"])}}]
        visual["syncGroup"] = {"groupName": v.get("title") or v["id"], "fieldChanges": True, "filterChanges": True}
        vco.update({"background": [{"properties": {"show": lit(False)}}],
                    "border": [{"properties": {"show": lit(False)}}],
                    "title": [{"properties": {"show": lit(False)}}],
                    "dropShadow": [{"properties": {"show": lit(False)}}]})
    elif vtype == "cardVisual":
        vco.update(container_title(None, show=False))
        vco["border"] = [{"properties": {"show": lit(True), "color": color(COLORS["kpi_border"]),
                                         "radius": lit(12.0)}}]
        objects["value"] = [{"properties": {"fontColor": color("#00E5FF"), "fontSize": lit(36.0),
                                            "labelDisplayUnits": lit(1.0)}, "selector": {"id": "default"}}]
        objects["label"] = [{"properties": {"fontColor": color(COLORS["muted"]), "fontSize": lit(14.0)},
                             "selector": {"id": "default"}}]
        # Drop the inner box and add a cyan accent bar on the left edge
        objects["outline"] = [{"properties": {"show": lit(False)}, "selector": {"id": "default"}}]
        objects["accentBar"] = [{"properties": {"show": lit(True), "color": color("#00E5FF"),
                                                "position": lit("Left"), "width": lit(4.0)},
                                 "selector": {"id": "default"}}]
    else:
        vco.update(container_title(v.get("title")))
        y_refs = fields.get("Y") or fields.get("ColumnY") or []
        if vtype == "pivotTable":
            objects["grid"] = [{"properties": {"textSize": lit(13.0), "rowPadding": lit(6.0)}}]
            objects["columnHeaders"] = [{"properties": {"columnAdjustment": lit("growToFit")}}]
            if v.get("heatmap"):
                ref = fields["Values"][0]
                objects["values"] = [{"properties": {"backColor": gradient(ref, measures, COLORS["panel"], "#0891B2"),
                                                     "fontColor": color(COLORS["text"])},
                                      "selector": {**ALL_POINTS, "metadata": ref.replace("[", ".").rstrip("]")}}]
            if v.get("hideRowSubtotals"):
                objects["subTotals"] = [{"properties": {"rowSubtotals": lit(False)}}]
        elif vtype == "donutChart":
            objects["labels"] = [{"properties": {"show": lit(True), "labelStyle": lit("Category, percent of total"),
                                                 "fontSize": lit(12.0), "color": color(COLORS["text"])}}]
            objects["centerValue"] = [{"properties": {"show": lit(False)}}]
            objects["slices"] = [{"properties": {"innerRadiusRatio": lit(62)}}]
        elif vtype == "scatterChart":
            objects["categoryLabels"] = [{"properties": {"show": lit(True), "color": color(COLORS["text"]),
                                                         "fontSize": lit(11.0)}}]
            if fields.get("Y"):
                objects["dataPoint"] = [{"properties": {"fill": gradient(fields["Y"][0], measures, "#8A5CF6", "#00F5A0")},
                                         "selector": ALL_POINTS}]
        if v.get("gradient") and y_refs:
            objects["dataPoint"] = [{"properties": {"fill": gradient(y_refs[0], measures, "#8A5CF6", "#00E5FF")},
                                     "selector": ALL_POINTS}]
        if (v.get("gradient") and y_refs) or vtype == "scatterChart":
            # The colour comes from the fx gradient: hide its min-max legend bar
            objects["legend"] = [{"properties": {"showGradientLegend": lit(False)}}]
        if v.get("dataLabels"):
            objects["labels"] = [{"properties": {"show": lit(True), "color": color(COLORS["text"]),
                                                 "fontSize": lit(12.0), "labelDisplayUnits": lit(1.0)}}]
            # Bars carry their own labels, so the value axis is noise
            objects["valueAxis"] = [{"properties": {"show": lit(False)}}]

    if v.get("accent"):
        vco.update(accent_border())

    if vtype not in ("shape", "textbox", "pageNavigator"):
        visual["drillFilterOtherVisuals"] = True
    if objects:
        visual["objects"] = objects
    if vco:
        visual["visualContainerObjects"] = vco

    if v.get("topN"):
        cat_ref = (fields.get("Category") or [None])[0]
        container["filterConfig"] = {"filters": [topn_filter(v["topN"], cat_ref, measures)]}
    return container


# ---------------------------------------------------------------- pages
def build(plan_path: Path, report_dir: Path, tmdl_dir: Path) -> list[str]:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    measures = measure_names(tmdl_dir)
    canvas = plan["canvas"]
    pages_dir = report_dir / "definition" / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    written = []

    plan_pages = [p["name"] for p in plan["pages"]]
    for page in plan["pages"]:
        pdir = pages_dir / page["name"]
        if pdir.exists():
            shutil.rmtree(pdir)
        (pdir / "visuals").mkdir(parents=True)
        page_json = {
            "$schema": PAGE_SCHEMA,
            "name": page["name"],
            "displayName": page["displayName"],
            "displayOption": "FitToWidth",
            "height": canvas["height"],
            "width": canvas["width"],
        }
        (pdir / "page.json").write_text(json.dumps(page_json, indent=2), encoding="utf-8")
        written.append(str(pdir / "page.json"))
        # Reading order: background first, then top-to-bottom, left-to-right
        visuals = sorted(page["visuals"], key=lambda v: (not v["id"].endswith("_bg"),
                                                         v["position"]["y"], v["position"]["x"]))
        for i, v in enumerate(visuals, start=1):
            vdir = pdir / "visuals" / v["id"]
            vdir.mkdir(parents=True)
            out = vdir / "visual.json"
            out.write_text(json.dumps(build_visual(v, i, measures), indent=2, ensure_ascii=False), encoding="utf-8")
            written.append(str(out))

    # pages.json: plan pages first, then any other existing page
    meta_path = pages_dir / "pages.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    others = [p for p in meta.get("pageOrder", []) if p not in plan_pages and (pages_dir / p).exists()]
    meta = {"$schema": meta.get("$schema", PAGES_SCHEMA), "pageOrder": plan_pages + others,
            "activePageName": plan_pages[0]}
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    written.append(str(meta_path))
    return written


def register_theme(report_dir: Path, theme_path: Path) -> list[str]:
    """Embed a custom theme in the report (same layout Desktop writes after Browse for themes)."""
    res_dir = report_dir / "StaticResources" / "RegisteredResources"
    res_dir.mkdir(parents=True, exist_ok=True)
    target = res_dir / theme_path.name
    shutil.copyfile(theme_path, target)
    report_json = report_dir / "definition" / "report.json"
    rep = json.loads(report_json.read_text(encoding="utf-8"))
    base = rep["themeCollection"]["baseTheme"]
    rep["themeCollection"]["customTheme"] = {
        "name": theme_path.name,
        "reportVersionAtImport": dict(base.get("reportVersionAtImport", {})),
        "type": "RegisteredResources",
    }
    packages = [p for p in rep.get("resourcePackages", []) if p.get("name") != "RegisteredResources"]
    packages.append({"name": "RegisteredResources", "type": "RegisteredResources",
                     "items": [{"name": theme_path.name, "path": theme_path.name, "type": "CustomTheme"}]})
    rep["resourcePackages"] = packages
    report_json.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    return [str(target), str(report_json)]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", default=ROOT / "docs" / "report-plan.json", type=Path)
    ap.add_argument("--out", default=ROOT / "powerbi" / "CommandCenter.Report", type=Path)
    ap.add_argument("--model", default=ROOT / "powerbi" / "CommandCenter.SemanticModel" / "definition" / "tables",
                    type=Path)
    ap.add_argument("--theme", default=ROOT / "themes" / "futuristic_theme.json", type=Path,
                    help="Theme JSON to embed; pass --no-theme to skip")
    ap.add_argument("--no-theme", action="store_true")
    args = ap.parse_args()
    files = build(args.plan, args.out, args.model)
    if not args.no_theme and (args.out / "definition" / "report.json").exists():
        files += register_theme(args.out, args.theme)
    print(f"Wrote {len(files)} files to {args.out}")


if __name__ == "__main__":
    main()

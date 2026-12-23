# Architecture and Build Process

This document explains how the dashboard is built and how the pieces fit together. It is written for
reviewers of the portfolio and for anyone who wants to reuse the approach.

## 1. Overview

```
 scripts/generate_data.py ──► data/*.csv ──► Power BI semantic model (TMDL) ──► Report pages (PBIR JSON)
        (Python, seed 42)       Star Schema      relationships + 28 measures        3 pages, 47 visuals
                                    │                     ▲                                ▲
                       scripts/validate_data.py           │                                │
                                                 Power BI Modeling MCP          scripts/build_report.py
                                                 (Claude edits the model)       (docs/report-plan.json)
```

| Layer | Format | Edited with | Source of truth |
|---|---|---|---|
| Data | CSV, UTF-8 | `scripts/generate_data.py` | the script + seed |
| Semantic model | TMDL (`powerbi/CommandCenter.SemanticModel/definition`) | Power BI Desktop, Power BI Modeling MCP | TMDL files in Git |
| Report | PBIR JSON (`powerbi/CommandCenter.Report/definition`) | `scripts/build_report.py`, Power BI Desktop | `docs/report-plan.json` |
| Theme | Report theme JSON | text editor | `themes/futuristic_theme.json` |

Power BI Project (PBIP) format keeps every part as text, so each change is reviewable in Git.

## 2. Data

Synthetic but realistic: 10,000 orders, 1,000 customers, 150 products, 6 regions, 730 days
(2025-01-01 to 2026-12-31). The generator simulates seasonality, year-over-year growth, channel
habits by weekday, Pareto concentration, SLA-driven delays and their effect on returns and ratings.
`validate_data.py` checks keys, foreign keys, business logic and the benchmark profile; it exits with
code 1 on any blocking error. Column list and benchmark values: [`README.md`](../README.md).

## 3. Semantic model

- Star Schema: `fact_orders` with four dimensions (`dim_date`, `dim_customer`, `dim_product`,
  `dim_region`). All relationships are one-to-many, single direction.
- `dim_date` is marked as the date table; auto date/time is off, so there are no hidden date tables.
- `month_name` sorts by `month`, `day_of_week` by `day_of_week_num`.
- One Power Query parameter, `DataFolder`, holds the CSV folder for all five tables.
- All measures live in `_Measures` (a calculated table `{ BLANK() }` with its column hidden), grouped
  into display folders `00 Settings` to `05 Customers`. Full list: [`measures.md`](measures.md).

DAX conventions: `DIVIDE` for every ratio, `VAR / RETURN`, column filters inside `CALCULATE` (no
table `FILTER` except where a row condition needs it), time intelligence only on `dim_date`, and
BLANK instead of errors when a comparison period is empty.

**Currency.** Source data is in VND. The report shows USD at a fixed, assumed 25,000 VND per USD:
only the three base money measures divide by `[FX Rate VND per USD]`, and every money measure uses a
dynamic format string that prints `$3.41M`, `$403.9K` or `$375`.

## 4. Report

Three pages at 1920 x 1080, all with the same frame: a left sidebar (brand, page navigator, synced
Year / Region / Segment slicers) and a content area with a KPI row and a 2 x 2 grid.

| Page | Question | Visuals |
|---|---|---|
| Executive Command Center | Are we growing profitably? | 5 KPIs, revenue & profit vs prior year, revenue by region, top 5 categories, channel share |
| Sales & Customer Intelligence | Who buys, and what drives margin? | 5 KPIs, weekday x channel heatmap, discount vs margin scatter, segment x tier matrix, active customers & AOV |
| Logistics & SLA Performance | Are we delivering on time? | 4 KPIs, SLA gauge, hub actual vs target, late & return rate by region, weekly delivery hours |

The page design comes from [`brief.md`](brief.md) (the questions each page answers) and
[`report-plan.json`](report-plan.json) (every visual's id, type, position, fields and options).

### Plan-to-report build

`scripts/build_report.py` reads the plan and writes one `visual.json` per visual
(visualContainer schema 2.7.0) and one `page.json` per page, then embeds the theme. It
knows the role names and formatting objects Power BI Desktop uses for each visual type: card,
combo, bar, donut, matrix, scatter, gauge, line, slicer, page navigator, text box and shape.
Property names were checked against Microsoft's report theme schema.

`scripts/check_layout.py` checks a plan or a built report: valid JSON, folder names match visual
names, everything inside the canvas, no overlaps, at least 16 px between neighbours, and every
field reference exists in the model.

### Theme

`themes/futuristic_theme.json`: canvas `#0B1020`, panels `#131A2E`, borders `#253256`, accent
cyan `#00E5FF` / `#00F0FF`, violet `#8A5CF6`, mint `#00F5A0`, amber `#FFB800`, coral `#FF4D6D`,
Segoe UI, 12 px corners. KPI cards have a cyan accent bar; one visual per page carries a cyan
glow. Bars and bubbles use conditional colour from violet (low) to cyan or mint (high).

## 5. How Claude was used

The project was built with Claude (Anthropic) as a pair-builder, in seven phases with a human
check after each one: data, Claude setup, PBIP model, MCP connection, DAX measures, theme and
report, release.

Claude worked from a small harness so that its output is checkable:

| Part | Files |
|---|---|
| Instructions | [`CLAUDE.md`](../CLAUDE.md) (rules, conventions, safety), [`brief.md`](brief.md) |
| Files | [`report-plan.json`](report-plan.json), the TMDL model, [`README.md`](../README.md) benchmarks |
| Tools | Power BI Modeling MCP (model and DAX), `build_report.py`, `check_layout.py`, `validate_data.py` |

Rules that kept the work honest:
- Every claim is labelled `[VERIFIED]` (checked by a query or a file read) or `[MISSING/ASSUMED]`.
- Missing access or files stop the work with a short `BLOCKER_REPORT` instead of a simulated result.
- Every measure is validated by DAX queries against the benchmarks before it is used on a page.
- Report files are only written while Power BI Desktop is closed, and every change is a Git commit.

## 6. Validation results

| Check | Result |
|---|---|
| Measures vs benchmarks | Net Revenue 2025 / 2026, YoY, margin, AOV, on-time rate all match (see [`measures.md`](measures.md)) |
| Empty context (no data) | All measures return BLANK, no errors |
| First-year YoY / MoM | BLANK, as designed |
| Layout check | 3 pages, 47 visuals, no overlaps |
| Schema check | All page and visual files valid against Microsoft's PBIR schemas |
| Performance (Desktop, Performance analyzer) | Page load under 0.8 s; every DAX query 7 to 92 ms |

## 7. Known limits

- KPI cards do not yet show YoY reference labels or sparklines.
- The exchange rate is a fixed assumption, not a market rate.
- Data is synthetic; refresh needs the CSV files in the folder set by `DataFolder`.

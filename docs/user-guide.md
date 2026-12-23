# User Guide

How to open, read and maintain the E-Commerce & Smart Logistics Command Center.

## 1. Requirements

| Tool | Version used | Needed for |
|---|---|---|
| Windows 10/11 | | Power BI Desktop runs on Windows only |
| Power BI Desktop | December 2026 or later (PBIP + PBIR enabled by default) | Opening the report |
| Python | 3.10+ with `pandas`, `numpy` | Regenerating data, rebuilding pages (optional) |
| Git | any | Version history (optional) |

## 2. Open the report

1. Clone or download the repository.
2. Generate the data (the CSV files are included, so this step is optional):
   ```powershell
   cd "<repository folder>"
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install pandas numpy
   python scripts\generate_data.py
   python scripts\validate_data.py
   ```
3. Double-click `powerbi\CommandCenter.pbip`.
4. Set the data folder once: **Home > Transform data > Edit parameters** > `DataFolder` = the full path of the repository's `data\` folder, ending with `\` (for example `C:\Projects\dashboard-project\data\`). Select **OK**, then **Home > Refresh**.

## 3. Navigate

- **Left sidebar menu**: switches between the three pages. In Power BI Desktop's editing mode hold **Ctrl** and click; in reading view or Power BI Service a normal click works.
- **Page tabs** at the bottom of Desktop also switch pages.
- **Filters** (Year, Region, Segment) are synced across all pages: a filter set on one page applies to the others.
- **Cross-filtering**: click a bar, slice or point to filter the other visuals on the page. Click it again to clear.
- **Tooltips**: hover any data point for exact values.

## 4. Read each page

### Executive Command Center
"How is the business doing overall?"
- KPI row: Net Revenue, Gross Margin %, Total Orders, On-Time Delivery %, AOV.
- Net Revenue & Gross Profit vs Prior Year: monthly columns with the prior-year line (2026 only, since 2025 has no prior year).
- Net Revenue by Region and Top 5 Categories: colour runs from violet (lower) to cyan (higher).
- Revenue Share by Channel: App, B2B, Web.

### Sales & Customer Intelligence
"Who buys, when, and how profitable is it?"
- KPI row: Net Revenue, Active Customers, AOV, Avg Rating, Discount Rate %.
- Heatmap Weekday x Channel: darker cells are lower revenue, brighter cyan cells higher. B2B peaks on weekdays, App on weekends.
- Discount Rate vs Gross Margin by Category: bubbles on the right discount more; bubbles lower down earn less margin. Bubble size is revenue.
- Segment & Tier Performance: revenue, margin, orders, AOV, return rate and rating per customer segment and tier.
- Monthly Active Customers & AOV: columns for customers, line for AOV.

### Logistics & SLA Performance
"Are we delivering on time, and where do we miss?"
- KPI row: On-Time Delivery %, Avg Delivery Hours, Late Rate %, Return Rate %.
- Gauge: average delivery hours against the order-weighted SLA target (amber marker).
- Avg Delivery Hours vs Target by Hub: each hub's actual (cyan) against target (violet).
- Late & Return Rate by Region: Central Highlands has the highest late rate (25.4%).
- Weekly Delivery Hours: actual vs target, week by week.

## 5. Definitions

All numbers come from explicit measures in the `_Measures` table. Full DAX and formats: [`docs/measures.md`](measures.md).

| Term | Definition |
|---|---|
| Net Revenue | Quantity x unit price minus discount, **Completed** orders only |
| Gross Margin % | (Net Revenue - COGS) / Net Revenue |
| AOV | Net Revenue / Completed Orders |
| On-Time Delivery % | Orders delivered within the region's SLA / delivered orders |
| Late Rate % | Orders delivered after the SLA / delivered orders |
| Return Rate % | Returned orders / all orders |
| Currency | Source data in VND; shown in USD at a fixed, assumed 25,000 VND per USD |

## 6. Common tasks

| Task | How |
|---|---|
| Change the exchange rate | Data pane > `_Measures` > `00 Settings` > `FX Rate VND per USD` (hidden; enable **View hidden** in the Data pane). Edit the value, press Enter, save. |
| Show the source currency | Set the FX rate to `1` and change `"$"` in the money format strings to `"₫"`. |
| New data with another seed | `python scripts\generate_data.py --seed 7 --orders 20000`, then **Home > Refresh** in Desktop. |
| Add a measure | See [`templates/README.md`](../templates/README.md#4-add-a-new-measure-later). |
| Change the layout | Edit `docs/report-plan.json`, close Desktop, run `python scripts\check_layout.py docs\report-plan.json` then `python scripts\build_report.py`. |
| Re-apply the theme | **Design** tab > **Themes** > **Browse for themes** > `themes\futuristic_theme.json`. |
| Measure performance | **Optimize** tab > **Performance analyzer** > **Start recording**, switch page. Reference: each page loads in under 1 s; every DAX query runs in under 100 ms. |

## 7. Troubleshooting

| Symptom | Fix |
|---|---|
| Visuals show errors after a refresh | Check the CSV files exist in `data\` and run `python scripts\validate_data.py`. |
| Values like "$0.0bnB" | A visual turned on automatic display units. Format pane > Data labels / Callout value > **Display units: None**. |
| Menu click does nothing | Hold **Ctrl** while clicking in Desktop editing mode. |
| Changes made by a script do not appear | Desktop does not reload files from disk. Close and reopen the `.pbip`. Never run scripts while Desktop has the project open. |
| Theme looks wrong | Re-apply the theme (see above). |

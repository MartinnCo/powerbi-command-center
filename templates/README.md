# Templates: reuse this dashboard without AI

This folder holds the parts of the project you can copy into a new Power BI project by hand.

| File | What it is | Where it goes |
|---|---|---|
| `_Measures.tmdl` | TMDL script that creates the `_Measures` table with all 28 measures (DAX, format strings, display folders, descriptions) | Power BI Desktop > **TMDL view** |
| `futuristic_theme.json` | Dark "command center" report theme | Power BI Desktop > **Design** tab > **Themes** |
| `../docs/report-plan.json` + `../scripts/build_report.py` | Layout plan and the script that turns it into report pages | Optional, see "Rebuild pages from a plan" |

## 1. Add the measures (TMDL view)

1. Open your project in Power BI Desktop.
2. In the left rail, select **TMDL view** (the icon below Model view).
3. Select **+ New script** (or open a new tab).
4. Open `templates/_Measures.tmdl` in a text editor, copy everything, and paste it into the script tab.
5. Select **Apply**. The `_Measures` table appears in the Data pane with folders `00 Settings` to `05 Customers`.
6. Press **Ctrl+S**.

`createOrReplace` replaces the whole `_Measures` table. If you added your own measures to that table, copy them into the script first or they are removed.

## 2. Apply the theme

1. **Design** tab > **Themes** > **Browse for themes**.
2. Select `templates/futuristic_theme.json`.

Colors: canvas `#0B1020`, panels `#131A2E`, borders `#253256`, series `#00E5FF #8A5CF6 #00F5A0 #FFB800 #FF4D6D`, text `#F1F5F9` / `#94A3B8`.

## 3. Adapt to a new model

The script refers to these tables and columns. Rename them in the script (Find and Replace) to match your model.

| Used in the script | Meaning |
|---|---|
| `fact_orders[quantity]`, `[unit_price]`, `[discount_amount]` | Sales lines |
| `fact_orders[order_status]` = "Completed" / "Returned" | Order status values |
| `fact_orders[delivery_status]` = "On Time" / "Late" / "Not Delivered" | Delivery status values |
| `fact_orders[delivery_hours]`, `[customer_rating]`, `[customer_id]` | Logistics and customer columns |
| `dim_product[unit_cost]` | Product cost (through a relationship to the fact table) |
| `dim_region[target_sla_hours]` | SLA target per region |
| `dim_date[date]` | Date table, **marked as date table** (needed for YoY / MoM measures) |

Checklist for a new project:
- Create relationships one-to-many from each dimension to the fact table, single direction.
- Mark the date table: select the table > **Table tools** > **Mark as date table**.
- Turn off auto date/time: **File > Options and settings > Options > Current file > Data load**.
- Currency: `[FX Rate VND per USD]` in folder `00 Settings` converts money measures. Set it to `1` if your data is already in the currency you want, and change the `"$"` in the format strings.

## 4. Add a new measure later

Two ways, both persist into the `.SemanticModel` files when you save:
- **Model view or Report view**: select `_Measures` > **New measure**, write the DAX, set **Format** and **Display folder** in the Properties pane.
- **TMDL view**: drag the `_Measures` table from the Data pane into an empty script tab. Desktop writes the full `createOrReplace` script for the table. Add a block like the one below inside the table, keeping the same tab indent as the other measures, then select **Apply**.

```tmdl
		measure 'Cancelled Orders' = CALCULATE ( [Total Orders], fact_orders[order_status] = "Cancelled" )
			formatString: #,0
			displayFolder: 03 Orders
```

Then record the new measure in `docs/measures.md` so the documentation stays complete.

## 5. Rebuild pages from a plan (optional)

`scripts/build_report.py` writes report pages (PBIR JSON) from `docs/report-plan.json`.

```powershell
cd "<your project folder>"
python scripts\check_layout.py docs\report-plan.json
python scripts\build_report.py
```

Close Power BI Desktop before you run it and commit to Git first. The script replaces only the pages named in the plan.

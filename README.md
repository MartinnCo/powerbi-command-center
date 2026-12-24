# E-Commerce & Smart Logistics Command Center

A three-page Power BI dashboard for a Vietnamese e-commerce and logistics business, built end to end: synthetic Star Schema data in Python, a semantic model edited through the Power BI
Modeling MCP server, and report pages generated as Power BI Project files (PBIP / PBIR) from a
layout plan, with a futuristic dark theme.

![Executive Command Center](docs/images/executive.png)

| Sales & Customer Intelligence | Logistics & SLA Performance |
|---|---|
| ![Sales & Customer Intelligence](docs/images/sales-customer.png) | ![Logistics & SLA Performance](docs/images/logistics-sla.png) |

## Highlights

- **3 pages, 47 visuals, 28 DAX measures**, all with display folders, descriptions and format strings.
- **Questions first**: each page answers the questions in [`docs/brief.md`](docs/brief.md).
- **Layout as code**: [`docs/report-plan.json`](docs/report-plan.json) defines every visual; [`scripts/build_report.py`](scripts/build_report.py) turns it into PBIR JSON and [`scripts/check_layout.py`](scripts/check_layout.py) checks it.
- **Validated numbers**: every measure was checked with DAX queries against the data generator's benchmarks.
- **Fast**: each page loads in under 0.8 s in Power BI Desktop; every DAX query runs in under 100 ms.
- **Reusable**: [`templates/`](templates/) holds a TMDL script with all measures and the theme, with a step-by-step guide.

## Key numbers (2025 → 2026)

| Net Revenue | Gross Margin | Orders | AOV | On-Time Delivery |
|---|---|---|---|---|
| $1.60M → $1.81M (+13.2%) | 22.2% | 10,000 | $375 | 87.2% |

## Tech stack

Power BI Desktop (PBIP, PBIR, TMDL) · DAX · Power Query · Python (pandas, numpy) ·
[Power BI Modeling MCP](https://github.com/microsoft/powerbi-modeling-mcp) · Claude · Git

## Repository layout

```
├── data/                 Synthetic CSV files (Star Schema)
├── docs/
│   ├── architecture.md   How the project is built, validation results
│   ├── user-guide.md     How to open, read and maintain the dashboard
│   ├── measures.md       Every measure: DAX, format, purpose, validation
│   ├── brief.md          Business questions per page
│   ├── report-plan.json  Layout plan: pages, visuals, positions, fields
│   └── images/           Screenshots
├── powerbi/              CommandCenter.pbip (+ .SemanticModel, .Report)
├── scripts/
│   ├── generate_data.py  Generates the data (seed 42)
│   ├── validate_data.py  Data-quality checks
│   ├── build_report.py   Plan -> PBIR pages and visuals
│   └── check_layout.py   Layout and field checks
├── templates/            Reusable TMDL measures script, theme, how-to
├── themes/               Report theme JSON
├── tools/                PowerShell helpers
├── CLAUDE.md             Instructions Claude followed in this project
└── README.md
```

## Quick start (Windows)

1. Install [Power BI Desktop](https://www.microsoft.com/power-platform/products/power-bi/desktop).
2. Clone the repository:
   ```powershell
   git clone https://github.com/<your-account>/<repo-name>.git
   cd <repo-name>
   ```
3. Open `powerbi\CommandCenter.pbip`.
4. Point the model at your copy of the data: **Home > Transform data > Edit parameters**, set
   `DataFolder` to the full path of the repository's `data\` folder (ending with `\`), then **Home > Refresh**.

Regenerate the data (optional):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install pandas numpy
python scripts\generate_data.py        # default seed=42, 10,000 orders, 1,000 customers
python scripts\validate_data.py        # exits with code 1 on any blocking error
```

Options: `python scripts\generate_data.py --seed 7 --orders 20000 --out .\data`

Full instructions: [`docs/user-guide.md`](docs/user-guide.md).

## Start a new project with this kit

Run this first, right after you download or clone the repository. It needs only Windows PowerShell
(no Python), shows what this PC has and what is missing, and asks before it installs anything:

```powershell
cd "C:\path\to\your\repo"
powershell -ExecutionPolicy Bypass -File tools\check_env.ps1
```

When it ends with "All required tools are present", unlock the playbook and hand it to Claude:

```powershell
pip install cryptography
python tools\kit_lock.py unlock kit\KICKSTART.md.enc
```

The password is not stored in this repository. Type it only into the script prompt.

## Data model

Star Schema, all relationships one-to-many and single-direction from the dimension to the fact:

| Dimension key | Fact column |
|---|---|
| `dim_date[date]` | `fact_orders[order_date]` |
| `dim_customer[customer_id]` | `fact_orders[customer_id]` |
| `dim_product[product_id]` | `fact_orders[product_id]` |
| `dim_region[region_id]` | `fact_orders[region_id]` |

`dim_customer[region_id]` (customer home region) is intentionally **not** related to `dim_region`
to avoid an ambiguous filter path. 10% of orders ship outside the customer's home region.

| Table | Rows | Columns |
|---|---|---|
| fact_orders | 10,000 | order_id, order_date, ship_date, delivery_date, customer_id, product_id, region_id, channel, quantity, unit_price, discount_amount, shipping_cost, order_status, delivery_status, delivery_hours, customer_rating |
| dim_date | 730 | date, year, quarter, month, month_name, year_month, week_of_year, week_start, day_of_week_num, day_of_week, is_weekend |
| dim_customer | 1,000 | customer_id, segment, tier, city, region_id, signup_date |
| dim_product | 150 | product_id, product_name, category, sub_category, list_price, unit_cost, supplier_name |
| dim_region | 6 | region_id, region_name, hub_name, target_sla_hours |

Notes:
- Source data is in Vietnamese dong (VND). The dashboard reports US dollars at a fixed, assumed rate of 25,000 VND per USD (one hidden measure, `FX Rate VND per USD`). Values are abbreviated ($3.41M, $403.9K).
- `year_month` and `day_of_week_num` are sort-by columns for `month_name` / `day_of_week` and the heatmap.
- `delivery_hours` (order placed to delivered) is precomputed at the source so SLA measures are a simple `AVERAGE`.
- `ship_date`, `delivery_date`, `delivery_hours` are empty for `Cancelled` orders; `customer_rating` is empty when the customer did not rate (~32%).
- `delivery_status = "Late"` exactly when `delivery_hours > dim_region[target_sla_hours]`.

## Business rules simulated

Seasonality (Nov-Dec peak, double-day sales, Lunar New Year), year-over-year growth, channel
behaviour by weekday (App on weekends, B2B on weekdays), Pareto distribution of customers and
products, discounts linked to season and category, SLA-driven delivery delays (worse in remote
regions and peak season), returns linked to category and late delivery, and ratings that drop
when an order is late or returned.

## Benchmark values (seed = 42)

Used to validate DAX measures (VND as generated; USD at 25,000 VND per USD). Net revenue counts `Completed` orders only.

| Metric | Value |
|---|---|
| Net revenue 2025 → 2026 | VND 39.99B → 45.27B ($1.60M → $1.81M), YoY +13.2% |
| Gross margin | 22.2% |
| Average order value | VND 9.37M ($375) |
| Channel share (revenue) | B2B 43.0% · App 32.6% · Web 24.4% |
| Seasonality (monthly index, avg = 100) | Feb 73 · Nov 153 · Dec 158 |
| Pareto | top 20% customers = 74.5% of revenue; top 20% products = 88.3% |
| On-time delivery | 87.2% (Buon Ma Thuot Hub 25% late, Ho Chi Minh City Hub 9% late) |
| Return / cancel rate | 5.7% / 3.2% |
| Average rating | 4.20 (68% of orders rated) |

## Documentation

| Document | Contents |
|---|---|
| [User guide](docs/user-guide.md) | Opening, navigating, reading each page, common tasks, troubleshooting |
| [Architecture](docs/architecture.md) | Data, model, report build, theme, how Claude was used, validation |
| [Measures](docs/measures.md) | All 28 measures with DAX and formats |
| [Templates](templates/README.md) | Reuse the measures and theme in a new project without AI |
| [Commands](docs/commands.md) | Every script and command in the repo, with options and examples |
| [`tools/check_env.ps1`](tools/check_env.ps1) | Environment check: lists missing tools and offers to install them (no Python needed) |
| `kit/KICKSTART.md.enc` | Password-locked playbook that lets Claude run a new project end to end (unlock with `tools/kit_lock.py`) |

## License

[MIT](LICENSE). The data is synthetic; any resemblance to real companies is coincidental.

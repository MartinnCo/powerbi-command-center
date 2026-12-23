# Measures

All measures live in the `_Measures` table and were created through the Power BI Modeling MCP on 2026-12-23.
Every measure below is **[VERIFIED]**: created in the model and checked with a DAX query (results at the end).

## Conventions

- Net revenue, COGS and AOV count `Completed` orders only.
- On-time and late rates use delivered orders (status other than `Not Delivered`) as the denominator.
- Year-over-year measures return BLANK when the prior year has no data, so KPI cards never show -100%.
- Ratio changes (gross margin, on-time) are shown in percentage points (`pp`), computed as the difference x 100.
- Source data is in VND. The dashboard reports **USD** at a fixed, assumed rate held in one hidden measure, `FX Rate VND per USD` = 25,000 (folder `00 Settings`). Only the three base money measures (Gross Sales, Discount Amount, COGS) divide by it; every other money measure inherits USD. Change that one value to re-base the report.
- Money measures use a dynamic format string (format string expression) so values shrink to $3.41M, $403.9K or $375:

```dax
VAR _v = ABS ( SELECTEDMEASURE () )
RETURN
    SWITCH (
        TRUE (),
        _v >= 1000000, """$""#,0,,.00""M""",
        _v >= 1000, """$""#,0,.0""K""",
        """$""#,0"
    )
```

  In DAX format strings the scaling commas must sit **left of the decimal point**. AOV uses the static format `"$"#,0`.

## Settings

### FX Rate VND per USD

Hidden. Fixed exchange rate (an assumption, not a market rate) used by the base money measures.

```dax
FX Rate VND per USD = 25000
```
Format: `#,0`

## Revenue

### Gross Sales

Quantity x unit price, all order statuses.

Format: dynamic USD ($M / $K / $)

```dax
Gross Sales =
DIVIDE (
    SUMX ( fact_orders, fact_orders[quantity] * fact_orders[unit_price] ),
    [FX Rate VND per USD]
)
```

### Discount Amount

Total discount, all order statuses.

Format: dynamic USD ($M / $K / $)

```dax
Discount Amount =
DIVIDE (
    SUM ( fact_orders[discount_amount] ),
    [FX Rate VND per USD]
)
```

### Net Revenue

Gross sales minus discount, Completed orders only. Used in the report plan.

Format: dynamic USD ($M / $K / $)

```dax
Net Revenue =
CALCULATE (
    [Gross Sales] - [Discount Amount],
    fact_orders[order_status] = "Completed"
)
```

### Discount Rate %

Discount as a share of gross sales. Used in the report plan.

Format: `0.0%`

```dax
Discount Rate % =
DIVIDE ( [Discount Amount], [Gross Sales] )
```

### Net Revenue PY

Net revenue, same period last year. Used in the report plan.

Format: dynamic USD ($M / $K / $)

```dax
Net Revenue PY =
CALCULATE ( [Net Revenue], SAMEPERIODLASTYEAR ( dim_date[date] ) )
```

### Net Revenue YoY %

Year-over-year change; blank when prior year is empty. Used in the report plan.

Format: `+0.0%;-0.0%;0.0%`

```dax
Net Revenue YoY % =
VAR _cur = [Net Revenue]
VAR _py = [Net Revenue PY]
RETURN
    IF ( NOT ISBLANK ( _py ), DIVIDE ( _cur - _py, _py ) )
```

### Net Revenue PM

Net revenue, previous month.

Format: dynamic USD ($M / $K / $)

```dax
Net Revenue PM =
CALCULATE ( [Net Revenue], DATEADD ( dim_date[date], -1, MONTH ) )
```

### Net Revenue MoM %

Month-over-month change; blank when prior month is empty.

Format: `+0.0%;-0.0%;0.0%`

```dax
Net Revenue MoM % =
VAR _cur = [Net Revenue]
VAR _pm = [Net Revenue PM]
RETURN
    IF ( NOT ISBLANK ( _pm ), DIVIDE ( _cur - _pm, _pm ) )
```

## Profit

### COGS

Cost of goods sold, Completed orders only.

Format: dynamic USD ($M / $K / $)

```dax
COGS =
CALCULATE (
    DIVIDE (
        SUMX ( fact_orders, fact_orders[quantity] * RELATED ( dim_product[unit_cost] ) ),
        [FX Rate VND per USD]
    ),
    fact_orders[order_status] = "Completed"
)
```

### Gross Profit

Net revenue minus COGS. Used in the report plan.

Format: dynamic USD ($M / $K / $)

```dax
Gross Profit =
[Net Revenue] - [COGS]
```

### Gross Margin %

Gross profit as a share of net revenue. Used in the report plan.

Format: `0.0%`

```dax
Gross Margin % =
DIVIDE ( [Gross Profit], [Net Revenue] )
```

### Gross Margin % YoY pp

Change in gross margin vs last year, percentage points. Used in the report plan.

Format: `+0.0" pp";-0.0" pp";0.0" pp"`

```dax
Gross Margin % YoY pp =
VAR _py = CALCULATE ( [Gross Margin %], SAMEPERIODLASTYEAR ( dim_date[date] ) )
RETURN
    IF ( NOT ISBLANK ( _py ), ( [Gross Margin %] - _py ) * 100 )
```

## Orders

### Total Orders

All orders, any status. Used in the report plan.

Format: `#,0`

```dax
Total Orders =
COUNTROWS ( fact_orders )
```

### Completed Orders

Orders with status Completed.

Format: `#,0`

```dax
Completed Orders =
CALCULATE ( [Total Orders], fact_orders[order_status] = "Completed" )
```

### AOV

Average order value of Completed orders. Used in the report plan.

Format: `"$"#,0`

```dax
AOV =
DIVIDE ( [Net Revenue], [Completed Orders] )
```

### Return Rate %

Returned orders as a share of all orders. Used in the report plan.

Format: `0.0%`

```dax
Return Rate % =
DIVIDE (
    CALCULATE ( [Total Orders], fact_orders[order_status] = "Returned" ),
    [Total Orders]
)
```

### Total Orders YoY %

Year-over-year change in orders. Used in the report plan.

Format: `+0.0%;-0.0%;0.0%`

```dax
Total Orders YoY % =
VAR _cur = [Total Orders]
VAR _py = CALCULATE ( [Total Orders], SAMEPERIODLASTYEAR ( dim_date[date] ) )
RETURN
    IF ( NOT ISBLANK ( _py ), DIVIDE ( _cur - _py, _py ) )
```

### AOV YoY %

Year-over-year change in AOV. Used in the report plan.

Format: `+0.0%;-0.0%;0.0%`

```dax
AOV YoY % =
VAR _cur = [AOV]
VAR _py = CALCULATE ( [AOV], SAMEPERIODLASTYEAR ( dim_date[date] ) )
RETURN
    IF ( NOT ISBLANK ( _py ), DIVIDE ( _cur - _py, _py ) )
```

## Logistics

### Delivered Orders

Orders that reached the customer.

Format: `#,0`

```dax
Delivered Orders =
CALCULATE ( [Total Orders], fact_orders[delivery_status] <> "Not Delivered" )
```

### On-Time Delivery %

Delivered within target SLA, share of delivered orders. Used in the report plan.

Format: `0.0%`

```dax
On-Time Delivery % =
DIVIDE (
    CALCULATE ( [Total Orders], fact_orders[delivery_status] = "On Time" ),
    [Delivered Orders]
)
```

### Late Rate %

Delivered after target SLA, share of delivered orders. Used in the report plan.

Format: `0.0%`

```dax
Late Rate % =
DIVIDE (
    CALCULATE ( [Total Orders], fact_orders[delivery_status] = "Late" ),
    [Delivered Orders]
)
```

### Avg Delivery Hours

Average hours from order to delivery. Used in the report plan.

Format: `0.0" h"`

```dax
Avg Delivery Hours =
AVERAGE ( fact_orders[delivery_hours] )
```

### Target SLA Hours

Order-weighted target SLA of delivered orders. Used in the report plan.

Format: `0.0" h"`

```dax
Target SLA Hours =
AVERAGEX (
    FILTER ( fact_orders, NOT ISBLANK ( fact_orders[delivery_hours] ) ),
    RELATED ( dim_region[target_sla_hours] )
)
```

### SLA Gap Hours

Average delivery hours minus target.

Format: `+0.0" h";-0.0" h";0.0" h"`

```dax
SLA Gap Hours =
[Avg Delivery Hours] - [Target SLA Hours]
```

### On-Time Delivery % YoY pp

Change in on-time rate vs last year, percentage points. Used in the report plan.

Format: `+0.0" pp";-0.0" pp";0.0" pp"`

```dax
On-Time Delivery % YoY pp =
VAR _py = CALCULATE ( [On-Time Delivery %], SAMEPERIODLASTYEAR ( dim_date[date] ) )
RETURN
    IF ( NOT ISBLANK ( _py ), ( [On-Time Delivery %] - _py ) * 100 )
```

## Customers

### Avg Rating

Average customer rating (1-5). Used in the report plan.

Format: `0.00`

```dax
Avg Rating =
AVERAGE ( fact_orders[customer_rating] )
```

### Active Customers

Customers with at least one order. Used in the report plan.

Format: `#,0`

```dax
Active Customers =
DISTINCTCOUNT ( fact_orders[customer_id] )
```

## Validation results (seed 42)

| Check | 2025 | 2026 | Expected (README / validate_data.py) | Status |
|---|---|---|---|---|
| Net Revenue (USD at 25,000) | $1.60M | $1.81M | VND 39.99B / 45.27B = $1.60M / $1.81M | [VERIFIED] |
| Net Revenue YoY % | blank | +13.2% | +13.2% | [VERIFIED] |
| Gross Margin % | 22.0% | 22.3% | 22.0% / 22.3% | [VERIFIED] |
| Total Orders | 4,649 | 5,351 | 4,649 / 5,351 | [VERIFIED] |
| AOV (all years) | | | VND 9.37M = $375 (actual $374.68) | [VERIFIED] |
| On-Time Delivery % (all years) | | | 87.2% (actual 87.2%) | [VERIFIED] |
| Return Rate % | 5.2% | 6.2% | 6.2% in 2026; 5.7% overall | [VERIFIED] |
| Discount Rate % | 8.7% | 8.6% | 8.6% in 2026 | [VERIFIED] |
| Avg Delivery Hours | 45.9 h | 45.9 h | 45.9 h in 2026 | [VERIFIED] |
| Late Rate % | 12.8% | 12.7% | 12.7% in 2026 | [VERIFIED] |
| Active Customers | 897 | 916 | 916 in 2026 | [VERIFIED] |
| Avg Rating (all years) | | | 4.20 (actual 4.20) | [VERIFIED] |

Edge cases: an empty date (2030-01-01) returns BLANK for every ratio, January 2025 returns BLANK for YoY and MoM, and Buon Ma Thuot Hub shows the highest late rate (25.4%) against a 96 h target.

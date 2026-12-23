# Design Brief: E-Commerce & Smart Logistics Command Center

## Purpose
An operations dashboard for the leadership of a Vietnamese e-commerce company that sells through
an App, a Website and a B2B channel and delivers through six regional hubs. It answers three
questions in under a minute each: *Are we growing profitably? Who buys and what drives margin?
Are we delivering on time?*

## Audience
| Reader | Uses it to |
|---|---|
| CEO / COO | Weekly business review: revenue, margin, delivery health at a glance |
| Sales & marketing leads | Find where discounts erode margin, which segments and channels grow |
| Logistics managers | Find hubs and regions missing SLA, and whether delays drive returns |

## Pages and the questions they must answer

### 1. Executive Command Center
| # | Question | Answered by |
|---|---|---|
| Q1.1 | How much did we sell, at what margin, and how does it compare with last year and last month? | KPI cards: Net Revenue, Gross Margin %, Total Orders, On-Time Delivery %, AOV, each with YoY and a sparkline |
| Q1.2 | Is revenue and profit tracking above last year month by month? | Combo chart: Net Revenue and Gross Profit vs prior year by month |
| Q1.3 | Which channels carry the business? | Donut: revenue share by channel |
| Q1.4 | Which product categories matter most? | Bar: top 5 categories by Net Revenue |
| Q1.5 | Which regions over- or under-perform? | Bar: Net Revenue and YoY % by region |

### 2. Sales & Customer Intelligence
| # | Question | Answered by |
|---|---|---|
| Q2.1 | How big and how loyal is the customer base? | KPI cards: Active Customers, Avg Rating, Discount Rate % |
| Q2.2 | When do customers buy, by channel? | Heatmap: Net Revenue by weekday x channel |
| Q2.3 | Where do discounts destroy margin? | Scatter: Discount Rate % vs Gross Margin % by category, bubble = revenue |
| Q2.4 | Which segments and tiers are most valuable? | Matrix: segment x tier with revenue data bars, margin, orders, AOV, rating |

### 3. Logistics & SLA Performance
| # | Question | Answered by |
|---|---|---|
| Q3.1 | Are we meeting delivery promises overall? | KPI cards: On-Time Delivery %, Avg Delivery Hours, Late Rate %, Return Rate % |
| Q3.2 | How far is each hub from its SLA target? | Gauge (overall) and bar: avg delivery hours vs target by hub |
| Q3.3 | Where are late and returned orders concentrated? | Clustered bar: late and return rate by region |
| Q3.4 | Is delivery time improving week by week? | Line: weekly avg delivery hours vs target |

## Interaction
- Left sidebar on every page: report name, page navigation, slicers (Year, Region, Segment).
- Slicers sync across pages. Every visual cross-filters the others on its page.
- Money is shown in USD (fixed 25,000 VND/USD), abbreviated ($3.41M, $375).

## Look and feel
Futuristic dark mode (see `CLAUDE.md` for tokens), 1920x1080, 12-column content grid, 16 px gaps,
calm layout: one accent glow per page on the most important visual.

## Out of scope
Forecasting, row-level security, mobile layout, live data sources.

## Acceptance
- Every question above is answered by a visual that exists in `docs/report-plan.json`.
- Numbers match the benchmarks in `README.md`.
- `scripts/check_layout.py` passes on the plan and on the built report.

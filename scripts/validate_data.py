"""
Quick data-quality check for the generated CSV files.
Run:  python scripts/validate_data.py [--data ./data]
Exits with code 1 on any blocking error (broken FK, duplicate key, missing file, logic violation).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--data", type=Path, default=Path(__file__).resolve().parent.parent / "data")
args = ap.parse_args()

errors: list[str] = []


def load(name: str) -> pd.DataFrame:
    p = args.data / f"{name}.csv"
    if not p.exists():
        errors.append(f"Missing file {p}")
        return pd.DataFrame()
    return pd.read_csv(p, encoding="utf-8-sig")


f = load("fact_orders"); dd = load("dim_date"); dc = load("dim_customer")
dp = load("dim_product"); dr = load("dim_region")
if errors:
    print("\n".join(errors)); sys.exit(1)

print("== 1. Row counts ==")
for n, df in [("fact_orders", f), ("dim_date", dd), ("dim_customer", dc), ("dim_product", dp), ("dim_region", dr)]:
    print(f"  {n:<14} {len(df):>7,}")

print("\n== 2. Primary keys are unique ==")
for n, df, k in [("fact_orders", f, "order_id"), ("dim_date", dd, "date"), ("dim_customer", dc, "customer_id"),
                 ("dim_product", dp, "product_id"), ("dim_region", dr, "region_id")]:
    dup = df[k].duplicated().sum()
    print(f"  {n}.{k}: {'OK' if dup == 0 else f'{dup} duplicates'}")
    if dup: errors.append(f"{n}.{k} has {dup} duplicates")

print("\n== 3. Referential integrity (fact -> dim) ==")
for col, dim, key in [("customer_id", dc, "customer_id"), ("product_id", dp, "product_id"),
                      ("region_id", dr, "region_id"), ("order_date", dd, "date")]:
    miss = (~f[col].isin(dim[key])).sum()
    print(f"  {col}: {'OK' if miss == 0 else f'{miss} orphan rows'}")
    if miss: errors.append(f"FK {col} has {miss} orphan rows")

print("\n== 4. Nulls in fact (expected only for Cancelled orders / unrated orders) ==")
print(f.isna().sum()[lambda s: s > 0].to_string() or "  none")
bad_null = f[(f["order_status"] != "Cancelled") & f["delivery_date"].isna()]
if len(bad_null): errors.append(f"{len(bad_null)} non-cancelled orders without delivery_date")

print("\n== 5. Logic checks ==")
neg = (f[["quantity", "unit_price", "discount_amount", "shipping_cost"]] < 0).sum().sum()
print(f"  Negative values: {neg}")
over_disc = (f["discount_amount"] > f["quantity"] * f["unit_price"]).sum()
print(f"  Discount > gross sales: {over_disc}")
od = pd.to_datetime(f["order_date"]); sd = pd.to_datetime(f["ship_date"]); de = pd.to_datetime(f["delivery_date"])
bad_seq = ((sd < od) | (de < sd)).sum()
print(f"  Wrong date order (ship < order or delivery < ship): {bad_seq}")
if neg or over_disc or bad_seq: errors.append("Value/date logic violations")

m = f.merge(dp[["product_id", "category", "unit_cost"]], on="product_id").merge(dr, on="region_id")
m["gross"] = m["quantity"] * m["unit_price"]
m["net"] = m["gross"] - m["discount_amount"]
m["cogs"] = m["quantity"] * m["unit_cost"]
valid = m[m["order_status"] == "Completed"]

print("\n== 6. Business profile (Completed orders) ==")
by_year = valid.groupby(od.dt.year.loc[valid.index])["net"].sum()
print("  Net revenue by year (VND billion):", (by_year / 1e9).round(2).to_dict())
if len(by_year) == 2:
    print(f"  YoY growth: {by_year.iloc[1] / by_year.iloc[0] - 1:.1%}")
print(f"  Gross margin %: {(valid['net'].sum() - valid['cogs'].sum()) / valid['net'].sum():.1%}")
print(f"  AOV: {valid['net'].sum() / len(valid):,.0f} VND")
print("  Channel share (revenue):", (valid.groupby("channel")["net"].sum() / valid["net"].sum()).round(3).to_dict())
mon = valid.groupby(od.dt.month.loc[valid.index])["net"].sum()
print("  Revenue index by month (avg=100):", (mon / mon.mean() * 100).round(0).astype(int).to_dict())

cust_rev = valid.groupby("customer_id")["net"].sum().sort_values(ascending=False)
top20 = cust_rev.head(int(len(cust_rev) * 0.2)).sum() / cust_rev.sum()
prod_rev = valid.groupby("product_id")["net"].sum().sort_values(ascending=False)
top20p = prod_rev.head(int(len(prod_rev) * 0.2)).sum() / prod_rev.sum()
print(f"  Pareto: top 20% customers = {top20:.1%} of revenue, top 20% products = {top20p:.1%}")

delivered = m[m["order_status"] != "Cancelled"]
print(f"\n  On-time delivery: {(delivered['delivery_status'] == 'On Time').mean():.1%}")
print(f"  Return rate: {(m['order_status'] == 'Returned').mean():.1%} | Cancel rate: {(m['order_status'] == 'Cancelled').mean():.1%}")
sla = delivered.groupby("hub_name").agg(avg_hours=("delivery_hours", "mean"), target=("target_sla_hours", "first"),
                                        late_rate=("delivery_status", lambda s: (s == "Late").mean()))
print(sla.round(2).to_string())
print(f"\n  Avg rating: {f['customer_rating'].mean():.2f} (rated: {f['customer_rating'].notna().mean():.0%})")

print("\n== RESULT ==")
if errors:
    print("ERRORS:\n  - " + "\n  - ".join(errors)); sys.exit(1)
print("Data passed all checks. Ready to import into Power BI.")

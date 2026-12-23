"""
Generate the synthetic Star Schema dataset for the
"E-Commerce & Smart Logistics Command Center" Power BI dashboard.

Time window: 2025-01-01 -> 2026-12-31 (24 months).
Output: ./data/*.csv (UTF-8 with BOM so Power BI and Excel read it correctly).
Currency: Vietnamese dong (VND).

Business logic:
- Seasonality: November-December peak (11.11 and 12.12 sales, year-end), Lunar New Year
  effect in January-February, softer June-August. 2026 grows ~15-20% over 2025.
- Pareto: ~20% of customers and ~20% of products generate most of the revenue.
- Channels: App peaks on weekends, B2B orders almost only on weekdays and in larger quantities.
- Discounts: higher during sale seasons and in some categories (negative correlation
  between discount rate and margin for the scatter plot).
- Logistics: delivery time depends on the hub SLA; remote regions and peak season raise
  the late rate. delivery_status = 'Late' exactly when delivery_hours > target_sla_hours.
- Returns are higher for Fashion and late orders; ratings drop when late or returned.

Run:  python scripts/generate_data.py            (default seed=42, writes to ./data)
      python scripts/generate_data.py --seed 7 --orders 20000 --out ./data
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

START = pd.Timestamp("2025-01-01")
END = pd.Timestamp("2026-12-31")

# --------------------------------------------------------------------------- #
# Business parameters
# --------------------------------------------------------------------------- #
MONTH_SEASONALITY = {  # monthly demand multiplier
    1: 1.10, 2: 0.85, 3: 0.90, 4: 0.92, 5: 0.95, 6: 0.88,
    7: 0.85, 8: 0.90, 9: 1.00, 10: 1.08, 11: 1.45, 12: 1.60,
}
YEARLY_GROWTH = {2025: 1.00, 2026: 1.14}
SALE_DAYS = {(11, 11): 2.5, (12, 12): 2.2, (10, 10): 1.6, (9, 9): 1.5}  # "double-day" sales

CHANNELS = ["App", "Web", "B2B"]
# day-of-week multiplier per channel (0=Monday ... 6=Sunday)
CHANNEL_DOW = {
    "App": [0.85, 0.85, 0.90, 0.90, 1.05, 1.35, 1.40],
    "Web": [1.05, 1.05, 1.05, 1.00, 1.00, 0.95, 0.90],
    "B2B": [1.30, 1.30, 1.30, 1.25, 1.15, 0.25, 0.10],
}
CHANNEL_BASE_SHARE = {"App": 0.47, "Web": 0.35, "B2B": 0.18}

REGIONS = [
    # region_id, region_name, hub_name, target_sla_hours, slowness factor, base shipping cost
    ("R01", "North", "Hanoi Hub", 48, 0.95, 22000),
    ("R02", "Northeast", "Hai Phong Hub", 60, 1.05, 26000),
    ("R03", "Central Coast", "Da Nang Hub", 72, 1.10, 32000),
    ("R04", "Central Highlands", "Buon Ma Thuot Hub", 96, 1.25, 38000),
    ("R05", "South", "Ho Chi Minh City Hub", 48, 0.92, 22000),
    ("R06", "Mekong Delta", "Can Tho Hub", 72, 1.15, 30000),
]
CITIES = {
    "R01": ["Hanoi", "Bac Ninh", "Ha Nam"],
    "R02": ["Hai Phong", "Quang Ninh", "Thai Binh"],
    "R03": ["Da Nang", "Hue", "Quang Nam", "Nghe An"],
    "R04": ["Buon Ma Thuot", "Pleiku", "Da Lat"],
    "R05": ["Ho Chi Minh City", "Binh Duong", "Dong Nai"],
    "R06": ["Can Tho", "An Giang", "Kien Giang"],
}
REGION_CUSTOMER_SHARE = [0.28, 0.10, 0.14, 0.06, 0.32, 0.10]

CATEGORIES = {
    # category: (sub_categories, price range, target gross margin, base discount, return rate)
    "Electronics": (["Smartphone", "Laptop", "Audio", "Smart Home", "Accessories"],
                    (300_000, 18_000_000), 0.27, 0.05, 0.04),
    "Fashion": (["Men", "Women", "Shoes", "Bags"], (150_000, 2_500_000), 0.48, 0.15, 0.12),
    "Home & Living": (["Kitchen", "Furniture", "Decor", "Appliances"],
                      (200_000, 12_000_000), 0.32, 0.10, 0.05),
    "Beauty": (["Skincare", "Makeup", "Fragrance"], (120_000, 3_000_000), 0.52, 0.12, 0.06),
    "Grocery": (["Snacks", "Beverages", "Fresh", "Household"], (30_000, 800_000), 0.22, 0.05, 0.02),
    "Sports": (["Fitness", "Outdoor", "Cycling"], (150_000, 9_000_000), 0.36, 0.09, 0.05),
    "Office & B2B Supplies": (["Stationery", "Printing", "IT Supplies"],
                              (50_000, 6_000_000), 0.27, 0.07, 0.03),
}
CATEGORY_PRODUCT_COUNT = {
    "Electronics": 30, "Fashion": 28, "Home & Living": 24, "Beauty": 20,
    "Grocery": 18, "Sports": 15, "Office & B2B Supplies": 15,
}  # 150 in total
SUB_PRICE_RANGE = {  # overrides the category price range where sub-categories differ a lot
    "Smartphone": (3_000_000, 25_000_000), "Laptop": (10_000_000, 35_000_000),
    "Audio": (300_000, 6_000_000), "Smart Home": (400_000, 5_000_000),
    "Accessories": (100_000, 1_500_000), "Furniture": (1_500_000, 15_000_000),
    "Appliances": (1_000_000, 12_000_000), "Kitchen": (150_000, 3_000_000),
    "Decor": (100_000, 2_000_000), "Cycling": (2_000_000, 15_000_000),
}
SERIES = ["Nova", "Aero", "Lumen", "Vertex", "Orbit", "Pulse", "Zen", "Atlas", "Flux", "Echo"]
SUPPLIERS = [
    "Saigon Tech Supply", "Hanoi Digital Co.", "Mekong Trading", "VietStyle Garment",
    "Lotus Home JSC", "Pacific Beauty", "GreenFarm Foods", "ProSport Asia",
    "OfficeOne Vietnam", "Delta Electronics VN", "Sunrise Distribution", "Indochina Goods",
]


# --------------------------------------------------------------------------- #
def build_dim_date() -> pd.DataFrame:
    d = pd.DataFrame({"date": pd.date_range(START, END, freq="D")})
    d["year"] = d["date"].dt.year
    d["quarter"] = "Q" + d["date"].dt.quarter.astype(str)
    d["month"] = d["date"].dt.month
    d["month_name"] = d["date"].dt.strftime("%b")
    d["year_month"] = d["date"].dt.strftime("%Y-%m")
    d["week_of_year"] = d["date"].dt.isocalendar().week.astype(int)
    d["week_start"] = (d["date"] - pd.to_timedelta(d["date"].dt.dayofweek, unit="D")).dt.date  # Monday
    d["day_of_week_num"] = d["date"].dt.dayofweek + 1  # 1=Monday ... 7=Sunday
    d["day_of_week"] = d["date"].dt.strftime("%a")
    d["is_weekend"] = d["day_of_week_num"] >= 6
    return d


def build_dim_region() -> pd.DataFrame:
    return pd.DataFrame(
        [(r[0], r[1], r[2], r[3]) for r in REGIONS],
        columns=["region_id", "region_name", "hub_name", "target_sla_hours"],
    )


def build_dim_customer(rng: np.random.Generator, n: int = 1000) -> pd.DataFrame:
    seg = rng.choice(["Consumer", "SMB", "Enterprise"], size=n, p=[0.62, 0.28, 0.10])
    tier_p = {
        "Consumer": [0.05, 0.25, 0.70],
        "SMB": [0.12, 0.38, 0.50],
        "Enterprise": [0.35, 0.45, 0.20],
    }
    tier = np.array([rng.choice(["Platinum", "Gold", "Silver"], p=tier_p[s]) for s in seg])
    region_idx = rng.choice(len(REGIONS), size=n, p=REGION_CUSTOMER_SHARE)
    region_id = np.array([REGIONS[i][0] for i in region_idx])
    city = np.array([rng.choice(CITIES[r]) for r in region_id])
    signup_span = (pd.Timestamp("2026-10-31") - pd.Timestamp("2022-01-01")).days
    signup = pd.Timestamp("2022-01-01") + pd.to_timedelta(
        rng.integers(0, signup_span, size=n), unit="D")
    return pd.DataFrame({
        "customer_id": [f"C{i:05d}" for i in range(1, n + 1)],
        "segment": seg,
        "tier": tier,
        "city": city,
        "region_id": region_id,  # extra column: customer home region
        "signup_date": signup.date,
    })


def build_dim_product(rng: np.random.Generator) -> pd.DataFrame:
    rows, pid = [], 1
    for cat, (subs, (pmin, pmax), margin, _, _) in CATEGORIES.items():
        for k in range(CATEGORY_PRODUCT_COUNT[cat]):
            sub = subs[k % len(subs)]
            # log-uniform price within the range
            lo, hi = SUB_PRICE_RANGE.get(sub, (pmin, pmax))
            price = float(np.exp(rng.uniform(np.log(lo), np.log(hi))))
            price = round(price, -3)
            m = float(np.clip(rng.normal(margin, 0.05), 0.05, 0.75))
            rows.append({
                "product_id": f"P{pid:04d}",
                "product_name": f"{SERIES[(pid - 1) % len(SERIES)]} {sub} {k + 1:02d}",
                "category": cat,
                "sub_category": sub,
                "list_price": price,
                "unit_cost": round(price * (1 - m), -2),
                "supplier_name": rng.choice(SUPPLIERS),
            })
            pid += 1
    return pd.DataFrame(rows)


def pareto_weights(rng: np.random.Generator, n: int, alpha: float) -> np.ndarray:
    """Shuffled Zipf weights: a small group takes most of the volume."""
    w = 1.0 / np.arange(1, n + 1) ** alpha
    rng.shuffle(w)
    return w / w.sum()


def build_fact_orders(rng, n_orders, dim_date, dim_customer, dim_product, dim_region):
    dates = dim_date["date"]
    # --- daily weight (seasonality * growth * sale days * gradual trend) ---
    day_w = np.array([
        MONTH_SEASONALITY[d.month] * YEARLY_GROWTH[d.year]
        * SALE_DAYS.get((d.month, d.day), 1.0)
        * (1 + 0.002 * ((d.year - 2025) * 12 + d.month))
        for d in dates
    ])
    # --- channel mix per day ---
    channel_day_w = {
        c: day_w * np.array([CHANNEL_DOW[c][d.dayofweek] for d in dates]) * CHANNEL_BASE_SHARE[c]
        for c in CHANNELS
    }
    total = sum(w.sum() for w in channel_day_w.values())
    ch_counts = rng.multinomial(n_orders, [channel_day_w[c].sum() / total for c in CHANNELS])

    order_dates, channels = [], []
    for c, cnt in zip(CHANNELS, ch_counts):
        p = channel_day_w[c] / channel_day_w[c].sum()
        order_dates.append(dates.values[rng.choice(len(dates), size=cnt, p=p)])
        channels += [c] * cnt
    order_dates = pd.to_datetime(np.concatenate(order_dates))
    channels = np.array(channels)
    n = len(order_dates)

    # --- customers: Pareto; B2B favours Enterprise/SMB ---
    cust = dim_customer.reset_index(drop=True)
    base_cw = pareto_weights(rng, len(cust), alpha=0.75)
    seg_boost_b2b = cust["segment"].map({"Enterprise": 6.0, "SMB": 3.0, "Consumer": 0.05}).values
    seg_boost_b2c = cust["segment"].map({"Enterprise": 0.4, "SMB": 0.8, "Consumer": 1.3}).values
    cw_b2b = base_cw * seg_boost_b2b; cw_b2b /= cw_b2b.sum()
    cw_b2c = base_cw * seg_boost_b2c; cw_b2c /= cw_b2c.sum()
    cust_idx = np.where(
        channels == "B2B",
        rng.choice(len(cust), size=n, p=cw_b2b),
        rng.choice(len(cust), size=n, p=cw_b2c),
    )
    customer_id = cust["customer_id"].values[cust_idx]
    # 90% of orders ship to the customer home region, 10% elsewhere
    region_id = cust["region_id"].values[cust_idx].copy()
    other = rng.random(n) < 0.10
    region_id[other] = rng.choice(dim_region["region_id"].values, size=other.sum())

    # --- products: Pareto; B2B favours Office supplies ---
    prod = dim_product.reset_index(drop=True)
    base_pw = pareto_weights(rng, len(prod), alpha=0.6)
    b2b_cat = prod["category"].map({
        "Office & B2B Supplies": 8.0, "Electronics": 0.8, "Home & Living": 1.0,
        "Grocery": 1.0, "Sports": 0.3, "Fashion": 0.2, "Beauty": 0.2}).values
    pw_b2b = base_pw * b2b_cat; pw_b2b /= pw_b2b.sum()
    pw_b2c = base_pw * np.where(prod["category"] == "Office & B2B Supplies", 0.3, 1.0)
    pw_b2c /= pw_b2c.sum()
    prod_idx = np.where(
        channels == "B2B",
        rng.choice(len(prod), size=n, p=pw_b2b),
        rng.choice(len(prod), size=n, p=pw_b2c),
    )
    category = prod["category"].values[prod_idx]
    list_price = prod["list_price"].values[prod_idx]

    # --- quantity, price, discount ---
    quantity = np.where(channels == "B2B", rng.integers(2, 16, size=n), rng.geometric(0.62, size=n))
    quantity = np.where((category == "Grocery") & (channels != "B2B"), quantity + rng.integers(0, 4, n), quantity)
    unit_price = np.round(list_price * rng.normal(1.0, 0.03, size=n), -2)

    month = order_dates.month.values
    day = order_dates.day.values
    season_disc = np.select(
        [np.isin(month, [11, 12]), np.isin(month, [1, 2]), (month == day)],
        [0.07, 0.04, 0.06], default=0.0)
    cat_disc = np.array([CATEGORIES[c][3] for c in category])
    channel_disc = np.select([channels == "B2B", channels == "App"], [0.05, 0.02], default=0.0)
    disc_rate = np.clip(cat_disc + season_disc + channel_disc + rng.normal(0, 0.03, n), 0, 0.45)
    # 25% of orders have no discount
    disc_rate[rng.random(n) < 0.25] = 0.0
    gross = quantity * unit_price
    discount_amount = np.round(gross * disc_rate, -2)

    region_lookup = {r[0]: r for r in REGIONS}
    base_ship = np.array([region_lookup[r][5] for r in region_id])
    shipping_cost = np.round(
        base_ship * (1 + 0.15 * np.log1p(quantity)) * rng.normal(1.0, 0.08, n), -2)
    shipping_cost = np.where((channels != "B2B") & (gross >= 3_000_000), shipping_cost * 0.6, shipping_cost)
    shipping_cost = np.round(shipping_cost, -2)

    # --- logistics ---
    target_sla = np.array([region_lookup[r][3] for r in region_id])
    slow = np.array([region_lookup[r][4] for r in region_id])
    peak = np.where(np.isin(month, [11, 12]), 1.22, np.where(month == 2, 1.12, 1.0))
    handling_hours = rng.gamma(2.0, 4.0, n)  # warehouse handling time before dispatch
    transit_hours = target_sla * 0.56 * slow * peak * rng.lognormal(0, 0.25, n)
    ship_dt = order_dates + pd.to_timedelta(8 + rng.integers(0, 12, n), unit="h") \
        + pd.to_timedelta(handling_hours, unit="h")
    delivery_hours = np.round(handling_hours + transit_hours, 1)
    delivery_dt = ship_dt + pd.to_timedelta(transit_hours, unit="h")

    # order status
    cancel_p = np.where(channels == "B2B", 0.015, 0.035)
    cancelled = rng.random(n) < cancel_p
    late = delivery_hours > target_sla
    return_p = np.array([CATEGORIES[c][4] for c in category]) + np.where(late, 0.05, 0.0) \
        + np.where(disc_rate > 0.2, 0.02, 0.0)
    returned = (~cancelled) & (rng.random(n) < return_p)

    order_status = np.where(cancelled, "Cancelled", np.where(returned, "Returned", "Completed"))
    delivery_status = np.where(cancelled, "Not Delivered", np.where(late, "Late", "On Time"))

    # rating: lower when late/returned; 30% of orders are not rated
    rating = 4.5 - 1.1 * late - 1.4 * returned + rng.normal(0, 0.7, n)
    rating = np.clip(np.round(rating), 1, 5).astype(float)
    rating[(rng.random(n) < 0.30) | cancelled] = np.nan

    df = pd.DataFrame({
        "order_date": order_dates,
        "ship_date": ship_dt,
        "delivery_date": delivery_dt,
        "customer_id": customer_id,
        "product_id": prod["product_id"].values[prod_idx],
        "region_id": region_id,
        "channel": channels,
        "quantity": quantity.astype(int),
        "unit_price": unit_price,
        "discount_amount": discount_amount,
        "shipping_cost": shipping_cost,
        "order_status": order_status,
        "delivery_status": delivery_status,
        "delivery_hours": delivery_hours,
        "customer_rating": rating,
    })
    df.loc[cancelled, ["ship_date", "delivery_date", "delivery_hours"]] = pd.NaT, pd.NaT, np.nan
    df = df.sort_values("order_date", kind="stable").reset_index(drop=True)
    df.insert(0, "order_id", [f"SO{i:07d}" for i in range(1, len(df) + 1)])
    df["order_date"] = df["order_date"].dt.date
    for c in ["ship_date", "delivery_date"]:
        df[c] = df[c].dt.strftime("%Y-%m-%d %H:%M:%S")
    df["customer_rating"] = df["customer_rating"].astype("Int64")
    return df


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--orders", type=int, default=10_000)
    ap.add_argument("--customers", type=int, default=1_000)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "data")
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)

    dim_date = build_dim_date()
    dim_region = build_dim_region()
    dim_customer = build_dim_customer(rng, args.customers)
    dim_product = build_dim_product(rng)
    fact = build_fact_orders(rng, args.orders, dim_date, dim_customer, dim_product, dim_region)

    out = {
        "dim_date": dim_date.assign(date=dim_date["date"].dt.date),
        "dim_region": dim_region,
        "dim_customer": dim_customer,
        "dim_product": dim_product,
        "fact_orders": fact,
    }
    for name, df in out.items():
        path = args.out / f"{name}.csv"
        df.to_csv(path, index=False, encoding="utf-8-sig")
        print(f"  {name:<14} {len(df):>7,} rows  ->  {path}")
    print("Done. Next: python scripts/validate_data.py")


if __name__ == "__main__":
    main()

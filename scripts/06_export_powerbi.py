# Write the Power BI model tables to powerbi/data/ (gitignored: fact_order and dim_buyer are row level)
# and print the values the report must show.
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "data" / "processed", ROOT / "powerbi" / "data"
OUT.mkdir(parents=True, exist_ok=True)
END = pd.Timestamp("2011-12-09")
c = pd.read_csv(DATA / "clean_lines.csv", parse_dates=["line_time"], dtype={"invoice": str, "stock_code": str})
health = pd.read_csv(DATA / "sql_01_revenue_health.csv")
cohorts = pd.read_csv(DATA / "sql_02_cohort_retention.csv")
rfm = pd.read_csv(DATA / "sql_03_rfm.csv")
returns = pd.read_csv(DATA / "sql_04_returns.csv")
pareto = pd.read_csv(DATA / "sql_05_returns_pareto.csv")

# ---- orders: one row per sale invoice with a buyer (same rule as the SQL view) ----
sale = c[(c.line_type == "sale") & c.buyer_id.notna()]
o = sale.groupby("invoice").agg(buyer_id=("buyer_id", "first"), time=("line_time", "min"), value=("revenue", "sum"),
                                country=("country", "first")).reset_index()
o["buyer_id"] = o.buyer_id.astype(int)
o["order_date"] = o.time.dt.normalize()
o["order_month"] = o.time.dt.strftime("%Y-%m")
fact_order = o[["invoice", "buyer_id", "order_date", "order_month", "value"]].rename(columns={"invoice": "order_id"})

# ---- buyers: first order, 90-day return, RFM segment ----
o["first_day"] = o.groupby("buyer_id").order_date.transform("min")
first = o[o.order_date == o.first_day].sort_values("time").groupby("buyer_id").agg(
    first_day=("order_date", "first"), first_value=("value", "sum"), country=("country", "first"))
first["days_to_second"] = (o[o.order_date > o.first_day].groupby("buyer_id").order_date.min() - first.first_day).dt.days
first["cohort"] = first.first_day.dt.strftime("%Y-%m")
first["eligible90"] = ((first.first_day >= "2010-01-01") & (first.first_day < "2011-09-01")).astype(int)
first["back90"] = (first.days_to_second.le(90) & first.eligible90.eq(1)).astype(int)
first["back30"] = (first.days_to_second.le(30) & first.eligible90.eq(1)).astype(int)
elig = first.eligible90 == 1
first["value_fifth"] = None
first.loc[elig, "value_fifth"] = pd.qcut(first.loc[elig, "first_value"], 5,
                                         labels=["1 lowest", "2", "3", "4", "5 highest"]).astype(str)
first["market"] = np.where(first.country == "United Kingdom", "UK", "Other countries")

b = o.groupby("buyer_id").agg(orders=("value", "size"), revenue=("value", "sum"), last=("time", "max"))
b["recency_days"] = (pd.Timestamp("2011-12-10") - b["last"].dt.normalize()).dt.days


def score(x):  # percent rank, ties share a score (same as sql/00_schema.sql)
    pr = (x.rank(method="min") - 1) / (len(x) - 1)
    return np.minimum(5, np.floor(5 * pr).astype(int) + 1)


r, f = score(-b.recency_days), score(b.orders)
b["segment"] = np.select([(r >= 4) & (f >= 4), (r >= 3) & (f >= 3), r >= 4, r == 3, f >= 3],
                         ["Champions", "Loyal", "New or promising", "Cooling", "At risk"], default="Lost")
ORDER = ["Champions", "Loyal", "At risk", "New or promising", "Cooling", "Lost"]  # display order in the report
b["segment_rank"] = b.segment.map({seg: i for i, seg in enumerate(ORDER, 1)})
dim_buyer = first.join(b[["orders", "revenue", "recency_days", "segment", "segment_rank"]]).reset_index()[[
    "buyer_id", "segment", "segment_rank", "market", "country", "cohort", "first_value", "value_fifth", "eligible90", "back90", "back30",
    "days_to_second", "orders", "revenue", "recency_days"]]

# ---- cohort activity: one row per buyer and month with an order ----
act = o[["buyer_id", "order_month"]].drop_duplicates().merge(dim_buyer[["buyer_id", "cohort"]], on="buyer_id")
to_n = lambda m: int(m[:4]) * 12 + int(m[5:])
act["months_since"] = act.order_month.map(to_n) - act.cohort.map(to_n)
fact_cohort_buyer = act[["buyer_id", "months_since"]]

# ---- months and products ----
nobuyer = c[(c.line_type == "sale") & c.buyer_id.isna()].groupby("order_month").revenue.sum()
fact_month = health[["order_month", "sale_revenue", "new_buyers", "returning_buyers"]].merge(
    returns[["order_month", "cancelled_value", "same_day_reversal_value"]], on="order_month")
fact_month["revenue_no_buyer"] = fact_month.order_month.map(nobuyer).round(0)
dim_month = pd.DataFrame({"order_month": health.order_month, "month_start": pd.to_datetime(health.order_month + "-01"),
                          "year": health.order_month.str[:4],
                          "partial": np.where(health.partial_month, "Partial (9 days)", "Full month")})
fact_cancel_product = pareto[["rank", "stock_code", "description", "cancelled_value", "same_day_reversal_value"]].copy()
fact_cancel_product["description"] = fact_cancel_product.description.str.strip().str.capitalize()
fact_cancel_product["top10"] = np.where(fact_cancel_product["rank"] <= 10, "Top 10", "Other")

# ---- the tables must agree with the SQL results ----
assert (dim_buyer.segment.value_counts().sort_index() == rfm.set_index("segment").buyers.sort_index()).all()
sizes = cohorts.query("months_since == 0").set_index("cohort").cohort_size
assert (dim_buyer.cohort.value_counts().sort_index() == sizes.sort_index()).all()
active = fact_cohort_buyer.merge(dim_buyer[["buyer_id", "cohort"]]).groupby(["cohort", "months_since"]).size()
assert (active == cohorts.set_index(["cohort", "months_since"]).active_buyers.sort_index()).all()
mo = fact_order.groupby("order_month").agg(orders=("order_id", "size"), buyers=("buyer_id", "nunique"))
assert (mo.orders == health.set_index("order_month").orders).all() and (mo.buyers == health.set_index("order_month").active_buyers).all()
assert dim_buyer.eligible90.sum() == 4273 and dim_buyer.back90.sum() == 1740 and len(fact_month) == 25

tables = {"dim_month": dim_month, "fact_month": fact_month, "fact_order": fact_order, "dim_buyer": dim_buyer,
          "fact_cohort_buyer": fact_cohort_buyer, "fact_cancel_product": fact_cancel_product}
for name, df in tables.items():
    df.to_csv(OUT / f"{name}.csv", index=False, date_format="%Y-%m-%d")
    print(f"{name}.csv: {len(df):,} rows")

# ---- values the report must show (no slicer selected unless stated) ----
pct = lambda a, b_: round(100 * a / b_, 1)
e = dim_buyer[dim_buyer.eligible90 == 1]
print("\nexpected values")
print(f"sale revenue {fact_month.sale_revenue.sum():,.0f} | no buyer {pct(fact_month.revenue_no_buyer.sum(), fact_month.sale_revenue.sum())}% | "
      f"orders {len(fact_order):,} | buyers {fact_order.buyer_id.nunique():,} | avg order {fact_order.value.mean():.0f}")
for y in ("2010", "2011"):
    m = fact_month[fact_month.order_month.str[:4] == y]
    print(f"{y}: sale revenue {m.sale_revenue.sum():,.0f}, buyers {fact_order[fact_order.order_month.str[:4] == y].buyer_id.nunique():,}")
print(f"first-time buyers {len(e):,} | back in 90 days {pct(e.back90.sum(), len(e))}% | in 30 days {pct(e.back30.sum(), len(e))}%")
print("back in 90 days by value fifth:", e.groupby("value_fifth").back90.mean().mul(100).round(1).to_dict())
print("back in 90 days by market:", e.groupby("market").back90.mean().mul(100).round(1).to_dict())
print("UK only buyers:", (dim_buyer.market == "UK").sum(), "| segments:",
      dim_buyer.groupby("segment").agg(n=("buyer_id", "size"), rev=("revenue", "sum")).assign(
          pct_rev=lambda d: (100 * d.rev / d.rev.sum()).round(1)).pct_rev.to_dict())
print(f"cancelled {fact_month.cancelled_value.sum():,.0f} = {pct(fact_month.cancelled_value.sum(), fact_month.sale_revenue.sum())}% of sales | "
      f"same-day {pct(fact_month.same_day_reversal_value.sum(), fact_month.cancelled_value.sum())}%")
print("retention month 1, cohort 2010-01:", cohorts.query("cohort == '2010-01' and months_since == 1").retention_pct.iloc[0])

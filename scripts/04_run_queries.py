# Run the SQL files, save the aggregate results, and cross-check them against pandas on the clean file.
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
engine = create_engine("postgresql+psycopg2://postgres@localhost:5432/retail_db")

with engine.connect() as conn:  # the views come from sql/00_schema.sql, loaded by 03_load_db.py
    results = {}
    for sql in sorted((ROOT / "sql").glob("0[1-9]_*.sql")):
        df = pd.read_sql(text(sql.read_text()), conn)
        # these outputs are committed: aggregates only, never a buyer or an invoice
        assert not {"buyer_id", "invoice", "Customer ID"} & set(df.columns)
        assert len(df) <= 400, (sql.name, len(df))  # 25 cohorts x months is 325 rows
        df.to_csv(OUT / f"sql_{sql.stem}.csv", index=False)
        results[sql.stem] = df
        print(f"{sql.name}: {len(df)} rows")

for name in results:
    print(f"\n-- {name}\n" + results[name].head(40).to_string(index=False))

# ---- cross-checks with pandas ----
c = pd.read_csv(OUT / "clean_lines.csv", parse_dates=["line_time"], dtype={"invoice": str, "stock_code": str})
sale = c[(c.line_type == "sale") & c.buyer_id.notna()]
orders = sale.groupby("invoice").agg(buyer=("buyer_id", "first"), time=("line_time", "min"), value=("revenue", "sum"))
orders["month"] = orders.time.dt.strftime("%Y-%m")

# 1. active buyers and orders in one month
h = results["01_revenue_health"].set_index("order_month")
m = orders[orders.month == "2010-06"]
assert h.loc["2010-06", "active_buyers"] == m.buyer.nunique() and h.loc["2010-06", "orders"] == len(m)

# 2. a cohort retention rate: buyers whose first order is in 2010-01 and who order again in 2010-02
first = orders.groupby("buyer").month.min()
cohort = first[first == "2010-01"].index
back = orders[(orders.buyer.isin(cohort)) & (orders.month == "2010-02")].buyer.nunique()
r = results["02_cohort_retention"].query("cohort == '2010-01' and months_since == 1").iloc[0]
assert r.cohort_size == len(cohort) and r.active_buyers == back
assert abs(r.retention_pct - 100 * back / len(cohort)) <= 0.05
later = orders[(orders.buyer.isin(cohort)) & (orders.month > "2010-01")].buyer.nunique()
never = results["02_cohort_retention"].query("cohort == '2010-01'").never_returned_pct.iloc[0]
assert abs(never - 100 * (len(cohort) - later) / len(cohort)) <= 0.05

# 3. every RFM segment size, scored again in pandas (percent rank, ties share a score)
b = orders.groupby("buyer").agg(freq=("value", "size"), money=("value", "sum"), last=("time", "max"))
b["recency"] = (pd.Timestamp("2011-12-10") - b["last"].dt.normalize()).dt.days


def score(x):
    pr = (x.rank(method="min") - 1) / (len(x) - 1)
    return np.minimum(5, np.floor(5 * pr).astype(int) + 1)


b["r"], b["f"] = score(-b.recency), score(b.freq)
b["segment"] = np.select(
    [(b.r >= 4) & (b.f >= 4), (b.r >= 3) & (b.f >= 3), b.r >= 4, b.r == 3, b.f >= 3],
    ["Champions", "Loyal", "New or promising", "Cooling", "At risk"], default="Lost")
sql_seg = results["03_rfm"].set_index("segment")
assert (b.segment.value_counts().sort_index() == sql_seg.buyers.sort_index()).all() and len(sql_seg) == 6
assert b.groupby("segment").money.sum().sub(sql_seg.revenue).abs().max() <= 3

# 4. total cancelled value, and the monthly figures add up to it
cancel_total = -c[c.line_type == "cancel"].revenue.sum()
assert abs(results["04_returns"].cancelled_value.sum() - cancel_total) <= 15, (results["04_returns"].cancelled_value.sum(), cancel_total)
assert abs(results["05_returns_pareto"].eval("cancelled_value").sum() - cancel_total) < cancel_total  # top 100 of all products
print(f"\ncross-check ok: June 2010 buyers {m.buyer.nunique()}, 2010-01 cohort {len(cohort)} buyers with {back} back in 2010-02 "
      f"({100 * back / len(cohort):.1f}%), 6 RFM segments match, cancelled value {cancel_total:,.0f}")

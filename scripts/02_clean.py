"""Clean Online Retail II into one tidy line table.

Run: python scripts/02_clean.py
Writes data/processed/clean_lines.csv (gitignored, about a million rows).
Every decision is explained in decision_log.md.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw" / "online_retail_ii.csv", ROOT / "data" / "processed" / "clean_lines.csv"

# lines that are not merchandise: postage, fees, adjustments, samples, vouchers, tests
SERVICE = {"POST", "DOT", "M", "C2", "C3", "D", "S", "B", "BANK CHARGES", "ADJUST", "ADJUST2", "AMAZONFEE",
           "CRUK", "GIFT", "TEST001", "TEST002"}

df = pd.read_csv(RAW, parse_dates=["InvoiceDate"], dtype={"Invoice": str, "StockCode": str})
n_raw = len(df)
assert n_raw == 1067371
df["revenue"] = df.Quantity * df.Price
raw_revenue = df.revenue.sum()

# the two sheets share 1 to 9 December 2010: keep the later sheet's copy
first_sheet, second_sheet = sorted(df.sheet.unique())
overlap_start = df.loc[df.sheet == second_sheet, "InvoiceDate"].min()
in_overlap = (df.sheet == first_sheet) & (df.InvoiceDate >= overlap_start)
cols = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Customer ID", "Country"]
a = df[in_overlap][cols].sort_values(cols).reset_index(drop=True)
b = df[(df.sheet == second_sheet) & (df.InvoiceDate <= df.loc[df.sheet == first_sheet, "InvoiceDate"].max())][cols]
assert a.equals(b.sort_values(cols).reset_index(drop=True)), "overlap rows differ between the sheets"
n_overlap, overlap_revenue = int(in_overlap.sum()), df.revenue[in_overlap].sum()
df = df[~in_overlap].reset_index(drop=True)

# one mutually exclusive line type, in this order
code = df.StockCode.str.upper()
df["line_type"] = "sale"
df.loc[df.Invoice.str.startswith("C"), "line_type"] = "cancel"
df.loc[df.Price <= 0, "line_type"] = "zero price"
df.loc[code.isin(SERVICE) | code.str.startswith("GIFT_"), "line_type"] = "service"
df["no_buyer"] = df["Customer ID"].isna()
# the same line twice in one invoice: kept, flagged (first copy is not flagged)
df["repeat_line"] = df.duplicated(subset=cols, keep="first")

out = pd.DataFrame({
    "invoice": df.Invoice, "line_time": df.InvoiceDate, "order_month": df.InvoiceDate.dt.strftime("%Y-%m"),
    "stock_code": df.StockCode, "description": df.Description, "quantity": df.Quantity, "price": df.Price,
    "revenue": df.revenue, "buyer_id": df["Customer ID"].astype("Int64"), "country": df.Country, "sheet": df.sheet,
    "line_type": df.line_type, "no_buyer": df.no_buyer, "repeat_line": df.repeat_line,
})

# checks
assert len(out) == n_raw - n_overlap
assert abs(out.revenue.sum() - (raw_revenue - overlap_revenue)) < 0.01
assert (out[out.line_type == "sale"].quantity > 0).all() and (out[out.line_type == "sale"].price > 0).all()
assert (out[out.line_type == "cancel"].quantity < 0).all() and (out[out.line_type == "cancel"].price > 0).all()
assert out.line_type.isin(["sale", "cancel", "zero price", "service"]).all()
assert (out[out.line_type == "zero price"].price == 0).all()
assert out.buyer_id.dropna().between(10000, 99999).all()

print(f"raw rows {n_raw:,} -> overlap rows removed {n_overlap:,} (revenue {overlap_revenue:,.0f}) -> clean rows {len(out):,}")
print(f"net revenue: raw {raw_revenue:,.0f} -> clean {out.revenue.sum():,.0f}")
t = out.groupby("line_type").agg(rows=("invoice", "size"), revenue=("revenue", "sum"), invoices=("invoice", "nunique"),
                                 no_buyer=("no_buyer", "sum"))
t["share_of_net_revenue_%"] = 100 * t.revenue / out.revenue.sum()
print(t.round(1).to_string())
sales = out[out.line_type == "sale"]
print(f"\nsale lines {len(sales):,}, sale revenue {sales.revenue.sum():,.0f}, of which without buyer "
      f"{sales.revenue[sales.no_buyer].sum():,.0f} ({100 * sales.revenue[sales.no_buyer].sum() / sales.revenue.sum():.1f}%)")
print(f"buyers with at least one sale line: {sales.buyer_id.nunique():,} | buyers in the file: {out.buyer_id.nunique():,}")
print(f"sale invoices: {sales.invoice.nunique():,}, with a buyer: {sales[~sales.no_buyer].invoice.nunique():,}")
print(f"repeat lines flagged: {int(out.repeat_line.sum()):,} | by line type: {out[out.repeat_line].line_type.value_counts().to_dict()} "
      f"| revenue {out.revenue[out.repeat_line].sum():,.0f}")
print(f"repeat sale lines revenue: {sales.revenue[sales.repeat_line].sum():,.0f} "
      f"({100 * sales.revenue[sales.repeat_line].sum() / sales.revenue.sum():.2f}% of sale revenue)")
cancels = out[out.line_type == "cancel"]
print(f"cancelled product lines {len(cancels):,}, value {-cancels.revenue.sum():,.0f} "
      f"({100 * -cancels.revenue.sum() / sales.revenue.sum():.1f}% of sale revenue), without buyer {int(cancels.no_buyer.sum()):,}")
print("service lines by code (rows, revenue):")
svc = out[out.line_type == "service"]
print(svc.groupby(svc.stock_code.str.upper()).revenue.agg(["size", "sum"]).sort_values("sum").round(0).head(6).to_string())
print(svc.groupby(svc.stock_code.str.upper()).revenue.agg(["size", "sum"]).sort_values("sum").round(0).tail(3).to_string())
print("months in the data:", out.order_month.min(), "to", out.order_month.max(), "| lines in 2011-12:", int((out.order_month == "2011-12").sum()),
      "| last day:", out.line_time.max().date())

OUT.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(OUT, index=False)
print("saved", OUT.name, f"({OUT.stat().st_size / 1e6:.0f} MB)")

"""Profile the Online Retail II data before cleaning.

Run: python scripts/01_profile.py
"""
from pathlib import Path

import pandas as pd

CSV = Path(__file__).resolve().parents[1] / "data" / "raw" / "online_retail_ii.csv"
df = pd.read_csv(CSV, parse_dates=["InvoiceDate"], dtype={"Invoice": str, "StockCode": str})
df["revenue"] = df.Quantity * df.Price
total_rows, total_revenue = len(df), df.revenue.sum()


def section(title):
    print(f"\n=== {title} ===")


def row_share(mask, label):
    print(f"{label}: {int(mask.sum()):,} rows ({100 * mask.mean():.2f}%), revenue {df.revenue[mask].sum():,.0f} "
          f"({100 * df.revenue[mask].sum() / total_revenue:.2f}% of net)")


section("1. Shape")
print(f"rows {total_rows:,}, columns {list(df.columns)}")
assert total_rows == 1067371, total_rows  # row count published on the UCI page
print("rows per sheet:", df.sheet.value_counts().to_dict())
print(f"date range: {df.InvoiceDate.min()} to {df.InvoiceDate.max()}")
for s, d in df.groupby("sheet"):
    print(f"  {s}: {d.InvoiceDate.min()} to {d.InvoiceDate.max()}")

section("2. Overlap between the two sheets")
a, b = (d.drop(columns="sheet") for _, d in df.groupby("sheet"))
both = a.merge(b.drop_duplicates(), how="inner")
print(f"rows of the first sheet that also appear in the second: {len(both):,}")
d0, d1 = (d.InvoiceDate for _, d in df.groupby("sheet"))
print(f"invoice dates in both sheets: {sorted(set(d0.dt.date) & set(d1.dt.date))[:3]} ...")

section("3. Missing values")
print(df.drop(columns="revenue").isna().sum().to_string())

section("4. Buyers, invoices, countries")
print(f"distinct Customer ID: {df['Customer ID'].nunique():,}")
print(f"distinct invoices: {df.Invoice.nunique():,}")
print(f"distinct stock codes: {df.StockCode.nunique():,}")
print(f"countries: {df.Country.nunique()}, top: {df.Country.value_counts().head(5).to_dict()}")
print(f"net revenue (quantity x price, all rows): {total_revenue:,.0f}")

section("5. Rows that need a decision")
row_share(df["Customer ID"].isna(), "no Customer ID")
cancelled = df.Invoice.str.startswith("C")
row_share(cancelled, "cancelled invoices (start with C)")
print("  cancelled rows with positive quantity:", int((cancelled & (df.Quantity > 0)).sum()))
row_share((df.Quantity < 0) & ~cancelled, "negative quantity, not a C invoice")
row_share(df.Quantity == 0, "zero quantity")
row_share(df.Price == 0, "zero price")
row_share(df.Price < 0, "negative price")
print("  Invoice values not starting with a digit or C:", sorted({i[0] for i in df.Invoice if not i[0].isdigit()}))
service = df.StockCode.str.upper().str.match(r"^(POST|DOT|M|BANK CHARGES|AMAZONFEE|ADJUST\d*|C2|CRUK|S|B|D|PADS|TEST\d+|GIFT.*|SP1002)$")
row_share(service, "service stock codes (postage, manual, fees, adjustments, gift cards)")
print("  service codes by rows:", df.StockCode[service].str.upper().value_counts().head(12).to_dict())
dup = df.duplicated(subset=["Invoice", "StockCode", "Quantity", "InvoiceDate", "Price", "Customer ID"], keep="first")
row_share(dup, "duplicate lines (same invoice, item, quantity, time, price, buyer; first kept)")
print("exact duplicate rows ignoring the sheet column:", int(df.drop(columns="sheet").duplicated().sum()))

section("6. Value ranges")
print(df[["Quantity", "Price", "revenue"]].describe().round(2).to_string())
print("largest single line revenue:", df.revenue.max().round(0), "| smallest:", df.revenue.min().round(0))

section("7. Buyers with an order, by month (rows with a buyer, not cancelled)")
sold = df[df["Customer ID"].notna() & ~cancelled & (df.Quantity > 0)]
print(sold.groupby(sold.InvoiceDate.dt.to_period("M"))["Customer ID"].nunique().to_string())
print("last day of data:", df.InvoiceDate.max().date(), "| invoices on that last month's days:",
      df[df.InvoiceDate >= "2011-12-01"].Invoice.nunique())

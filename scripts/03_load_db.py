# Load the clean line table into PostgreSQL with COPY (a million rows). The password comes from pgpass.conf.
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "processed" / "clean_lines.csv"
engine = create_engine("postgresql+psycopg2://postgres@localhost:5432/retail_db")

with engine.begin() as conn:
    conn.exec_driver_sql((ROOT / "sql" / "00_schema.sql").read_text())

raw = engine.raw_connection()
try:
    with raw.cursor() as cur, CSV.open(encoding="utf-8") as f:
        cur.copy_expert("COPY lines FROM STDIN WITH (FORMAT csv, HEADER true)", f)
    raw.commit()
finally:
    raw.close()

# COPY leaves no statistics behind, and without them the planner picks very slow plans
with engine.begin() as conn:
    conn.exec_driver_sql("ANALYZE lines")

# the database must hold exactly what the CSV holds
c = pd.read_csv(CSV, usecols=["line_type", "revenue", "buyer_id"])
with engine.connect() as conn:
    rows = conn.execute(text("SELECT COUNT(*) FROM lines")).scalar()
    revenue = conn.execute(text("SELECT SUM(revenue) FROM lines")).scalar()
    by_type = dict(conn.execute(text("SELECT line_type, COUNT(*) FROM lines GROUP BY 1")).all())
    buyers = conn.execute(text("SELECT COUNT(DISTINCT buyer_id) FROM lines")).scalar()
assert rows == len(c) == 1044848
assert abs(float(revenue) - c.revenue.sum()) < 1, (revenue, c.revenue.sum())
assert by_type == c.line_type.value_counts().to_dict()
assert buyers == c.buyer_id.nunique()
print(f"lines: {rows:,} rows, net revenue {float(revenue):,.0f}, buyers {buyers:,}, by type {by_type}")

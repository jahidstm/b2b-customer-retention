# Build excel/Retention_Action_Plan.xlsx from the SQL aggregates. clean_lines.csv is read only to work out the
# 90-day return rate per cohort and the scenario inputs; the workbook holds no buyer or invoice.
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
rfm = pd.read_csv(DATA / "sql_03_rfm.csv")
cohorts = pd.read_csv(DATA / "sql_02_cohort_retention.csv")
health = pd.read_csv(DATA / "sql_01_revenue_health.csv")
returns = pd.read_csv(DATA / "sql_04_returns.csv")
pareto = pd.read_csv(DATA / "sql_05_returns_pareto.csv")

# ---- 90-day return per cohort and scenario inputs, from the clean lines (same definition as the notebook) ----
c = pd.read_csv(DATA / "clean_lines.csv", parse_dates=["line_time"], dtype={"invoice": str, "stock_code": str})
sale = c[(c.line_type == "sale") & c.buyer_id.notna()]
o = sale.groupby("invoice").agg(buyer=("buyer_id", "first"), time=("line_time", "min"), value=("revenue", "sum"))
o["day"] = o.time.dt.normalize()
o["first_day"] = o.groupby("buyer").day.transform("min")
b = o[o.day == o.first_day].groupby("buyer").agg(first_day=("day", "first"))
b["gap"] = (o[o.day > o.first_day].groupby("buyer").day.min() - b.first_day).dt.days
b["ret90"] = b.gap.le(90)
b["cohort"] = b.first_day.dt.strftime("%Y-%m")
new = b[(b.first_day >= "2010-01-01") & (b.first_day < "2011-09-01")]
cohort90 = new.groupby("cohort").ret90.agg(["sum", "size"])
assert len(new) == 4273 and new.ret90.sum() == 1740  # notebook figures

END = pd.Timestamp("2011-12-09")
year = b[(b.first_day >= "2010-01-01") & (b.first_day <= END - pd.Timedelta(days=365))]
o2 = o[o.buyer.isin(year.index) & (o.day > o.first_day) & (o.day <= o.first_day + pd.Timedelta(days=365))]
next_year = o2.groupby("buyer").value.sum().reindex(year.index).fillna(0)
worth_back, worth_not = next_year[year.ret90].mean(), next_year[~year.ret90].mean()
assert len(year) == 3334 and round(worth_back) == 2054 and round(worth_not) == 435

new_per_year = int(health[(health.order_month >= "2010-09") & (health.order_month <= "2011-08")].new_buyers.sum())
revenue_year = float(health[(health.order_month >= "2010-12") & (health.order_month <= "2011-11")].sale_revenue.sum())
cancel_total = float(returns.cancelled_value.sum())

BOLD, TITLE = Font(bold=True), Font(bold=True, size=14)
HEAD, INPUT = PatternFill("solid", fgColor="D9E1F2"), PatternFill("solid", fgColor="FFF2CC")
WRAP = Alignment(wrap_text=True, vertical="top")
WHOLE, ONE = "#,##0", "0.0"

ACTION = {
    "Champions": "Protect. Give each a named contact and early access to new lines. Do not discount: they already buy.",
    "Loyal": "Grow. Offer bundles and volume steps that lift order size, and watch for a slipping gap between orders.",
    "At risk": "Win back first. A phone call or a personal offer. These buyers once ordered often and are worth about the same each as Loyal.",
    "Lost": "Low priority. A cheap automatic email or none at all: 28% of buyers, 4% of revenue.",
    "New or promising": "Get the second order. Follow up after the first order; returning buyers wait a median of 74 days.",
    "Cooling": "Remind before they become At risk: a reorder reminder around day 60 to 90 since the last order.",
}
assert set(ACTION) == set(rfm.segment)


def header(ws, row, labels, widths=None):
    for col, text in enumerate(labels, 1):
        cell = ws.cell(row, col, text)
        cell.font, cell.fill, cell.alignment = BOLD, HEAD, WRAP
        if widths:
            ws.column_dimensions[cell.column_letter].width = widths[col - 1]


wb = Workbook()
wb.remove(wb.active)

# ---------- Action plan ----------
ap = wb.create_sheet("Action plan")
ap["A1"], ap["A1"].font = "Which buyers to keep: one action per segment", TITLE
ap["A2"] = ("Online wholesaler, UK, December 2009 to 9 December 2011. Segments come from recency and frequency; "
            "the actions are my suggestions, not results.")
header(ap, 4, ["Segment", "Buyers", "% of buyers", "Revenue", "% of buyer revenue", "Revenue per buyer",
               "Median days since last order", "Median orders", "Suggested action"],
       [28, 9, 10, 13, 12, 12, 13, 10, 90])
ap.row_dimensions[4].height = 45
first, last = 5, 4 + len(rfm)
total = last + 1
for r, rec in enumerate(rfm.itertuples(index=False), first):
    ap.cell(r, 1, rec.segment).font = BOLD
    ap.cell(r, 2, rec.buyers)
    ap.cell(r, 3, f"=100*B{r}/B${total}")
    ap.cell(r, 4, rec.revenue)
    ap.cell(r, 5, f"=100*D{r}/D${total}")
    ap.cell(r, 6, f"=D{r}/B{r}")
    ap.cell(r, 7, rec.median_recency_days)
    ap.cell(r, 8, rec.median_orders)
    ap.cell(r, 9, ACTION[rec.segment]).alignment = Alignment(wrap_text=True, vertical="center")
    ap.row_dimensions[r].height = 32
ap.cell(total, 1, "All buyers").font = BOLD
ap.cell(total, 2, f"=SUM(B{first}:B{last})")
ap.cell(total, 4, f"=SUM(D{first}:D{last})")
ap.cell(total, 3, f"=SUM(C{first}:C{last})")
ap.cell(total, 5, f"=SUM(E{first}:E{last})")
ap.cell(total, 6, f"=D{total}/B{total}")
for r in range(first, total + 1):
    for col, fmt in [(2, WHOLE), (3, ONE), (4, WHOLE), (5, ONE), (6, WHOLE)]:
        ap.cell(r, col).number_format = fmt
    for col in range(1, 9):
        ap.cell(r, col).alignment = Alignment(horizontal="right" if col > 1 else "left", vertical="center")
ap.conditional_formatting.add(f"E{first}:E{last}", DataBarRule(start_type="num", start_value=0, end_type="num",
                                                               end_value=100, color="2A78D6"))
ap.cell(total + 1, 1, "Revenue is quantity x price on sale lines, before cost. Buyers with no Customer ID (13.1% of sale revenue) are not in this table.")

look = total + 4
ap.cell(look, 1, "Look up a segment").font = TITLE
ap.cell(look + 1, 1, "Pick a segment").font = BOLD
pick_cell = ap.cell(look + 1, 2, "At risk")
pick_cell.fill, pick_cell.font = INPUT, BOLD
ap.merge_cells(start_row=look + 1, start_column=2, end_row=look + 1, end_column=3)
dv = DataValidation(type="list", formula1=f"=$A${first}:$A${last}", allow_blank=False)
ap.add_data_validation(dv)
dv.add(f"B{look + 1}")
rng = lambda col: f"${col}${first}:${col}${last}"
for r, (label, col, fmt) in enumerate([("Buyers", "B", WHOLE), ("% of buyers", "C", ONE), ("% of buyer revenue", "E", ONE),
                                       ("Revenue per buyer", "F", WHOLE), ("Median days since last order", "G", WHOLE)],
                                      look + 2):
    ap.cell(r, 1, label)
    cell = ap.cell(r, 2, f"=_xlfn.XLOOKUP($B${look + 1},{rng('A')},{rng(col)})")
    cell.number_format = fmt
    cell.alignment = Alignment(horizontal="right")
ap.cell(look + 7, 1, "Action").alignment = Alignment(vertical="center")
ap.cell(look + 7, 2, f"=_xlfn.XLOOKUP($B${look + 1},{rng('A')},{rng('I')})").alignment = Alignment(wrap_text=True, vertical="center")
ap.merge_cells(start_row=look + 7, start_column=2, end_row=look + 7, end_column=9)
ap.row_dimensions[look + 7].height = 32
ap.freeze_panes = "B5"

# ---------- Cohorts ----------
co = wb.create_sheet("Cohorts")
co["A1"], co["A1"].font = "Cohort retention: share of each cohort ordering again", TITLE
co["A2"] = ("A cohort is the buyers whose first order was in that month. Cells are % of the cohort with an order that many months "
            "later; empty = not observed yet. 2009-12 is buyers already active when the data starts. 2011-11, month 1, covers only 9 days of December.")
co["A2"].alignment = WRAP
co.merge_cells("A2:P2")
co.row_dimensions[2].height = 45
months = list(range(1, 13))
header(co, 4, ["Cohort", "Buyers"] + [f"Month {m}" for m in months] + ["Back within 90 days, %", "Buyers in 90-day test"],
       [34, 9] + [8.5] * 12 + [14, 12])
co.row_dimensions[4].height = 45
heat = cohorts.pivot(index="cohort", columns="months_since", values="retention_pct")
size = cohorts.query("months_since == 0").set_index("cohort").cohort_size
shown = [m for m in heat.index if m <= "2011-11"]
for r, m in enumerate(shown, 5):
    co.cell(r, 1, m).font = BOLD
    co.cell(r, 2, int(size[m])).number_format = WHOLE
    for col, k in enumerate(months, 3):
        v = heat.loc[m, k] if k in heat.columns else np.nan
        if not pd.isna(v):
            co.cell(r, col, float(v)).number_format = ONE
    if m in cohort90.index:
        co.cell(r, 15, f"=100*{int(cohort90.loc[m, 'sum'])}/{int(cohort90.loc[m, 'size'])}").number_format = ONE
        co.cell(r, 16, int(cohort90.loc[m, "size"])).number_format = WHOLE
last_co = 4 + len(shown)
co.conditional_formatting.add(f"C5:N{last_co}", ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF",
                                                              end_type="num", end_value=40, end_color="2A78D6"))
co.conditional_formatting.add(f"O5:O{last_co}", ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF",
                                                              end_type="num", end_value=60, end_color="00B894"))
co.cell(last_co + 2, 1, "Average, cohorts 2010-01 to 2011-10").font = BOLD
r1, r2 = 5 + shown.index("2010-01"), 5 + shown.index("2011-10")
co.cell(last_co + 2, 3, f"=AVERAGE(C{r1}:C{r2})").number_format = ONE
co.cell(last_co + 3, 1, "Back within 90 days, 2010-01 to 2011-08").font = BOLD
co.cell(last_co + 3, 15, f"=100*SUMPRODUCT(O{r1}:O{5 + shown.index('2011-08')}/100,P{r1}:P{5 + shown.index('2011-08')})/SUM(P{r1}:P{5 + shown.index('2011-08')})").number_format = ONE
co.cell(last_co + 5, 1, "Compare cohorts on the 90-day column, not on 'never returned': older cohorts have had longer to come back. "
                        "The 90-day test covers first orders from January 2010 to August 2011 only.")
co.freeze_panes = "C5"

# ---------- Returns Pareto ----------
rp = wb.create_sheet("Returns Pareto")
rp["A1"], rp["A1"].font = "Cancelled value by product: top 100", TITLE
rp["A2"] = ("Cancelled value = product lines on cancellation invoices. A same-day reversal undoes an order the same buyer placed "
            "earlier that day, so it is closer to an ordering mistake than a return.")
header(rp, 4, ["Rank", "Stock code", "Product", "Units cancelled", "Cancelled value", "% of all cancelled value",
               "Cumulative %", "of which same-day reversal"], [7, 11, 40, 11, 12, 12, 12, 14])
rp.row_dimensions[4].height = 45
rp["J4"], rp["J4"].font = "All cancelled value", BOLD
rp["J5"] = cancel_total
rp["J5"].number_format = WHOLE
rp["J6"] = f"All products with a cancellation: {int(pareto.n_products.iloc[0]):,}"
rp.column_dimensions["J"].width = 24
rp_last = 4 + len(pareto)
for r, rec in enumerate(pareto.itertuples(index=False), 5):
    rp.cell(r, 1, rec.rank)
    rp.cell(r, 2, str(rec.stock_code))
    rp.cell(r, 3, rec.description)
    rp.cell(r, 4, rec.units_cancelled).number_format = WHOLE
    rp.cell(r, 5, rec.cancelled_value).number_format = WHOLE
    rp.cell(r, 6, f"=100*E{r}/$J$5").number_format = ONE
    rp.cell(r, 7, f"=SUM($F$5:F{r})").number_format = ONE
    rp.cell(r, 8, rec.same_day_reversal_value).number_format = WHOLE
rp.cell(rp_last + 2, 1, "Top 10 share").font = BOLD
rp.cell(rp_last + 2, 7, "=G14").number_format = ONE
rp.cell(rp_last + 3, 1, "Top 100 share").font = BOLD
rp.cell(rp_last + 3, 7, f"=G{rp_last}").number_format = ONE
rp.cell(rp_last + 4, 1, "Same-day reversal, share of the top 100").font = BOLD
rp.cell(rp_last + 4, 7, f"=100*SUM(H5:H{rp_last})/SUM(E5:E{rp_last})").number_format = ONE
rp.freeze_panes = "A5"
TOP = 20  # beyond this the bars are too thin to see; the table still holds 100
bars = BarChart()
bars.type, bars.title = "col", None
bars.add_data(Reference(rp, min_col=6, min_row=4, max_row=4 + TOP), titles_from_data=True)
bars.set_categories(Reference(rp, min_col=1, min_row=5, max_row=4 + TOP))
bars.series[0].graphicalProperties.solidFill = "2A78D6"
line = LineChart()
line.add_data(Reference(rp, min_col=7, min_row=4, max_row=4 + TOP), titles_from_data=True)
line.series[0].graphicalProperties.line.solidFill = "EB6834"
line.series[0].graphicalProperties.line.width = 28000
line.series[0].smooth = False
bars += line
bars.x_axis.title = bars.y_axis.title = None
bars.x_axis.delete = bars.y_axis.delete = False
bars.y_axis.scaling.min, bars.y_axis.scaling.max = 0, 60
bars.legend.position, bars.legend.overlay = "b", False
bars.height, bars.width = 10, 20
rp["J8"], rp["J8"].font = "Top 20 products by cancelled value: share per product and running total, % (x axis = rank)", BOLD
rp.add_chart(bars, "J9")

# ---------- Scenario ----------
sc = wb.create_sheet("Scenario")
sc["A1"], sc["A1"].font = "Rough scenario: keep more first-time buyers", TITLE
sc["A2"] = ("A rough sizing, not a forecast. Yellow cells are inputs: change them. It rests on a difference between two groups of buyers, "
            "which overstates what one extra returning buyer brings.")
sc["A2"].alignment = WRAP
sc.merge_cells("A2:D2")
sc.row_dimensions[2].height = 45
inputs = [
    ("First-time buyers per year", new_per_year, WHOLE, "Sep 2010 to Aug 2011, from the data"),
    ("Share who order again within 90 days, %", round(100 * new.ret90.mean(), 1), ONE, "4,273 first-time buyers, Jan 2010 to Aug 2011"),
    ("Keep this % more of them (X)", 10, ONE, "my example: 10% more returning buyers, e.g. 40.7% becomes 44.8%"),
    ("Next-year revenue of a buyer who returned, per buyer", round(worth_back), WHOLE, "3,334 buyers with a full year: mean"),
    ("Next-year revenue of a buyer who did not, per buyer", round(worth_not), WHOLE, "same buyers: mean"),
    ("Share of that gap caused by coming back, %", 50, ONE, "my guess: the two groups differ in other ways too"),
    ("Sale revenue in a year", round(revenue_year), WHOLE, "Dec 2010 to Nov 2011"),
]
header(sc, 4, ["Input", "Value", "Where it comes from"], [58, 16, 70])
for r, (label, v, fmt, src) in enumerate(inputs, 5):
    sc.cell(r, 1, label).font = BOLD
    cell = sc.cell(r, 2, v)
    cell.fill, cell.font, cell.number_format = INPUT, BOLD, fmt
    sc.cell(r, 3, src)
check = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0")
sc.add_data_validation(check)
check.add("B5:B11")
header(sc, 13, ["Result", "Value", "How"])
calc = [
    ("Buyers who return now", "=B5*B6/100", WHOLE, "first-time buyers x return share"),
    ("Extra buyers who return", "=B14*B7/100", WHOLE, "returning buyers x X"),
    ("Revenue gap per returning buyer", "=B8-B9", WHOLE, "returned minus did not return"),
    ("Extra revenue, low (25% of the gap)", "=B15*B16*0.25", WHOLE, "a quarter of the gap is caused by returning"),
    ("Extra revenue, best guess", "=B15*B16*B10/100", WHOLE, "uses the input above"),
    ("Extra revenue, high (all of the gap)", "=B15*B16", WHOLE, "upper bound, almost surely too high"),
    ("Best guess as % of yearly sale revenue", "=100*B18/B11", ONE, ""),
]
for r, (label, f, fmt, how) in enumerate(calc, 14):
    sc.cell(r, 1, label).font = BOLD if "best guess" in label else Font()
    sc.cell(r, 2, f).number_format = fmt
    sc.cell(r, 3, how)
sc["A22"] = ("The data shows that buyers who return are worth more; it cannot show that making a buyer return would bring the same money. "
             "Revenue is before cost.")
sc.column_dimensions["A"].width = 58

# ---------- Notes ----------
notes = wb.create_sheet("Notes")
notes.column_dimensions["A"].width = 120
for line_ in [
    "Source: Online Retail II, UCI Machine Learning Repository, dataset 502, https://archive.ics.uci.edu/dataset/502/online+retail+ii (CC BY 4.0, DOI 10.24432/C5CG6D).",
    "Citation: Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository. Downloaded 3 December 2026.",
    "A UK online wholesaler, 1 December 2009 to 9 December 2011. December 2011 has only 9 days. No currency is stated; I treat revenue as pounds.",
    "Revenue means quantity x price on sale lines, before cost. 13.1% of sale revenue has no Customer ID and is left out of every buyer figure.",
    "Segments: scores from recency (days since the last order, counted from 10 December 2011) and frequency (number of orders), by percent rank. The limits are my choice.",
    "'Back within 90 days' means a second order on a later day within 90 days of the first order day. It uses first orders from January 2010 to August 2011.",
    "This file holds aggregates only: no buyer, invoice or line level data. Cleaning and decisions: decision_log.md. Yellow cells are inputs.",
]:
    notes.append([line_])
    notes.cell(notes.max_row, 1).alignment = WRAP

for ws in wb.worksheets:
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
wb.active = 0

# nothing at buyer or invoice level may sit in the committed workbook
assert max(ws.max_row for ws in wb.worksheets) < 130
assert not any("buyer_id" in str(cell.value).lower() for ws in wb.worksheets for row in ws.iter_rows() for cell in row if cell.value)
(ROOT / "excel").mkdir(exist_ok=True)
wb.save(ROOT / "excel" / "Retention_Action_Plan.xlsx")
print("saved | sheets:", ", ".join(wb.sheetnames))
print(f"scenario defaults: new/yr {new_per_year}, return {100 * new.ret90.mean():.1f}%, worth {worth_back:.0f}/{worth_not:.0f}, revenue {revenue_year:,.0f}")

# Power BI report: layout spec

Open `powerbi/Retention.pbip` (Power BI Project format, so the report is stored as text files) and press
Refresh.

The model reads the CSV files written by `scripts/06_export_powerbi.py` into `powerbi/data/`. They are not in
the repository because `fact_order` and `dim_buyer` are row level (one row per order and per buyer). Run the
scripts in order to make them: `00_download.py`, `02_clean.py`, `03_load_db.py`, `04_run_queries.py`,
`06_export_powerbi.py`. The data source paths in Power Query are absolute: on another computer, change them in
Transform data -> Advanced editor, then Refresh.

## Model

| Table | Rows | One row per | Key |
|---|---|---|---|
| dim_month | 25 | calendar month, with `month_start` (date), `year` and `partial` | order_month |
| fact_month | 25 | month: sale revenue (with and without a buyer), new and returning buyers, cancelled value | |
| fact_order | 36,594 | order (sale invoice with a buyer) | |
| dim_buyer | 5,852 | buyer: RFM segment, market, cohort, first order, 90-day return flags | buyer_id |
| fact_cohort_buyer | 25,503 | buyer and month with an order (`months_since` the first order month) | |
| fact_cancel_product | 100 | product, top 100 by cancelled value | |

Relationships (many to one, single direction): `fact_month` and `fact_order` -> `dim_month` on `order_month`;
`fact_order` and `fact_cohort_buyer` -> `dim_buyer` on `buyer_id`. The Year slicer filters month and order
visuals; the Market slicer filters buyer and cohort visuals. `fact_cancel_product` covers the whole period and
is not filtered by either slicer.

`dim_buyer[segment]` is sorted by `segment_rank` (Champions, Loyal, At risk, New or promising, Cooling, Lost).
Because of that, the two share measures remove the filter on both columns; removing only `segment` makes every
segment show 100%.

## Formats

| Measures | Format |
|---|---|
| % Revenue No Buyer, Cancelled % of Sales, % Same-day Reversal, % of Buyers, % of Buyer Revenue, % Back in 90 Days, % Back in 30 Days, Retention % | Percentage, 1 decimal |
| Everything else (money, counts, medians) | Whole number with thousands separator |

25 measures in total; the DAX is in `measures.dax`.

## Check values (no slicer selected)

Every value below was read from the model through the local engine and matched against pandas on the same CSV
files: 625 checks, all equal.

| Measure | Value |
|---|---|
| Sale Revenue / % Revenue No Buyer | 19,700,955 / 13.1% |
| Orders / Active Buyers / Avg Order Value | 36,594 / 5,852 / 468 |
| First-time Buyers / % Back in 30 Days / % Back in 90 Days | 4,273 / 16.3% / 40.7% |
| % Back in 90 Days by first-order value fifth | 29.8 / 35.4 / 42.3 / 46.8 / 49.2 |
| % Back in 90 Days: UK / other countries | 40.6% / 42.0% |
| Champions: buyers, % of buyer revenue | 1,380, 68.1% |
| At risk: buyers, revenue per buyer, median days since last order | 713, 2,156, 366 |
| Retention %, cohort 2010-01, month 1 | 21.5% (all 325 cohort cells match `sql_02_cohort_retention.csv`) |
| Cancelled Value / Cancelled % of Sales / % Same-day Reversal | 719,694 / 3.7% / 47.3% |

Cancelled value is 719,694 here and 719,693 in the notebook: the monthly SQL output is rounded to whole pounds.

## Pages

1. **Revenue Health**: five cards, sale revenue by month, active buyers by month (returning and first order).
   Year slicer.
2. **Cohort Retention**: three cards, cohort heatmap (months 1 to 12 after the first order month, colour scale
   0 to 40%), 90-day return rate by first-order value fifth. Market slicer.
3. **RFM Segments**: four cards, share of buyers and of revenue per segment, segment profile table. Market slicer.
4. **Cancellations**: three cards, cancelled value by month split into same-day reversals and other
   cancellations, top 10 products. Year slicer.

The plan called page 4 "Returns & Cancellations"; it is "Cancellations" because the longer name did not fit
the side bar, and the data shows cancellation invoices, not confirmed returns.

Every page has the side bar used in my earlier reports (page buttons and "Clear all slicers") and a "How to
read this" note with the source. Colours: blue `#2A78D6`, aqua `#00B894`, orange `#EB6834`.

Screenshots: `images/pbi_1_revenue_health.png` to `images/pbi_4_cancellations.png`.

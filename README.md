# How many wholesale buyers come back after their first order?

An online wholesaler loses track of many buyers after their first order, and the sales team cannot call
everyone. I used two years of invoices from a UK gift wholesaler to see how many first-time buyers really come
back, which buyers carry the revenue, who is worth winning back, and how much is lost to cancellations.

I used Python, PostgreSQL, Excel and Power BI.

![Power BI revenue health page](images/pbi_1_revenue_health.png)

## The question

I framed it as a request from the Sales Head of an online wholesaler:

- How many first-time buyers are lost, and when should we judge that a buyer has gone?
- Does anything about the first order tell us who will come back?
- Which buyer segments carry the revenue, and which are worth winning back?
- How much revenue is lost to cancellations, and what is behind it?

## What I found

**Judging a buyer after one month is too early.** In the usual monthly cohort table, only 20.7% of buyers order
again in the month after their first order, which makes it look as if four in five are lost. But looking at
each buyer's own clock, 40.7% of first-time buyers order again within 90 days (95% interval 39.3% to 42.2%,
4,273 buyers whose first order was from January 2010 to August 2011). Only 16.3% come back within 30 days.
Among buyers who come back, the median wait is 74 days. For buyers with a full year of data, 69.7% have ordered
again by day 365, so about 30% are really lost, not 80%.

![Days to the second order](images/03_time_to_second_order.png)

**A bigger first order goes with a higher return rate.** 29.8% of buyers in the lowest fifth of first-order
value (up to about 150) come back within 90 days, against 49.2% in the highest fifth (above about 519). The
rate rises step by step across the fifths (p < 0.001) and the pattern holds in both 2010 and 2011. Buyers whose
first order is in November (30.1%) or December (15.8%) come back less often, which looks like seasonal
Christmas buying. UK and other countries return at the same rate (40.6% against 42.0%, p = 0.57). This is an
association: bigger first orders probably come from real shops, and the data cannot show that.

![What the first order says about a return](images/04_first_order_predictors.png)

**A quarter of buyers bring two thirds of revenue.** I split buyers by how recently and how often they order.
Champions are 1,380 buyers (23.6%) and 68.1% of buyer revenue. Champions and Loyal together are 44.0% of buyers
and 83.0% of revenue. Lost buyers are 27.9% of buyers and 4.1% of revenue.

**"At risk" is the group worth winning back.** 713 buyers (12.2%) used to order often (median 4 orders), but
their last order was a median 366 days before the data ends. They brought 9.0% of buyer revenue, 2,156 per
buyer, about the same per buyer as Loyal (2,131).

![RFM segments](images/05_rfm_segments.png)

**A returning buyer is worth much more over the next year, but I cannot say how much of that is caused by
returning.** Buyers who came back within 90 days spent a mean of 2,054 in the year after their first order;
the others spent 435. These are different buyers, so the gap is an upper bound, not the value of one extra
returning buyer.

**Cancellations are 3.7% of sale revenue, and almost half are same-day reversals.** Cancelled value is
719,693. 47.3% undoes an order the same buyer placed earlier that day for the same item and quantity, which
looks like an ordering mistake rather than a return of goods. Two very large orders cancelled the same day make
up 245,670; without them, cancellations are 2.4% of sales. The top 10 products carry 42.7% of cancelled value
and the top 10 buyers 51.2%. Cancelling is not a sign of a bad customer: the 41.8% of buyers who cancelled
something bring 79.9% of buyer revenue.

![Cancellations by month](images/06_cancellations.png)

**Revenue is flat while fewer new buyers appear.** From January to November, sale revenue rose 2.9% from 2010
to 2011 and orders fell 2.8%. Buyers seen for the first time fell by 54.1%, but part of the 2010 figure is
existing customers placing their first order since the data began, so the real fall is smaller. I would not act
on this number without older data.

![Revenue health](images/01_revenue_health.png)

## What I would suggest

1. Stop judging new buyers after one month. Use "ordered again within 90 days" as the measure, and treat a
   first-time buyer as lost only after that.
2. Follow up with every first-time buyer who has not reordered by about day 30: a quarter of the buyers who
   come back do so by day 34, and the median is 74 days. Start with buyers whose first order was large, since
   they come back most often.
3. Call the 713 At risk buyers before spending on Lost ones. They are worth about as much per buyer as Loyal
   buyers, while Lost buyers are 28% of buyers and 4% of revenue.
4. Protect the Champions with a named contact rather than discounts: they already buy, and they are two thirds
   of buyer revenue.
5. Look at same-day cancellations as an ordering problem (for example a confirmation step on very large
   orders), not a returns problem.
6. Size the retention effort with the rough scenario in the Excel workbook: keeping 10% more first-time buyers
   is worth about 63,000 a year in my best guess (0.7% of yearly sale revenue), between about 32,000 and
   127,000 depending on how much of the gap is real.

## Data and its limits

Source: Online Retail II, UCI Machine Learning Repository, dataset 502,
<https://archive.ics.uci.edu/dataset/502/online+retail+ii>, licensed CC BY 4.0.
Citation: Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository.
DOI [10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D). Downloaded on 3 December 2026.

- 1,067,371 invoice lines from 1 December 2009 to 9 December 2011, from a UK online wholesaler of gift items
  selling mostly to other businesses. 43 countries; the UK has 91.9% of rows.
- The licence allows sharing, but the raw file (about 45 MB) and the cleaned line table (about a million rows)
  are too large for the repository. `scripts/00_download.py` downloads the file from UCI. Only monthly,
  cohort, segment and product totals are committed.
- 13.1% of sale revenue has no buyer ID. It counts towards revenue totals but cannot be used for any buyer
  analysis.
- Money is revenue (quantity x price, in pounds), not profit: the data has no cost or margin.
- The data starts in December 2009, so buyers who appear then may have bought before. I left them out of every
  first-time-buyer figure. December 2011 has only 9 days and is marked partial.
- A cancellation invoice does not say whether goods came back, so I call them cancellations, not returns.
- There is no contact, complaint, delivery or price data, so the data cannot say why a buyer does not come
  back. Every finding is an association.

## Cleaning

The file has two sheets that overlap for 1 to 9 December 2010: 22,523 identical rows, which I removed once.
Every line then gets one type: sale, cancellation, service code (postage, fees, bank charges, manual lines) or
zero-price line. Service codes and zero-price lines are not counted as sales. Cancellations are kept separately
and not netted against sales. An order is a sale invoice with a buyer: 36,594 orders from 5,852 buyers. All 12
decisions, with the reason and the rows affected, are in [decision_log.md](decision_log.md).

## How it was built

| Step | Where |
|---|---|
| Download, profile and clean the file | `scripts/00_download.py`, `01_profile.py`, `02_clean.py` |
| SQL: monthly revenue with new and returning buyers, cohort retention with CTEs, RFM scores with `PERCENT_RANK`, cancellations by month and product with a running share (`SUM() OVER`), same-day reversals | `sql/`, `scripts/03_load_db.py`, `04_run_queries.py` |
| Analysis: a fixed 90-day return window, Wilson intervals, two-proportion z-tests, value of a returning buyer | `notebooks/analysis.ipynb`, `notebooks/findings_raw.md` |
| Excel action plan: segment actions with `XLOOKUP`, cohort table, cancellation Pareto, rough retention scenario | `excel/Retention_Action_Plan.xlsx` |
| Power BI report, four pages, 25 measures | `powerbi/Retention.pbip` |

The fixed window matters: a buyer who first ordered in October 2011 has had one month to come back, and one
from January 2010 nearly two years, so comparing "never came back" across cohorts mostly measures time. Every
first-time buyer in the 90-day figures has at least 90 days of data after the first order.

RFM segments use recency and frequency only, at 10 December 2011; I used `PERCENT_RANK` instead of `NTILE`
because 1,618 buyers have exactly one order and `NTILE` would split them into different scores. The segment
limits are my choice.

I checked the SQL against pandas, the Excel workbook in Excel (261 formulas, no errors), and every Power BI
measure against pandas through the local engine: 625 of 625 values matched.

## Dashboard

| | |
|---|---|
| ![Revenue health](images/pbi_1_revenue_health.png) | ![Cohort retention](images/pbi_2_cohort_retention.png) |
| ![RFM segments](images/pbi_3_rfm_segments.png) | ![Cancellations](images/pbi_4_cancellations.png) |

The Excel action plan:

![Excel action plan](images/excel_action_plan.png)

## Run it yourself

1. Set up Python and download the data (the UCI server can be slow):

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python scripts/00_download.py
python scripts/01_profile.py
python scripts/02_clean.py
```

2. For the SQL steps, create an empty PostgreSQL database called `retail_db`. The scripts connect as `postgres`
   on localhost and take the password from `pgpass.conf`.

```
python scripts/03_load_db.py
python scripts/04_run_queries.py
python scripts/05_build_excel.py
python scripts/06_export_powerbi.py
```

3. Run `notebooks/analysis.ipynb`.
4. Open `powerbi/Retention.pbip`, point the data paths in Transform data to your own `powerbi/data` folder and
   refresh. Details are in [powerbi/layout_spec.md](powerbi/layout_spec.md).

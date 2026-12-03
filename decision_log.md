# Decision log

Source: Online Retail II, UCI Machine Learning Repository, dataset 502,
https://archive.ics.uci.edu/dataset/502/online+retail+ii, licensed CC BY 4.0,
DOI [10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D).
Citation: Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository.
File used: `online_retail_II.xlsx` (45.6 MB, two sheets), downloaded on 3 December 2026 from
`https://archive.ics.uci.edu/ml/machine-learning-databases/00502/online_retail_II.xlsx`. The UCI server was
slow (about 8 KB/s), so the download took about an hour.

The data is a UK-based online wholesaler selling gift items, mostly to other businesses. It states no currency;
I treat revenue as pounds (the voucher descriptions show a pound sign). Revenue means quantity x price, before
any cost, because the data has no cost or margin.

The licence allows sharing, but the raw file is large (about a million rows), so it is not in the repository.
The README links to the UCI page instead.

## Issues found in the profile (`scripts/01_profile.py`)

All counts come from the script output.

1. **The two sheets overlap.** Sheet "Year 2009-2010" runs from 1 December 2009 to 9 December 2010 and sheet
   "Year 2010-2011" from 1 December 2010 to 9 December 2011. For 1 to 9 December 2010, **22,523 rows appear in
   both, with no difference** (revenue 377,488, counted twice if both are kept). The file has 1,067,371 rows
   in total, matching the UCI page.
2. **22.77% of rows have no Customer ID** (243,007 rows, 13.68% of raw net revenue). Rows without a buyer can
   count towards revenue totals but cannot be used for retention.
3. **Cancelled invoices.** 19,494 raw rows are on invoices starting with "C" (value -1,526,668). Most of that
   is not returned merchandise: -800,112 is on service codes (manual lines -423,513, Amazon fees -294,773, bank
   charges -36,097), and -61,364 is in the overlap window. One row has a positive quantity (C496350, stock
   code M).
4. **Zero-price and stock-adjustment rows.** 6,202 raw rows have price 0 (6,131 without a buyer, 71 with one),
   and 4,382 rows have no description. 3,457 rows have a negative quantity on an invoice that is not a
   cancellation: all have price 0 and no buyer, with descriptions such as "check" (123), "damages" (84),
   "?" (83) and "damaged" (78), so they are stock write-offs, not sales.
5. **Service codes are not merchandise.** For example POST and DOT (postage, +110,430 and +309,844), AMAZONFEE
   (-221,520), M (manual lines, -82,936), BANK CHARGES, D (discount), CRUK, C2 (carriage), gift vouchers and
   two test products. Six rows on invoices starting with "A" are "Adjust bad debt" (stock code B, no buyer,
   -147,614 in total, with prices as large as -53,594.36).
6. **One order and its cancellation.** Invoice 581483 (9 December 2011, 09:15) sold 80,995 units for 168,470
   and was cancelled 12 minutes later (C581484). It is 23.4% of all cancelled product value. The next largest
   cancellation is 77,184.
7. **Lines repeated inside an invoice.** After removing the overlap, 11,812 rows repeat an earlier row exactly
   (same invoice, item, quantity, time, price, buyer): 11,731 are sale lines worth 57,093, or 0.29% of sale
   revenue.
8. **Invoices are consistent.** No invoice has more than one buyer, one country or one day. 99.79% of sale
   invoices have a single timestamp.
9. **Both ends of the period are incomplete.** The data ends on 9 December 2011, so December 2011 has 9 days:
   614 buyers placed an order, against 1,660 in November 2011. The data starts on 1 December 2009, so the 951
   buyers who first appear in December 2009 are not first-time buyers: some bought before the data starts.
   Retention for that cohort, and "first order" for early buyers, cannot be taken at face value.
10. **Buyers.** 5,942 Customer IDs appear. 12 buyers have sale lines in more than one country. 1,618 of the
    5,852 buyers with a sale have placed only one order.
11. **Country.** 43 countries; the United Kingdom has 981,330 of the 1,067,371 rows (91.9%).

## Decisions (`scripts/02_clean.py`)

| # | Decision | Why | Rows affected | Alternative |
|---|---|---|---|---|
| 1 | Remove the 22,523 overlap rows from the first sheet and keep the second sheet's copy | The two copies are identical, so keeping both only doubles revenue (377,488) | 22,523 removed | `drop_duplicates()` on everything, which would also remove real repeated lines |
| 2 | Give every line one type, in this order: `service` (stock code in the service list), `zero price` (price 0), `cancel` (invoice starts with "C"), otherwise `sale` | The types are mutually exclusive and add up to all rows | sale 1,015,088; cancel 17,974; service 5,813; zero price 5,973 | overlapping flags |
| 3 | Service list: POST, DOT, M, C2, C3, D, S, B, BANK CHARGES, ADJUST, ADJUST2, AMAZONFEE, CRUK, GIFT, TEST001, TEST002 and every GIFT_ code. `PADS`, `SP1002` and the `DCGS...` codes stay as products | I checked each code's description; the kept ones are real items | 5,813 rows (revenue -71,499) | a pattern match, which would have caught real products |
| 4 | Zero-price lines are not sales and do not make an order | They carry no revenue; most are stock write-offs | 5,973 rows | count them as orders |
| 5 | Cancelled product lines stay as `cancel` and are not netted against sales | A cancellation does not name the sale it cancels, and the sale may be before the data starts | 17,974 rows (value 719,693, 3.7% of sale revenue) | match each cancellation to a sale |
| 6 | Keep repeated lines and flag them (`repeat_line`) | They can be genuine (an item added twice) and are 0.29% of sale revenue | 11,812 flagged | drop them |
| 7 | Keep rows without a buyer in revenue totals, leave them out of every buyer analysis, and report the share | They are 13.1% of sale revenue (226,882 sale lines on 2,922 invoices) | 226,882 sale lines | drop them, or guess a buyer |
| 8 | An order is a sale invoice that has a buyer; its date is the invoice time and its value is the sum of its sale lines | One invoice has one buyer and one day (issue 8) | 36,594 invoices | one order per buyer per day |
| 9 | Keep the 80,995-unit order and its cancellation, and show cancelled value with and without it | Together they net to zero, but the cancellation alone would hide that | 2 lines | drop both |
| 10 | Calendar month of the invoice is the period for all monthly figures; December 2011 is marked partial in every chart | Only 9 days exist | 25,526 lines | compare the first 9 days of each December |
| 11 | A buyer's country is the country of their first order | 12 buyers appear in more than one country | n/a | most frequent country |
| 12 | The December 2009 cohort is shown but labelled as "buyers already active at the start of the data" | Their true first order is unknown | 951 buyers | drop it |

Checks in the script: the two overlap copies are compared row by row and must be equal; rows and net revenue
before and after cleaning differ by exactly the overlap; sale lines have positive quantity and price; cancel
lines have negative quantity; zero-price lines have price 0; buyer IDs are five-digit whole numbers.
Result: 1,067,371 raw rows become 1,044,848 clean rows; net revenue falls from 19,287,251 to 18,909,762.

## Notes from the SQL step (`sql/`, `scripts/03_load_db.py`, `scripts/04_run_queries.py`)

- **The clean table is loaded with `COPY`** (1,044,848 rows, 45 seconds). The script checks the row count, the
  net revenue, the count per line type and the number of buyers against the CSV. It also runs `ANALYZE`:
  without statistics after a bulk load, the cancellation query took more than 8 minutes. With statistics and an
  index on (buyer, item) for sale lines, all five queries run in under 10 seconds.
- **RFM scores use `PERCENT_RANK`, not `NTILE(5)`.** 1,618 buyers placed exactly one order, and `NTILE` would give
  buyers with identical frequency different scores. With `PERCENT_RANK`, equal values always share a score, so
  the groups are not equal in size (frequency groups hold 1,618, 945, 1,148, 1,025 and 1,116 buyers).
- **Six segments from recency (R) and frequency (F) only:** Champions (R at least 4, F at least 4), Loyal (R at
  least 3, F at least 3), New or promising (R at least 4), Cooling (R = 3), At risk (R at most 2, F at least 3)
  and Lost. Monetary value is reported per segment but not used to define it. Recency counts from 10 December
  2011, the day after the data ends.
- **One query more than planned.** Returns are split into `04_returns.sql` (by month) and
  `05_returns_pareto.sql` (top 100 products with a running share), and a `cancel_lines` view marks
  cancellations that undo an order placed earlier the same day by the same buyer for the same item and quantity.
  Those same-day reversals are 1,253 of the 17,974 cancelled lines and 340,665 of the 719,693 cancelled value
  (47.3%). Two orders account for 245,670 of that: the 80,995-unit order (168,470) and a 74,215-unit order of
  a ceramic storage jar (77,200). Without those two orders, same-day reversals are about a fifth of the rest
  (20.1%, from monthly figures that are rounded to whole pounds).
- **"Never returned" depends on how long a cohort has been observed.** It is 9.4% for the December 2009 cohort
  (23 months observed) but 62.4% for the October 2011 cohort (1 month), only because the later cohorts have had
  less time. `months_observed` is in the output. Comparisons across cohorts must use a fixed window (for
  example "returned within 3 months") and only cohorts that have had that long.
- **The month-1 retention for the November 2011 cohort (14.1%)** is measured over 9 days of December and is not
  comparable. It is marked partial in the output.
- **Outputs.** `data/processed/sql_*.csv` hold monthly, cohort, segment and product aggregates only, with no
  buyer or invoice. The script asserts this.
- **Cross-checks against pandas on the clean file:** June 2010 buyers (1,034) and orders, the January 2010
  cohort (368 buyers, 79 back in February, 21.5%, and its never-returned share), all six RFM segment sizes and
  their revenue, and the total cancelled value (719,693) all match.

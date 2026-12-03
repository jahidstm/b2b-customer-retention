# Raw findings

Every number comes from `notebooks/analysis.ipynb`. Strength: **strong** (large groups, clear gap, holds in
both years), **weak** (real but small or easy to explain another way), **uncertain** (depends on a choice or on
something the data cannot show). All money is revenue (quantity x price), not profit.

"First-time buyers" means buyers whose first order day is from 1 January 2010 to 31 August 2011 (4,273
buyers), so that each has at least 90 days of data after it. December 2009 buyers are left out because some
bought before the data starts. "Back within 90 days" means a second order on a later day, within 90 days.

## Retention

1. **Judging a buyer after one month is too early.** (strong)
   Calendar month-1 retention averages 20.7% (cohorts January 2010 to October 2011). But 40.7% of first-time
   buyers order again within 90 days (95% CI 39.3 to 42.2), and only 16.3% within 30 days. For the 3,334
   buyers with a full year of data, 16.0% are back by day 30, 40.6% by day 90, 57.2% by day 180 and 69.7% by
   day 365. Among those who come back, the median wait is 74 days (quartiles 34 and 156). About 30% of
   first-time buyers never order again within a year: that is the real loss, not 80%.
   Chart: `images/03_time_to_second_order.png`.

2. **A bigger first order goes with a higher return rate.** (strong as an association, not a cause)
   Back within 90 days: 29.8% for the lowest fifth of first-order value (up to about 150) and 49.2% for the
   highest fifth (above about 519), a gap of 19.4 points (p < 0.001). The rise is steady across the fifths and
   holds in 2010 (29.2% to 49.9%) and 2011 (31.6% to 47.0%). The number of different items shows the same
   pattern (32.0% for 1 to 5 items, 47.5% for over 40). Bigger first orders probably come from real shops
   rather than one-off buyers; the data cannot show which. Chart: `images/04_first_order_predictors.png`.

3. **Buyers who start in November or December come back less.** (strong for November, weak for December)
   Back within 90 days: 30.1% for a first order in November (n = 326) and 15.8% in December (n = 76), against
   50.5% in January and 41% overall. They look like Christmas-season buyers. December is a small group and its
   90 days include the holiday break.

4. **UK and other countries return at the same rate.** (strong)
   40.6% (n = 3,871) against 42.0% (n = 402), p = 0.57. Buyers outside the UK are 8.9% of buyers (518 of
   5,852) but 16.2% of buyer revenue, and their median order is larger (419 against 300).

5. **A buyer who comes back within 90 days is worth far more over the next year.** (uncertain as a value)
   For the 3,334 buyers with a full year, those back within 90 days spent a mean of 2,054 (median 1,070) in
   the 365 days after their first order. The others spent a mean of 435 (median 0). This is a comparison of
   different buyers, so it overstates what one extra returning buyer would bring. Use it only as an upper
   bound in the Excel scenario.

6. **Cohort retention moves with the season, not with a clear trend.** (weak)
   Month-1 retention ranges from 9.2% (December 2010) to 31.7% (October 2011). The 90-day rate is 52.4% for
   January 2010, 30.1% for November 2010 and 48.6% for August 2011. There is no steady rise or fall over the
   two years. Chart: `images/02_cohort_heatmap.png`.

## Segments

7. **A quarter of buyers bring two thirds of revenue.** (strong; the segment limits are my choice)
   Champions are 1,380 buyers (23.6%) and 68.1% of buyer revenue, median 11 orders and last order 17 days
   before the data ends. Champions and Loyal together are 44.0% of buyers and 83.0% of revenue. Lost buyers
   are 27.9% of buyers (1,632) and 4.1% of revenue, median one order. Chart: `images/05_rfm_segments.png`.

8. **"At risk" is the group worth winning back.** (strong)
   713 buyers (12.2%) who used to order often (median 4 orders) but whose last order was a median 366 days
   before the data ends. They brought 9.0% of buyer revenue, 2,156 per buyer, about the same per buyer as Loyal
   (2,131).

## Revenue health

9. **Revenue is flat, and fewer new buyers appear.** (uncertain)
   January to November, sale revenue rose 2.9% (8.63 million to 8.88 million) and orders fell 2.8%. Active
   buyers per month averaged 1,048 in both years. Buyers seen for the first time fell 54.1% (3,288 to 1,509),
   and in 2011, 86.9% of active buyers each month were returning buyers. Part of the 2010 count is existing
   customers placing their first order since the data began, so the real fall in new buyers is smaller than
   54%. Chart: `images/01_revenue_health.png`.

10. **November is the peak month in both years.** (strong)
    1.44 million in November 2010 and 1.46 million in November 2011, about twice a spring month. Rows without
    a buyer are 13.1% of sale revenue overall but 27.1% in December 2010 and 21.6% in November 2011.

## Cancellations

11. **Cancellations are 3.7% of sale revenue, and half of that is same-day reversal.** (strong)
    Cancelled value is 719,693. 47.3% undoes an order placed earlier the same day by the same buyer for the
    same item and quantity, which looks like an ordering mistake, not a return. Two huge orders cancelled the
    same day make up 245,670 (168,470 in December 2011 and 77,200 in January 2011). Without them, cancellations
    are 474,023, or 2.4% of sales. Chart: `images/06_cancellations.png`.

12. **A few products and buyers carry most of the cancelled value.** (strong)
    The top 10 products are 42.7% and the top 100 are 64.0% of cancelled value (2,886 products have any
    cancellation). The top 10 buyers are 51.2% and the top 100 are 74.1% of cancelled value with a buyer ID.

13. **Cancelling is not a sign of a bad customer.** (weak)
    41.8% of buyers (2,445) cancelled something, and those buyers bring 79.9% of buyer revenue. Big buyers
    order more, so they also cancel more.

## What the data cannot answer

- Why a buyer does not come back: there is no contact, complaint, delivery, stock-out or price data.
- Profit: there is no cost or margin.
- Whether a "new" buyer early in 2010 is really new, since the data starts in December 2009.
- Who is behind the 13.1% of sale revenue that has no buyer ID.
- Whether a cancellation was a return of goods, a mistake or a stock problem: only the "C" invoice is known.
- Whether keeping more first-time buyers would cause more revenue: every finding here is an association.

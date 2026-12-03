# Memo: which buyers to keep, and when to call them

**To:** Sales Head
**From:** Jahid Hasan, data analyst
**Data:** Online Retail II (UCI dataset 502): 1,067,371 invoice lines from a UK online gift wholesaler,
December 2009 to December 2011. All money is revenue in pounds, before costs.

## In short

We lose fewer new buyers than the monthly report suggests: 40.7% order again within 90 days, and about 70%
within a year. The real problem is that most of them take two to three months, so a buyer who looks lost after
one month often is not. Revenue is concentrated: a quarter of buyers bring two thirds of it. The best group to
win back is 713 "At risk" buyers who used to order often. Cancellations cost 3.7% of sales, and almost half of
that is orders reversed on the same day.

## What the numbers show

- **One month is too early.** Only 16.3% of first-time buyers reorder within 30 days, but 40.7% do within 90
  days. Buyers who come back wait a median of 74 days.
- **The first order is a signal.** 49.2% of buyers with the largest first orders come back within 90 days,
  against 29.8% with the smallest. Buyers who start in November or December come back less (30.1% and 15.8%).
- **Revenue sits with few buyers.** Champions are 23.6% of buyers and 68.1% of buyer revenue. Champions and
  Loyal together are 44.0% of buyers and 83.0% of revenue. Lost buyers are 27.9% of buyers and 4.1% of revenue.
- **At risk buyers are worth a call.** 713 buyers, median 4 orders, last order a median 366 days ago. They
  brought 2,156 each, about the same as a Loyal buyer.
- **Cancellations are mostly mistakes, not returns.** 47.3% of cancelled value reverses an order placed earlier
  the same day. Two very large orders are 245,670 of the 719,693; without them, cancellations are 2.4% of
  sales.

## What I suggest we do

1. Report "ordered again within 90 days" instead of next-month retention, and only call a new buyer lost after
   90 days.
2. Contact every first-time buyer who has not reordered by about day 30, starting with large first orders.
3. Give the At risk list to the sales team for calls before any spend on Lost buyers.
4. Keep Champions with a named contact, not discounts.
5. Add a confirmation step for very large orders to cut same-day reversals.

A rough sizing in the Excel workbook: keeping 10% more first-time buyers would add about 63,000 a year in my
best guess (0.7% of yearly sale revenue). It could be as little as 32,000 or as much as 127,000. It is a
starting point for a target, not a forecast.

## What this cannot tell us

The data has no costs, so this is revenue, not profit. It does not say why buyers leave, since there is no
contact, complaint or delivery data, and every finding is an association, not a proven cause. 13.1% of sales
have no buyer ID and are left out of the buyer figures. A cancellation does not show whether goods came back.

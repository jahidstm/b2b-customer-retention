-- Which buyers should be kept, and how much revenue does each group carry?
-- Recency, frequency and monetary value come from the buyer_rfm view (defined in 00_schema.sql): recency is
-- days since the last order at 2011-12-10, frequency is the number of orders, monetary is the sum of order values.
-- Scores run 1 to 5 (5 is best). Segments use recency (R) and frequency (F) only:
--   Champions R>=4 and F>=4 | Loyal R>=3 and F>=3 | New or promising R>=4 | Cooling R=3
--   At risk R<=2 and F>=3 | Lost R<=2 and F<=2   (each rule applies to buyers not caught by an earlier one)
SELECT segment,
       COUNT(*) AS buyers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_buyers,
       ROUND(SUM(monetary), 0) AS revenue,
       ROUND(100 * SUM(monetary) / SUM(SUM(monetary)) OVER (), 1) AS pct_revenue,
       ROUND(AVG(monetary), 0) AS avg_revenue_per_buyer,
       ROUND(SUM(monetary) / SUM(frequency), 0) AS avg_order_value,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY recency_days) AS median_recency_days,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY frequency) AS median_orders
FROM buyer_rfm
GROUP BY segment
ORDER BY revenue DESC;

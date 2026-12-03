-- Is revenue healthy, and does growth come from new or returning buyers?
-- Orders and buyers use only sale invoices that have a Customer ID. Revenue is in the data's currency (assumed
-- pounds). "New" means the buyer's first order in this data: for 2009-12 that is just the start of the data, and
-- 2011-12 has only 9 days.
WITH first_order AS (
    SELECT buyer_id, MIN(order_month) AS first_month FROM orders GROUP BY buyer_id
),
buyer_months AS (
    SELECT o.order_month, COUNT(*) AS orders, COUNT(DISTINCT o.buyer_id) AS active_buyers,
           COUNT(DISTINCT o.buyer_id) FILTER (WHERE f.first_month = o.order_month) AS new_buyers,
           SUM(o.order_value) AS buyer_revenue
    FROM orders o
    JOIN first_order f USING (buyer_id)
    GROUP BY o.order_month
),
line_months AS (
    SELECT order_month,
           SUM(revenue) FILTER (WHERE line_type = 'sale') AS sale_revenue,
           SUM(revenue) FILTER (WHERE line_type = 'sale' AND no_buyer) AS revenue_no_buyer,
           -SUM(revenue) FILTER (WHERE line_type = 'cancel') AS cancelled_value
    FROM lines
    GROUP BY order_month
)
SELECT l.order_month,
       ROUND(l.sale_revenue, 0) AS sale_revenue,
       ROUND(100 * l.revenue_no_buyer / l.sale_revenue, 1) AS pct_revenue_no_buyer,
       b.orders, b.active_buyers, b.new_buyers, b.active_buyers - b.new_buyers AS returning_buyers,
       ROUND(b.buyer_revenue / b.orders, 0) AS avg_order_value,
       ROUND(l.cancelled_value, 0) AS cancelled_value,
       l.order_month = '2011-12' AS partial_month
FROM line_months l
JOIN buyer_months b USING (order_month)
ORDER BY l.order_month;

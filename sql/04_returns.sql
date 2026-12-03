-- How much revenue is lost to cancellations each month, and how much of it undoes an order placed the same day?
-- Cancelled value is the value of product lines on "C" invoices (postage, fees and manual lines are excluded).
-- same_day_reversal_value: the same buyer had ordered the same item and quantity earlier that day.
-- 2011-12 has only 9 days and holds the largest single order and cancellation in the data (80,995 units).
WITH sales AS (
    SELECT order_month, SUM(revenue) AS sale_revenue FROM lines WHERE line_type = 'sale' GROUP BY order_month
),
cancels AS (
    SELECT order_month, COUNT(*) AS cancel_lines, -SUM(revenue) AS cancelled_value,
           -COALESCE(SUM(revenue) FILTER (WHERE same_day_reversal), 0) AS same_day_reversal_value
    FROM cancel_lines
    GROUP BY order_month
)
SELECT s.order_month, ROUND(s.sale_revenue, 0) AS sale_revenue, c.cancel_lines,
       ROUND(c.cancelled_value, 0) AS cancelled_value,
       ROUND(100 * c.cancelled_value / s.sale_revenue, 1) AS cancelled_pct_of_sales,
       ROUND(c.same_day_reversal_value, 0) AS same_day_reversal_value,
       s.order_month = '2011-12' AS partial_month
FROM sales s
JOIN cancels c USING (order_month)
ORDER BY s.order_month;

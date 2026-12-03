-- Which products account for most of the cancelled value? (Pareto: top 100 products with a running share.)
-- Cancelled value is the value of product lines on "C" invoices. same_day_reversal_value is the part that undoes an
-- order the same buyer placed earlier that day for the same item and quantity. n_products is how many products
-- have any cancellation.
WITH product AS (
    SELECT stock_code, MODE() WITHIN GROUP (ORDER BY description) AS description,
           -SUM(quantity) AS units_cancelled, -SUM(revenue) AS cancelled_value,
           -COALESCE(SUM(revenue) FILTER (WHERE same_day_reversal), 0) AS same_day_reversal_value
    FROM cancel_lines
    GROUP BY stock_code
),
ranked AS (
    SELECT *, RANK() OVER (ORDER BY cancelled_value DESC, stock_code) AS rank,
           SUM(cancelled_value) OVER (ORDER BY cancelled_value DESC, stock_code) AS running_value,
           SUM(cancelled_value) OVER () AS total_value, COUNT(*) OVER () AS n_products
    FROM product
)
SELECT rank, stock_code, description, units_cancelled, ROUND(cancelled_value, 0) AS cancelled_value,
       ROUND(100 * cancelled_value / total_value, 2) AS share_pct,
       ROUND(100 * running_value / total_value, 2) AS cumulative_share_pct,
       ROUND(same_day_reversal_value, 0) AS same_day_reversal_value, n_products
FROM ranked
WHERE rank <= 100
ORDER BY rank;

-- Of the buyers who placed their first order in a month, how many order again in each later month,
-- and how many never come back?
-- A cohort is the month of a buyer's first order in this data. The 2009-12 cohort includes buyers who
-- already bought before the data starts. 2011-12 has only 9 days, so cells in that month are marked partial.
-- never_returned_pct: share of the cohort with no later order up to 9 December 2011 (NULL for cohorts with no
-- full month after their first). months_observed is the number of full months after the first month.
WITH first_order AS (
    SELECT buyer_id, MIN(order_month) AS cohort FROM orders GROUP BY buyer_id
),
active AS (
    SELECT DISTINCT buyer_id, order_month FROM orders
),
indexed AS (  -- month number = year * 12 + month
    SELECT f.cohort, a.buyer_id, a.order_month,
           (LEFT(a.order_month, 4)::int * 12 + RIGHT(a.order_month, 2)::int)
         - (LEFT(f.cohort, 4)::int * 12 + RIGHT(f.cohort, 2)::int) AS months_since
    FROM active a
    JOIN first_order f USING (buyer_id)
),
sizes AS (
    SELECT cohort, COUNT(*) AS cohort_size FROM first_order GROUP BY cohort
),
returned AS (
    SELECT cohort, COUNT(DISTINCT buyer_id) AS returned_buyers FROM indexed WHERE months_since >= 1 GROUP BY cohort
)
SELECT i.cohort, i.months_since, s.cohort_size, COUNT(*) AS active_buyers,
       ROUND(100.0 * COUNT(*) / s.cohort_size, 1) AS retention_pct,
       CASE WHEN i.cohort < '2011-11'
            THEN ROUND(100.0 * (s.cohort_size - COALESCE(r.returned_buyers, 0)) / s.cohort_size, 1) END AS never_returned_pct,
       (2011 * 12 + 11) - (LEFT(i.cohort, 4)::int * 12 + RIGHT(i.cohort, 2)::int) AS months_observed,
       i.order_month = '2011-12' AS partial_month
FROM indexed i
JOIN sizes s USING (cohort)
LEFT JOIN returned r USING (cohort)
GROUP BY i.cohort, i.months_since, s.cohort_size, r.returned_buyers, i.order_month
ORDER BY i.cohort, i.months_since;

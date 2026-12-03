-- One row per invoice line, loaded from data/processed/clean_lines.csv, plus views used by the queries.
-- line_type: sale, cancel (product lines on a "C" invoice), service (postage, fees, adjustments), zero price.
DROP VIEW IF EXISTS cancel_lines;
DROP VIEW IF EXISTS buyer_rfm;
DROP VIEW IF EXISTS orders;
DROP TABLE IF EXISTS lines;

CREATE TABLE lines (
    invoice      text NOT NULL,
    line_time    timestamp NOT NULL,
    order_month  text NOT NULL,
    stock_code   text NOT NULL,
    description  text,
    quantity     integer NOT NULL,
    price        numeric(12, 4) NOT NULL,
    revenue      numeric(14, 4) NOT NULL,
    buyer_id     integer,
    country      text NOT NULL,
    sheet        text NOT NULL,
    line_type    text NOT NULL CHECK (line_type IN ('sale', 'cancel', 'service', 'zero price')),
    no_buyer     boolean NOT NULL,
    repeat_line  boolean NOT NULL
);
CREATE INDEX lines_buyer ON lines (buyer_id);
CREATE INDEX lines_invoice ON lines (invoice);
CREATE INDEX lines_type_month ON lines (line_type, order_month);
-- finds the sale a cancellation undoes (same buyer and item)
CREATE INDEX lines_sale_match ON lines (buyer_id, stock_code) WHERE line_type = 'sale';

-- An order is a sale invoice that has a buyer. Its value is the sum of its sale lines.
CREATE VIEW orders AS
SELECT invoice, buyer_id, MIN(country) AS country, MIN(line_time) AS order_time,
       TO_CHAR(MIN(line_time), 'YYYY-MM') AS order_month, SUM(revenue) AS order_value, COUNT(*) AS n_lines
FROM lines
WHERE line_type = 'sale' AND buyer_id IS NOT NULL
GROUP BY invoice, buyer_id;

-- One row per buyer with recency, frequency, monetary value and 1 to 5 scores (5 is best).
-- The data ends on 2011-12-09, so recency is counted from 2011-12-10.
-- Scores use PERCENT_RANK instead of NTILE: many buyers share the same frequency (1,618 ordered once), and NTILE
-- would split them over different scores. Equal values here always get the same score.
CREATE VIEW buyer_rfm AS
WITH per_buyer AS (
    SELECT buyer_id, COUNT(*) AS frequency, SUM(order_value) AS monetary,
           DATE '2011-12-10' - MAX(order_time)::date AS recency_days,
           MIN(order_time) AS first_order
    FROM orders
    GROUP BY buyer_id
),
scored AS (
    SELECT *,
           LEAST(5, FLOOR(5 * PERCENT_RANK() OVER (ORDER BY recency_days DESC))::int + 1) AS r_score,
           LEAST(5, FLOOR(5 * PERCENT_RANK() OVER (ORDER BY frequency))::int + 1) AS f_score,
           LEAST(5, FLOOR(5 * PERCENT_RANK() OVER (ORDER BY monetary))::int + 1) AS m_score
    FROM per_buyer
)
SELECT *,
       CASE WHEN r_score >= 4 AND f_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal'
            WHEN r_score >= 4 THEN 'New or promising'
            WHEN r_score = 3 THEN 'Cooling'
            WHEN f_score >= 3 THEN 'At risk'
            ELSE 'Lost' END AS segment
FROM scored;

-- Product cancellations. same_day_reversal is true when the same buyer ordered the same item and quantity earlier
-- the same day, so the cancellation undoes that order (a mistake or a change of mind), not a later return.
CREATE VIEW cancel_lines AS
SELECT c.invoice, c.line_time, c.order_month, c.stock_code, c.description, c.quantity, c.revenue, c.buyer_id,
       (c.buyer_id IS NOT NULL AND EXISTS (
            SELECT 1 FROM lines s
            WHERE s.line_type = 'sale' AND s.buyer_id = c.buyer_id AND s.stock_code = c.stock_code
              AND s.quantity = -c.quantity AND s.line_time::date = c.line_time::date AND s.line_time <= c.line_time
        )) AS same_day_reversal
FROM lines c
WHERE c.line_type = 'cancel';

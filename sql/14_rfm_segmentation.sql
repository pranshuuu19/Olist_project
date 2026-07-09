-- Phase 2: RFM Segmentation
-- Recency = days since last order (from the dataset's max observed date, used as "today")
-- Frequency = number of distinct orders per customer (person-level, via customer_unique_id)
-- Monetary = total item spend per customer
-- Each dimension is scored 1-5 via NTILE (5 = best), then combined into a segment label.

WITH snapshot AS (
    SELECT MAX(order_purchase_timestamp) AS snapshot_date FROM orders WHERE order_status = 'delivered'
),
customer_orders AS (
    SELECT
        c.customer_unique_id,
        o.order_id,
        o.order_purchase_timestamp,
        oi.price
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.order_status = 'delivered'
),
rfm_base AS (
    SELECT
        customer_unique_id,
        EXTRACT(DAY FROM (SELECT snapshot_date FROM snapshot) - MAX(order_purchase_timestamp)) AS recency_days,
        COUNT(DISTINCT order_id) AS frequency,
        SUM(price) AS monetary
    FROM customer_orders
    GROUP BY customer_unique_id
),
rfm_scored AS (
    SELECT
        customer_unique_id,
        recency_days,
        frequency,
        ROUND(monetary::NUMERIC, 2) AS monetary,
        -- Recency and Monetary are continuous, so NTILE quintiles are meaningful.
        (6 - NTILE(5) OVER (ORDER BY recency_days)) AS r_score,
        NTILE(5) OVER (ORDER BY monetary) AS m_score,
        -- Frequency is NOT continuous here: 94.3% of customers have frequency = 1
        -- (a single order). NTILE(5) on a near-constant column splits ties by
        -- arbitrary row order, which would assign an F-score of 5 to thousands of
        -- one-time buyers - meaningless noise. Use explicit value thresholds instead,
        -- which reflect Olist's actual repeat-purchase distribution (see KPI 4:
        -- only ~3.1% of customers place a 2nd order at all).
        CASE
            WHEN frequency = 1 THEN 1
            WHEN frequency = 2 THEN 3
            WHEN frequency = 3 THEN 4
            WHEN frequency >= 4 THEN 5
        END AS f_score
    FROM rfm_base
),
rfm_final AS (
    SELECT
        *,
        (r_score + f_score + m_score) AS rfm_total,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
            WHEN r_score >= 4 AND f_score <= 2 THEN 'New / Promising'
            WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
            WHEN r_score <= 2 AND f_score <= 2 AND m_score <= 2 THEN 'Lost'
            ELSE 'Needs Attention'
        END AS segment
    FROM rfm_scored
)
SELECT * FROM rfm_final
ORDER BY rfm_total DESC;

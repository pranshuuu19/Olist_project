-- Phase 2: RFM segment summary - customer count, revenue, and % of total revenue per segment
-- Reuses the same RFM logic as 14_rfm_segmentation.sql, aggregated to segment level.

WITH snapshot AS (
    SELECT MAX(order_purchase_timestamp) AS snapshot_date FROM orders WHERE order_status = 'delivered'
),
customer_orders AS (
    SELECT c.customer_unique_id, o.order_id, o.order_purchase_timestamp, oi.price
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
        customer_unique_id, recency_days, frequency, monetary,
        (6 - NTILE(5) OVER (ORDER BY recency_days)) AS r_score,
        NTILE(5) OVER (ORDER BY monetary) AS m_score,
        -- See 14_rfm_segmentation.sql for why frequency uses explicit thresholds
        -- rather than NTILE: 94.3% of customers share frequency = 1.
        CASE
            WHEN frequency = 1 THEN 1
            WHEN frequency = 2 THEN 3
            WHEN frequency = 3 THEN 4
            WHEN frequency >= 4 THEN 5
        END AS f_score
    FROM rfm_base
),
rfm_final AS (
    SELECT *,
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
SELECT
    segment,
    COUNT(*) AS n_customers,
    ROUND((100.0 * COUNT(*) / SUM(COUNT(*)) OVER ())::NUMERIC, 2) AS pct_of_customers,
    ROUND(SUM(monetary)::NUMERIC, 2) AS total_revenue,
    ROUND((100.0 * SUM(monetary) / SUM(SUM(monetary)) OVER ())::NUMERIC, 2) AS pct_of_total_revenue,
    ROUND(AVG(monetary)::NUMERIC, 2) AS avg_monetary_per_customer
FROM rfm_final
GROUP BY segment
ORDER BY total_revenue DESC;

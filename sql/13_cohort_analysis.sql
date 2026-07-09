-- Phase 2: Cohort analysis
-- Groups customers by their first-purchase month (acquisition cohort), then tracks
-- what % of each cohort placed another order in each subsequent month offset.
-- Uses customer_unique_id (person-level), since customer_id is unique per order.

WITH customer_orders AS (
    SELECT
        c.customer_unique_id,
        o.order_id,
        DATE_TRUNC('month', o.order_purchase_timestamp)::DATE AS order_month
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
),
first_purchase AS (
    SELECT customer_unique_id, MIN(order_month) AS cohort_month
    FROM customer_orders
    GROUP BY customer_unique_id
),
cohort_activity AS (
    SELECT
        fp.cohort_month,
        co.customer_unique_id,
        co.order_month,
        (DATE_PART('year', co.order_month) - DATE_PART('year', fp.cohort_month)) * 12
            + (DATE_PART('month', co.order_month) - DATE_PART('month', fp.cohort_month)) AS month_offset
    FROM customer_orders co
    JOIN first_purchase fp ON fp.customer_unique_id = co.customer_unique_id
),
cohort_size AS (
    SELECT cohort_month, COUNT(DISTINCT customer_unique_id) AS cohort_customers
    FROM cohort_activity
    WHERE month_offset = 0
    GROUP BY cohort_month
),
retention AS (
    SELECT
        cohort_month,
        month_offset,
        COUNT(DISTINCT customer_unique_id) AS active_customers
    FROM cohort_activity
    GROUP BY cohort_month, month_offset
)
SELECT
    r.cohort_month,
    cs.cohort_customers,
    r.month_offset,
    r.active_customers,
    ROUND((100.0 * r.active_customers / cs.cohort_customers)::NUMERIC, 2) AS retention_pct
FROM retention r
JOIN cohort_size cs ON cs.cohort_month = r.cohort_month
ORDER BY r.cohort_month, r.month_offset;

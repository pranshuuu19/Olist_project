-- KPI 4: Repeat purchase rate (person-level, via customer_unique_id)
-- Note: Olist assigns a new customer_id to every order, so customer_unique_id
-- is required to correctly identify a repeat customer.
WITH customer_order_counts AS (
    SELECT c.customer_unique_id, COUNT(DISTINCT o.order_id) AS n_orders
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
)
SELECT
    COUNT(*) AS total_customers,
    COUNT(*) FILTER (WHERE n_orders > 1) AS repeat_customers,
    ROUND(100.0 * COUNT(*) FILTER (WHERE n_orders > 1) / COUNT(*), 2) AS repeat_purchase_rate_pct,
    SUM(n_orders) FILTER (WHERE n_orders > 1) AS orders_from_repeat_customers
FROM customer_order_counts;

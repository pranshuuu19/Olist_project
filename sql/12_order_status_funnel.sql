-- KPI 12: Order status funnel / distribution
SELECT
    order_status,
    COUNT(*) AS n_orders,
    ROUND((COUNT(*)::NUMERIC / SUM(COUNT(*)) OVER () * 100), 2) AS pct_of_orders
FROM orders
GROUP BY order_status
ORDER BY n_orders DESC;

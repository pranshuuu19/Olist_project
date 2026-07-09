-- KPI 1: Monthly revenue trend (delivered orders, item price only)
SELECT
    DATE_TRUNC('month', o.order_purchase_timestamp)::DATE AS month,
    ROUND(SUM(oi.price)::NUMERIC, 2) AS revenue,
    COUNT(DISTINCT o.order_id) AS n_orders
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.order_status = 'delivered'
GROUP BY 1
ORDER BY 1;

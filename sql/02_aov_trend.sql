-- KPI 2: Average Order Value (AOV) trend by month
WITH order_totals AS (
    SELECT o.order_id,
           DATE_TRUNC('month', o.order_purchase_timestamp)::DATE AS month,
           SUM(oi.price) AS order_value
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY o.order_id, DATE_TRUNC('month', o.order_purchase_timestamp)
)
SELECT month,
       ROUND(AVG(order_value)::NUMERIC, 2) AS aov,
       COUNT(*) AS n_orders
FROM order_totals
GROUP BY month
ORDER BY month;

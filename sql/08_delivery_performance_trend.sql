-- KPI 8: Delivery performance trend by month (avg delivery days, % late)
SELECT
    DATE_TRUNC('month', order_purchase_timestamp)::DATE AS month,
    ROUND(AVG(EXTRACT(EPOCH FROM (order_delivered_customer_date - order_purchase_timestamp)) / 86400)::NUMERIC, 2) AS avg_delivery_days,
    ROUND((100.0 * COUNT(*) FILTER (WHERE order_delivered_customer_date > order_estimated_delivery_date)
           / NULLIF(COUNT(*) FILTER (WHERE order_delivered_customer_date IS NOT NULL), 0))::NUMERIC, 2) AS pct_late
FROM orders
WHERE order_status = 'delivered'
GROUP BY 1
ORDER BY 1;

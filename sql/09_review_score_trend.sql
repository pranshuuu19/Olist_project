-- KPI 9: Average review score trend by month, plus delivery-lateness comparison
SELECT
    DATE_TRUNC('month', o.order_purchase_timestamp)::DATE AS month,
    ROUND(AVG(r.review_score)::NUMERIC, 3) AS avg_review_score,
    ROUND(AVG(r.review_score) FILTER (
        WHERE o.order_delivered_customer_date > o.order_estimated_delivery_date
    )::NUMERIC, 3) AS avg_score_late_deliveries,
    ROUND(AVG(r.review_score) FILTER (
        WHERE o.order_delivered_customer_date <= o.order_estimated_delivery_date
    )::NUMERIC, 3) AS avg_score_ontime_deliveries
FROM orders o
JOIN order_reviews r ON r.order_id = o.order_id
GROUP BY 1
ORDER BY 1;

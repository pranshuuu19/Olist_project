-- KPI 7: Payment type distribution (share of orders and share of value)
SELECT
    payment_type,
    COUNT(*) AS n_payments,
    ROUND((COUNT(*)::NUMERIC / SUM(COUNT(*)) OVER () * 100), 2) AS pct_of_payments,
    ROUND(SUM(payment_value)::NUMERIC, 2) AS total_value,
    ROUND((SUM(payment_value) / SUM(SUM(payment_value)) OVER () * 100)::NUMERIC, 2) AS pct_of_value
FROM payments
GROUP BY payment_type
ORDER BY total_value DESC;

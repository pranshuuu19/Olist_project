-- KPI 3: Month-over-month revenue growth % (window function LAG)
WITH monthly_rev AS (
    SELECT DATE_TRUNC('month', o.order_purchase_timestamp)::DATE AS month,
           SUM(oi.price) AS revenue
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY 1
)
SELECT month,
       ROUND(revenue::NUMERIC, 2) AS revenue,
       ROUND(LAG(revenue) OVER (ORDER BY month)::NUMERIC, 2) AS prev_month_revenue,
       ROUND((
           (revenue - LAG(revenue) OVER (ORDER BY month))
           / NULLIF(LAG(revenue) OVER (ORDER BY month), 0) * 100
       )::NUMERIC, 2) AS mom_growth_pct
FROM monthly_rev
ORDER BY month;

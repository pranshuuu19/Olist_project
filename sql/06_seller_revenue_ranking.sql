-- KPI 6: Top sellers by revenue with cumulative concentration (window functions)
WITH seller_rev AS (
    SELECT oi.seller_id, SUM(oi.price) AS revenue, COUNT(DISTINCT oi.order_id) AS n_orders
    FROM order_items oi
    GROUP BY oi.seller_id
)
SELECT
    seller_id,
    ROUND(revenue::NUMERIC, 2) AS revenue,
    n_orders,
    RANK() OVER (ORDER BY revenue DESC) AS revenue_rank,
    ROUND((SUM(revenue) OVER (ORDER BY revenue DESC) / SUM(revenue) OVER () * 100)::NUMERIC, 2) AS cumulative_pct_of_revenue
FROM seller_rev
ORDER BY revenue_rank
LIMIT 20;

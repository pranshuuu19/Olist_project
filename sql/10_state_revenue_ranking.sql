-- KPI 10: Customer state ranking by revenue and order count
WITH state_rev AS (
    SELECT c.customer_state,
           SUM(oi.price) AS revenue,
           COUNT(DISTINCT o.order_id) AS n_orders
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    JOIN order_items oi ON oi.order_id = o.order_id
    GROUP BY c.customer_state
)
SELECT
    customer_state,
    ROUND(revenue::NUMERIC, 2) AS revenue,
    n_orders,
    ROUND((revenue / n_orders)::NUMERIC, 2) AS aov,
    RANK() OVER (ORDER BY revenue DESC) AS revenue_rank
FROM state_rev
ORDER BY revenue_rank;

-- KPI 5: Category-wise revenue ranking (window function RANK + running share of total)
WITH category_rev AS (
    SELECT COALESCE(p.product_category_name_english, 'unknown') AS category,
           SUM(oi.price) AS revenue
    FROM order_items oi
    JOIN products p ON p.product_id = oi.product_id
    GROUP BY 1
)
SELECT
    category,
    ROUND(revenue::NUMERIC, 2) AS revenue,
    RANK() OVER (ORDER BY revenue DESC) AS revenue_rank,
    ROUND((revenue / SUM(revenue) OVER () * 100)::NUMERIC, 2) AS pct_of_total_revenue,
    ROUND((SUM(revenue) OVER (ORDER BY revenue DESC) / SUM(revenue) OVER () * 100)::NUMERIC, 2) AS cumulative_pct
FROM category_rev
ORDER BY revenue_rank;

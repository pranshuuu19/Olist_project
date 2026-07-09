-- KPI 11: Freight cost as % of item price, by category (logistics cost efficiency lens)
SELECT
    COALESCE(p.product_category_name_english, 'unknown') AS category,
    ROUND(AVG(oi.price)::NUMERIC, 2) AS avg_item_price,
    ROUND(AVG(oi.freight_value)::NUMERIC, 2) AS avg_freight,
    ROUND((AVG(oi.freight_value) / NULLIF(AVG(oi.price), 0) * 100)::NUMERIC, 2) AS avg_freight_pct_of_price,
    COUNT(*) AS n_items
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY 1
HAVING COUNT(*) >= 50
ORDER BY avg_freight_pct_of_price DESC
LIMIT 15;

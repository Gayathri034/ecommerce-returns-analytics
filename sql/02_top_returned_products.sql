-- Products driving the most returned value, with their return rate.
-- Products with small sales are excluded so one-off returns don't dominate the rate.
WITH by_product AS (
    SELECT
        stock_code,
        MAX(description) AS description,
        SUM(CASE WHEN is_return = 0 THEN line_value ELSE 0 END)  AS gross_sales,
        -SUM(CASE WHEN is_return = 1 THEN line_value ELSE 0 END) AS returned_value,
        -SUM(CASE WHEN is_return = 1 THEN quantity ELSE 0 END)   AS units_returned
    FROM transactions
    GROUP BY stock_code
)
SELECT
    stock_code,
    description,
    ROUND(gross_sales, 2)    AS gross_sales,
    ROUND(returned_value, 2) AS returned_value,
    units_returned,
    ROUND(100.0 * returned_value / NULLIF(gross_sales, 0), 2) AS return_rate_pct
FROM by_product
WHERE gross_sales >= 1000
ORDER BY returned_value DESC
LIMIT 50;

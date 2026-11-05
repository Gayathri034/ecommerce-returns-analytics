-- Return rate by country (countries with meaningful sales only).
SELECT
    country,
    ROUND(SUM(CASE WHEN is_return = 0 THEN line_value ELSE 0 END), 2)  AS gross_sales,
    ROUND(-SUM(CASE WHEN is_return = 1 THEN line_value ELSE 0 END), 2) AS returned_value,
    ROUND(100.0 * -SUM(CASE WHEN is_return = 1 THEN line_value ELSE 0 END)
          / NULLIF(SUM(CASE WHEN is_return = 0 THEN line_value ELSE 0 END), 0), 2) AS return_rate_pct,
    COUNT(DISTINCT customer_id) AS customers
FROM transactions
GROUP BY country
HAVING gross_sales >= 10000
ORDER BY returned_value DESC;

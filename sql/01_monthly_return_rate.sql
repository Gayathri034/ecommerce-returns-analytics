-- Monthly gross sales, returned value, and return rate (value-based).
SELECT
    month,
    ROUND(SUM(CASE WHEN is_return = 0 THEN line_value ELSE 0 END), 2)  AS gross_sales,
    ROUND(-SUM(CASE WHEN is_return = 1 THEN line_value ELSE 0 END), 2) AS returned_value,
    ROUND(100.0 * -SUM(CASE WHEN is_return = 1 THEN line_value ELSE 0 END)
          / NULLIF(SUM(CASE WHEN is_return = 0 THEN line_value ELSE 0 END), 0), 2) AS return_rate_pct,
    COUNT(DISTINCT CASE WHEN is_return = 1 THEN invoice END) AS return_invoices
FROM transactions
GROUP BY month
ORDER BY month;

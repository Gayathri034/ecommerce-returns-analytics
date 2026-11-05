-- One row per identified customer: purchase and return behavior.
-- Feeds the Pareto analysis, the anomaly model, and the policy simulation.
SELECT
    customer_id,
    MAX(country) AS country,
    COUNT(DISTINCT CASE WHEN is_return = 0 THEN invoice END) AS purchase_invoices,
    COUNT(DISTINCT CASE WHEN is_return = 1 THEN invoice END) AS return_invoices,
    ROUND(SUM(CASE WHEN is_return = 0 THEN line_value ELSE 0 END), 2)  AS gross_sales,
    ROUND(-SUM(CASE WHEN is_return = 1 THEN line_value ELSE 0 END), 2) AS returned_value,
    COUNT(DISTINCT CASE WHEN is_return = 1 THEN stock_code END)       AS distinct_products_returned,
    MIN(invoice_date) AS first_order,
    MAX(invoice_date) AS last_activity
FROM transactions
WHERE customer_id IS NOT NULL
GROUP BY customer_id
HAVING gross_sales > 0;

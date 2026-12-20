-- dim_category: Normalized fault issue/category reference table (excludes TEST, installation, and billing rows).
-- Grain: one row per unique normalized category_key.

CREATE OR REPLACE TABLE dim_category AS
SELECT
    ROW_NUMBER() OVER (ORDER BY category_key) AS category_key,
    category_key AS category_name,
    COUNT(*) AS ticket_count
FROM (
    SELECT
        UPPER(TRIM(issue_norm)) AS category_key
    FROM tickets_clean
    WHERE issue_norm IS NOT NULL
      AND TRIM(issue_norm) <> ''
      AND UPPER(TRIM(issue_norm)) NOT IN ('TEST', 'INSTALLATION', 'BILLING')
)
GROUP BY category_key
ORDER BY category_key;


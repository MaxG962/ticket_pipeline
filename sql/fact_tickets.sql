-- fact_tickets: Cleaned fault-ticket fact table (no PII) linked to category, area, and creation date dimensions.
-- Grain: one row per unique canonical ticket_id.

CREATE OR REPLACE TABLE fact_tickets AS
SELECT
    t.ticket_id,
    t.cust_id_clean AS customer_id,
    c.category_key,
    a.area_key,
    t.month_key,
    t.source_file,
    CAST(t.created_at AS DATE) AS created_date,
    t.created_at,
    t.closed_at,
    UPPER(TRIM(t.state_clean)) AS state_norm,
    UPPER(TRIM(t.via_clean)) AS via_norm,
    UPPER(TRIM(t.plan_clean)) AS plan_norm,
    t.issue_raw,
    CASE
        WHEN t.closed_at IS NOT NULL
         AND t.created_at IS NOT NULL
         AND t.closed_at >= t.created_at
        THEN EPOCH(t.closed_at - t.created_at) / 3600.0
        ELSE NULL
    END AS resolution_hours,
    CASE WHEN t.closed_at IS NOT NULL THEN TRUE ELSE FALSE END AS is_closed
FROM tickets_clean AS t
LEFT JOIN dim_category AS c
    ON UPPER(TRIM(t.issue_norm)) = c.category_name
LEFT JOIN dim_area AS a
    ON COALESCE(NULLIF(TRIM(t.area_clean), ''), 'Unallocated') = a.area_name
WHERE t.issue_norm IS NOT NULL
  AND TRIM(t.issue_norm) <> ''
  AND UPPER(TRIM(t.issue_norm)) NOT IN ('TEST', 'INSTALLATION', 'BILLING');
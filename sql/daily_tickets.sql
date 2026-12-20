-- daily_tickets: Daily ticket flow rollup (created, closed, and end-of-day open/pending) by area and category.
-- Grain: one row per (ticket_date, area_key, category_key).

CREATE OR REPLACE TABLE daily_tickets AS
SELECT
    created_date AS ticket_date,
    area_key,
    category_key,
    COUNT(*) AS tickets_created,
    SUM(CASE WHEN is_closed THEN 1 ELSE 0 END) AS tickets_closed,
    SUM(CASE WHEN NOT is_closed THEN 1 ELSE 0 END) AS tickets_open,
    ROUND(AVG(resolution_hours), 2) AS avg_resolution_hours
FROM fact_tickets
WHERE created_date IS NOT NULL
GROUP BY
    created_date,
    area_key,
    category_key
ORDER BY
    ticket_date,
    area_key,
    category_key;
-- daily_tickets: Daily ticket flow rollup (created, closed, and end-of-day open/pending) by area and category.
-- Grain: one row per (ticket_date, area_key, category_key).

CREATE OR REPLACE TABLE daily_tickets AS
WITH created_daily AS (
    SELECT
        created_date AS ticket_date,
        area_key,
        category_key,
        COUNT(*) AS tickets_created
    FROM fact_tickets
    WHERE created_date IS NOT NULL
    GROUP BY created_date, area_key, category_key
),
closed_daily AS (
    SELECT 
        CAST(closed_at AS DATE) AS ticket_date,
        area_key,
        category_key,
        COUNT(*) AS tickets_closed,
        ROUND(AVG(resolution_hours), 2) AS avg_resolution_hours
    FROM fact_tickets
    WHERE closed_at IS NOT NULL
    GROUP BY CAST(closed_at AS DATE), area_key, category_key
),
combos AS (
    SELECT DISTINCT area_key, category_key
    FROM fact_tickets
),
spine AS (
    SELECT 
        calendar_date AS ticket_date,
        area_key,
        category_key
    FROM dim_calendar
    CROSS JOIN combos
),
daily_flow AS (
    SELECT
        s.ticket_date,
        s.area_key,
        s.category_key,
        COALESCE(cr.tickets_created, 0) AS tickets_created,
        COALESCE(cl.tickets_closed, 0) AS tickets_closed,
        cl.avg_resolution_hours
    FROM spine AS s
    LEFT JOIN created_daily AS cr
        ON s.ticket_date = cr.ticket_date
       AND s.area_key = cr.area_key
       AND s.category_key = cr.category_key
    LEFT JOIN closed_daily AS cl
        ON s.ticket_date = cl.ticket_date
       AND s.area_key = cl.area_key
       AND s.category_key = cl.category_key
),
with_backlog AS (
    SELECT
        ticket_date,
        area_key,
        category_key,
        tickets_created,
        tickets_closed,
        SUM(tickets_created - tickets_closed) OVER (
            PARTITION BY area_key, category_key
            ORDER BY ticket_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS tickets_open,
        avg_resolution_hours
    FROM daily_flow
)
SELECT
    ticket_date,
    area_key,
    category_key,
    tickets_created,
    tickets_closed,
    tickets_open,
    avg_resolution_hours
FROM with_backlog
WHERE tickets_created > 0
   OR tickets_closed > 0
   OR tickets_open > 0
ORDER BY
    ticket_date,
    area_key,
    category_key;
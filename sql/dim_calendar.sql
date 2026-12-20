-- dim_calendar: Calendar lookup covering ticket creation and resolution dates for reporting cuts.
-- Grain: one row per calendar_date.

CREATE OR REPLACE TABLE dim_calendar AS
WITH bounds AS (
    SELECT
        MIN(CAST(created_at AS DATE)) AS min_date,
        MAX(COALESCE(CAST(closed_at AS DATE), CAST(created_at AS DATE))) AS max_date
    FROM tickets_clean
    WHERE created_at IS NOT NULL
)
SELECT
    CAST(d AS DATE) AS calendar_date,
    EXTRACT(YEAR FROM d) AS year_num,
    EXTRACT(MONTH FROM d) AS month_num,
    STRFTIME(d, '%Y-%m') AS month_key,
    EXTRACT(DAY FROM d) AS day_num,
    STRFTIME(d, '%W') AS week_of_year
FROM bounds,
UNNEST(GENERATE_SERIES(min_date, max_date, INTERVAL 1 DAY)) AS t(d);
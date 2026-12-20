-- dim_area: Normalized service area dimension; missing areas map to 'Unallocated' per BRD rule 5.
-- Grain: one row per unique normalized area_key.

CREATE OR REPLACE TABLE dim_area AS
SELECT
    ROW_NUMBER() OVER (ORDER BY area_key) AS area_key,
    area_key AS area_name
FROM (
    SELECT DISTINCT
        COALESCE(NULLIF(TRIM(area_clean), ''), 'Unallocated') AS area_key
    FROM tickets_clean
)
ORDER BY area_key;
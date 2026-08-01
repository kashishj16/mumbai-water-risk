-- 04_days_of_supply.sql
-- Days of supply remaining at the current draw rate -- the metric BMC itself
-- quotes publicly ("stock enough for N days"), so it is externally checkable.
--
-- Draw rate assumption: 3,850 MLD (BMC's stated supply to the city).
-- Stated as a parameter, not buried, because the answer is linear in it.

WITH params(daily_draw_mld) AS (SELECT 3850.0),
latest AS (
    SELECT MAX(obs_date) AS d FROM lake_snapshot WHERE lake <> 'SYSTEM_TOTAL'
)
SELECT
    l.obs_date,
    l.lake,
    l.stock_pct,
    CAST(l.stock_ml AS INTEGER)                 AS stock_ml,
    r.useful_capacity_ml,
    r.treatment_plant,
    ROUND(100.0 * r.useful_capacity_ml
          / (SELECT SUM(useful_capacity_ml) FROM lake_reference), 1) AS pct_of_system_capacity,
    ROUND(l.stock_ml / (SELECT daily_draw_mld FROM params), 1)       AS days_if_sole_source
FROM lake_snapshot l
JOIN lake_reference r ON r.lake = l.lake
WHERE l.obs_date = (SELECT d FROM latest)
  AND l.lake <> 'SYSTEM_TOTAL'
ORDER BY l.stock_ml DESC;

-- 05_year_on_year.sql
-- Same-calendar-date comparison across years. Mumbai's monsoon makes absolute
-- dates meaningful: 15 July 2026 is comparable to 15 July 2025.
--
-- This is the query that shows the 2026 "fall to 49.73%" headline was a
-- year-on-year comparison, not a downward trend.

SELECT
    substr(obs_date, 6, 5)                      AS month_day,
    MAX(CASE WHEN substr(obs_date,1,4)='2024' THEN system_stock_pct END) AS y2024,
    MAX(CASE WHEN substr(obs_date,1,4)='2025' THEN system_stock_pct END) AS y2025,
    MAX(CASE WHEN substr(obs_date,1,4)='2026' THEN system_stock_pct END) AS y2026,
    ROUND(
      MAX(CASE WHEN substr(obs_date,1,4)='2026' THEN system_stock_pct END)
    - MAX(CASE WHEN substr(obs_date,1,4)='2025' THEN system_stock_pct END), 2
    )                                           AS y2026_vs_y2025
FROM system_stock
GROUP BY month_day
HAVING COUNT(*) > 1
ORDER BY month_day;

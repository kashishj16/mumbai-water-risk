-- 03_case_2026.sql
-- The 2026 case study: reservoir trajectory through July 2026, annotated with
-- what BMC did on each date.
--
-- If the cuts were driven by scarcity, stock should be FALLING across them.

SELECT
    s.obs_date,
    s.system_stock_pct,
    CAST(s.system_stock_ml AS INTEGER)          AS system_stock_ml,
    ROUND(s.system_stock_pct
          - LAG(s.system_stock_pct) OVER (ORDER BY s.obs_date), 2) AS change_since_prev,
    GROUP_CONCAT(e.action || ' ' || e.pct_cut || '% (' || e.cause_category || ')')
                                                AS bmc_action_that_day
FROM system_stock s
LEFT JOIN water_cut_events e ON e.event_date = s.obs_date
WHERE s.obs_date >= '2026-01-01'
GROUP BY s.obs_date, s.system_stock_pct, s.system_stock_ml
ORDER BY s.obs_date;

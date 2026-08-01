-- 02_cause_breakdown.sql
-- Group the cut events by the cause BMC actually stated, and show the storage
-- level associated with each cause. If scarcity explained Mumbai's cuts, every
-- row here would sit in the "scarcity" bucket at low stock.

SELECT
    cause_category,
    COUNT(*)                                    AS events,
    SUM(CASE WHEN action = 'imposed' THEN 1 ELSE 0 END)   AS imposed,
    SUM(CASE WHEN action = 'retained' THEN 1 ELSE 0 END)  AS retained,
    SUM(CASE WHEN action = 'withdrawn' THEN 1 ELSE 0 END) AS withdrawn,
    ROUND(AVG(system_stock_pct), 1)             AS avg_stock_pct_when_known,
    ROUND(MIN(system_stock_pct), 1)             AS min_stock_pct,
    ROUND(MAX(system_stock_pct), 1)             AS max_stock_pct,
    SUM(CASE WHEN confidence = 'verified' THEN 1 ELSE 0 END) AS verified_rows
FROM water_cut_events
GROUP BY cause_category
ORDER BY events DESC;

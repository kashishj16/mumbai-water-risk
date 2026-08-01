-- 01_cut_audit.sql
-- THE CENTRAL QUERY.
-- Every BMC water-supply cut we could document, joined to the reservoir stock
-- that was actually in the lakes when it was announced.
--
-- The question: does low storage explain Mumbai's water cuts?

SELECT
    e.event_date,
    e.action,
    e.pct_cut                                   AS cut_pct,
    e.cause_category,
    COALESCE(e.system_stock_pct, s.system_stock_pct) AS stock_pct_at_event,
    e.stock_as_of                               AS stock_measured_on,
    -- A stock reading is only evidence about a cut if it was taken near the
    -- announcement. The 2018 row carries an August reading against a November
    -- announcement; flag it rather than let it read as stock-at-announcement.
    CASE
        WHEN e.stock_as_of IS NULL THEN 'no stock reading'
        WHEN ABS(julianday(e.stock_as_of) - julianday(e.event_date)) <= 7
            THEN 'contemporaneous'
        ELSE 'STOCK NOT CONTEMPORANEOUS - do not interpret'
    END                                         AS stock_usability,
    CASE
        WHEN COALESCE(e.system_stock_pct, s.system_stock_pct) IS NULL THEN 'unknown'
        WHEN e.stock_as_of IS NOT NULL
             AND ABS(julianday(e.stock_as_of) - julianday(e.event_date)) > 7 THEN 'unusable'
        WHEN COALESCE(e.system_stock_pct, s.system_stock_pct) < 30 THEN 'low (<30%)'
        WHEN COALESCE(e.system_stock_pct, s.system_stock_pct) < 60 THEN 'moderate (30-60%)'
        ELSE 'high (>60%)'
    END                                         AS stock_band,
    e.confidence,
    substr(e.stated_reason, 1, 70)              AS stated_reason
FROM water_cut_events e
LEFT JOIN system_stock s
       ON s.obs_date = e.stock_as_of
ORDER BY e.event_date;

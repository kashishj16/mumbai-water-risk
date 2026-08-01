-- 06_bhatsa_official.sql
-- The officially-sourced spine: Bhatsa weekly live storage from the Central
-- Water Commission Reservoir Storage Bulletin, 2020-2024.
--
-- Bhatsa is ~49.5% of Mumbai's useful storage and is the reservoir named in
-- BMC's stated reason for the 14 July 2026 cut, so its official series is the
-- single most relevant government-published number for this project.
--
-- CWC publishes current %, last-year % and 10-year-average % side by side,
-- which gives a free anomaly measure: how far below its own 10-year norm was
-- Bhatsa in each monsoon?

SELECT
    substr(reading_date, 1, 4)                      AS year,
    COUNT(*)                                        AS weekly_readings,
    ROUND(MIN(pct_of_live_cap), 1)                   AS min_pct,
    ROUND(MAX(pct_of_live_cap), 1)                   AS max_pct,
    ROUND(AVG(pct_of_live_cap), 1)                   AS avg_pct,
    ROUND(AVG(pct_10yr_avg), 1)                      AS avg_10yr_norm,
    ROUND(AVG(pct_of_live_cap) - AVG(pct_10yr_avg), 1) AS vs_10yr_norm,
    CASE
        WHEN AVG(pct_of_live_cap) - AVG(pct_10yr_avg) < -10 THEN 'well below norm'
        WHEN AVG(pct_of_live_cap) - AVG(pct_10yr_avg) <  -3 THEN 'below norm'
        WHEN AVG(pct_of_live_cap) - AVG(pct_10yr_avg) >   3 THEN 'above norm'
        ELSE 'near norm'
    END                                             AS assessment
FROM cwc_bhatsa
GROUP BY year
ORDER BY year;

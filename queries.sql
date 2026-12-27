-- One tidy result: indicator, date, value.
-- Growth rates compare each observation with the same period one year earlier.
-- The self-join matches on the calendar date, so a missing period cannot shift the comparison.
WITH year_over_year AS (
    SELECT now.series,
           now.date,
           100.0 * (now.value / before.value - 1) AS value
    FROM observations AS now
    JOIN observations AS before
      ON before.series = now.series
     AND before.date = date(now.date, '-1 year')
    WHERE now.series IN ('real_gdp', 'cpi', 'new_home_prices')
)
SELECT CASE series
           WHEN 'real_gdp' THEN 'gdp_growth'
           WHEN 'cpi' THEN 'inflation'
           ELSE 'new_home_price_growth'
       END AS indicator,
       date,
       value
FROM year_over_year
UNION ALL
SELECT series, date, value
FROM observations
WHERE series NOT IN ('real_gdp', 'cpi', 'new_home_prices')
ORDER BY indicator, date;

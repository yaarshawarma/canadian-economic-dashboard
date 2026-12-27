-- One tidy result: indicator, date, value.
-- Growth rates compare each observation with the same period one year earlier.
-- The self-join matches on the calendar date, so a missing period cannot shift the comparison.
WITH year_over_year AS (
    SELECT now.series, now.date, 100.0 * (now.value / before.value - 1) AS value
    FROM observations AS now
    JOIN observations AS before
      ON before.series = now.series
     AND before.date = date(now.date, '-1 year')
    WHERE now.series IN ('real_gdp', 'cpi', 'new_home_prices')
),
yearly_prices AS (
    SELECT strftime('%Y', date) AS year, AVG(value) AS level
    FROM observations
    WHERE series = 'cpi'
    GROUP BY year
),
-- Wages in the dollars of the latest year with wage data.
real_wages AS (
    SELECT strftime('%Y', wage.date) || '-07-01' AS date,
           wage.value * latest.level / prices.level AS value
    FROM observations AS wage
    JOIN yearly_prices AS prices ON prices.year = strftime('%Y', wage.date)
    JOIN yearly_prices AS latest
      ON latest.year = (SELECT strftime('%Y', MAX(date)) FROM observations WHERE series = 'hourly_wage')
    WHERE wage.series = 'hourly_wage'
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
SELECT 'real_wage', date, value FROM real_wages
UNION ALL
-- Yearly figures describe the whole year, so they are placed in the middle of it.
SELECT 'inequality', strftime('%Y', date) || '-07-01', 100.0 * value
FROM observations WHERE series = 'gini'
UNION ALL
SELECT series, date, value
FROM observations
WHERE series IN ('unemployment', 'bank_rate', 'household_debt', 'federal_debt')
ORDER BY indicator, date;

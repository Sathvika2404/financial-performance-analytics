-- a04: revenue forecast accuracy by source (character), FY2019–FY2026 (core scope).
-- Forecast error = actual / budget − 1. MAPE = mean of |error| across years, an accuracy measure
-- that doesn't let over- and under-forecasts cancel out. Bias = mean signed error.
WITH r AS (
    SELECT acc.character AS revenue_source, f.fiscal_year,
           SUM(f.budget_amount) AS budget, SUM(f.actual_amount) AS actual
    FROM fact_budget_actual f JOIN dim_account acc USING (side, character_code, object_code)
    WHERE f.in_core_scope AND f.side = 'Revenue'
    GROUP BY ALL
    HAVING SUM(f.budget_amount) > 0
)
SELECT revenue_source,
       COUNT(*)                                             AS years,
       SUM(budget) FILTER (WHERE fiscal_year = 2026)        AS budget_fy2026,
       SUM(actual) FILTER (WHERE fiscal_year = 2026)        AS actual_fy2026,
       ROUND(AVG(ABS(actual / budget - 1)), 6)              AS mape,
       ROUND(AVG(actual / budget - 1), 6)                   AS mean_bias,
       ROUND(MIN(actual / budget - 1), 6)                   AS worst_under,
       ROUND(MAX(actual / budget - 1), 6)                   AS worst_over,
       SUM(actual - budget)                                 AS cumulative_variance
FROM r
GROUP BY revenue_source
ORDER BY budget_fy2026 DESC NULLS LAST

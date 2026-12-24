-- a03: operating spending by character (cost category): actuals by year, share of FY2026,
-- growth FY2019→FY2026 (CAGR over 7 years), and FY2026 budget variance.
WITH c AS (
    SELECT acc.character, f.fiscal_year,
           SUM(f.budget_amount) AS budget, SUM(f.actual_amount) AS actual
    FROM fact_budget_actual f JOIN dim_account acc USING (side, character_code, object_code)
    WHERE f.in_core_scope AND f.side = 'Spending'
    GROUP BY ALL
)
SELECT character,
       SUM(actual) FILTER (WHERE fiscal_year = 2019)                         AS actual_fy2019,
       SUM(actual) FILTER (WHERE fiscal_year = 2026)                         AS actual_fy2026,
       SUM(budget) FILTER (WHERE fiscal_year = 2026)                         AS budget_fy2026,
       actual_fy2026 - budget_fy2026                                         AS variance_fy2026,
       ROUND(actual_fy2026 / SUM(actual_fy2026) OVER (), 6)                  AS share_fy2026,
       CASE WHEN actual_fy2019 > 0 THEN ROUND(POWER(actual_fy2026 / actual_fy2019, 1.0 / 7) - 1, 6) END
                                                                             AS cagr_fy2019_fy2026
FROM c
GROUP BY character
HAVING ABS(COALESCE(actual_fy2026, 0)) + ABS(COALESCE(budget_fy2026, 0)) > 0
ORDER BY actual_fy2026 DESC NULLS LAST

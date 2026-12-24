-- a07: departments with a persistent spending variance pattern across FY2019–FY2026.
-- Only departments with a budget in at least 6 of the 8 years and an average budget > $10M.
WITH d AS (
    SELECT fiscal_year, department_code, SUM(budget_amount) AS budget, SUM(actual_amount) AS actual
    FROM fact_budget_actual
    WHERE in_core_scope AND side = 'Spending'
    GROUP BY ALL
    HAVING SUM(budget_amount) > 0
)
SELECT d.department_code, dd.department, dd.org_group,
       COUNT(*)                                          AS years_budgeted,
       ROUND(AVG(budget), 2)                             AS avg_budget,
       COUNT(*) FILTER (WHERE actual > budget)           AS years_over,
       COUNT(*) FILTER (WHERE actual < budget)           AS years_under,
       ROUND(AVG(actual / budget - 1), 6)                AS avg_variance_pct,
       ROUND(AVG(ABS(actual / budget - 1)), 6)           AS avg_abs_variance_pct,
       SUM(actual - budget)                              AS cumulative_variance,
       CASE WHEN COUNT(*) FILTER (WHERE actual > budget) >= 6 THEN 'Persistently over'
            WHEN COUNT(*) FILTER (WHERE actual < budget) >= 6 THEN 'Persistently under'
            ELSE 'Mixed' END                             AS pattern
FROM d JOIN dim_department dd USING (department_code)
GROUP BY ALL
HAVING COUNT(*) >= 6 AND AVG(budget) > 10e6
ORDER BY cumulative_variance DESC

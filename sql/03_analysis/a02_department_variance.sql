-- a02: spending variance by department and fiscal year (core scope).
-- Flag rule: |variance| > 5% AND > $1M, so small departments with tiny budgets don't dominate.
WITH d AS (
    SELECT fiscal_year, department_code,
           SUM(budget_amount) AS budget, SUM(actual_amount) AS actual
    FROM fact_budget_actual
    WHERE in_core_scope AND side = 'Spending'
    GROUP BY ALL
)
SELECT d.fiscal_year, d.department_code, dd.department, dd.org_group,
       d.budget, d.actual,
       d.actual - d.budget                                         AS variance,
       CASE WHEN d.budget > 0 THEN ROUND(d.actual / d.budget - 1, 6) END AS variance_pct,
       CASE WHEN d.budget > 0 AND ABS(d.actual / d.budget - 1) > 0.05 AND ABS(d.actual - d.budget) > 1e6
            THEN CASE WHEN d.actual > d.budget THEN 'Over budget' ELSE 'Under budget' END
            ELSE 'Within tolerance' END                            AS variance_flag
FROM d JOIN dim_department dd USING (department_code)
WHERE d.budget <> 0 OR d.actual <> 0
ORDER BY d.fiscal_year, ABS(d.actual - d.budget) DESC

-- a09: FY2026 spending variance bridge: the departments that explain the total variance.
-- Top 8 by absolute variance shown individually, the rest grouped as "All other departments".
WITH d AS (
    SELECT department_code, SUM(actual_amount - budget_amount) AS variance
    FROM fact_budget_actual
    WHERE in_core_scope AND side = 'Spending' AND fiscal_year = 2026
    GROUP BY department_code
),
r AS (
    SELECT d.*, dd.department, ROW_NUMBER() OVER (ORDER BY ABS(variance) DESC) AS rk
    FROM d JOIN dim_department dd USING (department_code)
)
SELECT CASE WHEN rk <= 8 THEN department ELSE 'All other departments' END AS bridge_step,
       MIN(rk) AS step_order,
       SUM(variance) AS variance
FROM r
GROUP BY bridge_step
ORDER BY step_order

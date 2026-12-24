-- a06: overtime overrun by department, FY2019–FY2026 cumulative and FY2026.
WITH d AS (
    SELECT f.department_code, f.fiscal_year,
           SUM(f.budget_amount) AS ot_budget, SUM(f.actual_amount) AS ot_actual
    FROM fact_budget_actual f JOIN dim_account acc USING (side, character_code, object_code)
    WHERE f.in_core_scope AND f.side = 'Spending' AND acc.is_overtime
    GROUP BY ALL
)
SELECT d.department_code, dd.department,
       SUM(ot_budget)                                                  AS ot_budget_8yr,
       SUM(ot_actual)                                                  AS ot_actual_8yr,
       SUM(ot_actual - ot_budget)                                      AS ot_overrun_8yr,
       SUM(ot_actual - ot_budget) FILTER (WHERE fiscal_year = 2026)    AS ot_overrun_fy2026,
       COUNT(*) FILTER (WHERE ot_actual > ot_budget)                   AS years_over_budget,
       ROUND(SUM(ot_actual - ot_budget) / SUM(SUM(ot_actual - ot_budget)) OVER (), 6) AS share_of_total_overrun
FROM d JOIN dim_department dd USING (department_code)
GROUP BY ALL
HAVING SUM(ot_actual) <> 0 OR SUM(ot_budget) <> 0
ORDER BY ot_overrun_8yr DESC

-- a05: overtime budget vs actual by year, and the permanent-salary line that offsets it.
-- Tests the hypothesis "overtime overruns are funded by salary savings from vacancies".
WITH s AS (
    SELECT f.fiscal_year,
           SUM(f.budget_amount) FILTER (WHERE acc.is_overtime)                                    AS ot_budget,
           SUM(f.actual_amount) FILTER (WHERE acc.is_overtime)                                    AS ot_actual,
           SUM(f.budget_amount) FILTER (WHERE acc.object = 'Permanent Salaries - Misc')           AS perm_budget,
           SUM(f.actual_amount) FILTER (WHERE acc.object = 'Permanent Salaries - Misc')           AS perm_actual,
           SUM(f.actual_amount) FILTER (WHERE acc.character = 'Salaries')                         AS salaries_actual
    FROM fact_budget_actual f JOIN dim_account acc USING (side, character_code, object_code)
    WHERE f.in_core_scope AND f.side = 'Spending'
    GROUP BY f.fiscal_year
)
SELECT fiscal_year, ot_budget, ot_actual,
       ot_actual - ot_budget                         AS ot_variance,
       ROUND(ot_actual / ot_budget - 1, 6)           AS ot_variance_pct,
       perm_budget, perm_actual,
       perm_actual - perm_budget                     AS perm_variance,
       ROUND(ot_actual / salaries_actual, 6)         AS ot_share_of_salaries
FROM s
ORDER BY fiscal_year

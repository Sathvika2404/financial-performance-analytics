-- a10: personnel vs non-personnel spending share and growth by year (actuals, core scope).
SELECT f.fiscal_year,
       SUM(f.actual_amount) FILTER (WHERE acc.account_group = 'Personnel')      AS personnel_actual,
       SUM(f.actual_amount) FILTER (WHERE acc.account_group = 'Non-personnel')  AS non_personnel_actual,
       ROUND(personnel_actual / (personnel_actual + non_personnel_actual), 6)   AS personnel_share,
       SUM(f.actual_amount) FILTER (WHERE acc.character = 'Mandatory Fringe Benefits') AS fringe_actual,
       ROUND(fringe_actual / SUM(f.actual_amount) FILTER (WHERE acc.character = 'Salaries'), 6) AS fringe_to_salary_ratio
FROM fact_budget_actual f JOIN dim_account acc USING (side, character_code, object_code)
WHERE f.in_core_scope AND f.side = 'Spending'
GROUP BY f.fiscal_year
ORDER BY f.fiscal_year

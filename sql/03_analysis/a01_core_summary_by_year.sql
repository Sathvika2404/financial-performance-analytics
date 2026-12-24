-- a01: General Fund operating budget vs actual by fiscal year (core scope).
-- Operating surplus = revenue − spending. Budgets are balanced using sources that are excluded here
-- (fund balance, transfers), so the *budgeted* operating result is usually not zero.
SELECT
    fiscal_year,
    SUM(budget_amount) FILTER (WHERE side = 'Revenue')                              AS revenue_budget,
    SUM(actual_amount) FILTER (WHERE side = 'Revenue')                              AS revenue_actual,
    SUM(budget_amount) FILTER (WHERE side = 'Spending')                             AS spending_budget,
    SUM(actual_amount) FILTER (WHERE side = 'Spending')                             AS spending_actual,
    revenue_actual - revenue_budget                                                  AS revenue_variance,
    ROUND(revenue_actual / revenue_budget - 1, 6)                                    AS revenue_variance_pct,
    spending_actual - spending_budget                                                AS spending_variance,
    ROUND(spending_actual / spending_budget - 1, 6)                                  AS spending_variance_pct,
    revenue_budget - spending_budget                                                 AS operating_result_budget,
    revenue_actual - spending_actual                                                 AS operating_result_actual,
    ROUND(spending_actual / LAG(spending_actual) OVER (ORDER BY fiscal_year) - 1, 6) AS spending_actual_yoy,
    ROUND(revenue_actual / LAG(revenue_actual) OVER (ORDER BY fiscal_year) - 1, 6)   AS revenue_actual_yoy
FROM fact_budget_actual
WHERE in_core_scope
GROUP BY fiscal_year
ORDER BY fiscal_year

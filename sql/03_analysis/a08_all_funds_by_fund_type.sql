-- a08: all-funds context (actuals, excluding transfers): revenue, spending and operating result by
-- fund type for FY2026, plus the share of spending in the General Fund core scope.
SELECT fund_type,
       SUM(actual_amount) FILTER (WHERE side = 'Revenue' AND NOT is_non_revenue_source AND NOT is_recovery)  AS revenue_actual,
       SUM(actual_amount) FILTER (WHERE side = 'Spending' AND NOT is_non_revenue_source)                     AS spending_actual,
       revenue_actual - spending_actual                                                                       AS operating_result
FROM fact_budget_actual
WHERE fiscal_year = 2026 AND NOT is_transfer
GROUP BY fund_type
ORDER BY spending_actual DESC NULLS LAST

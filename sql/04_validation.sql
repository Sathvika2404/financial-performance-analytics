-- 04_validation.sql: data-quality and reconciliation checks. One row per check.
-- `failures` must be 0 for severity = error (the pipeline exits non-zero otherwise);
-- severity = warn rows are documented data characteristics, reported in docs/03_data_quality.md.
CREATE OR REPLACE TABLE validation_results AS
SELECT * FROM (
    -- ---------- completeness and typing
    SELECT 'staged budget rows = raw rows' AS check_name, 'error' AS severity,
           ABS((SELECT COUNT(*) FROM stg_budget) - (SELECT COUNT(*) FROM read_csv('{raw}/sf_budget.csv', all_varchar = true))) AS failures
    UNION ALL SELECT 'staged actual rows = raw rows', 'error',
           ABS((SELECT COUNT(*) FROM stg_actuals) - (SELECT COUNT(*) FROM read_csv('{raw}/sf_actuals.csv', all_varchar = true)))
    UNION ALL SELECT 'no NULL keys in staged budget', 'error',
           (SELECT COUNT(*) FROM stg_budget WHERE fiscal_year IS NULL OR side IS NULL OR department_code IS NULL
               OR character_code IS NULL OR object_code IS NULL OR fund_type IS NULL OR amount IS NULL)
    UNION ALL SELECT 'no NULL keys in staged actuals', 'error',
           (SELECT COUNT(*) FROM stg_actuals WHERE fiscal_year IS NULL OR side IS NULL OR department_code IS NULL
               OR character_code IS NULL OR object_code IS NULL OR fund_type IS NULL OR amount IS NULL)
    UNION ALL SELECT 'only complete fiscal years FY2019-FY2026 loaded', 'error',
           (SELECT COUNT(*) FROM (SELECT fiscal_year FROM stg_budget UNION ALL SELECT fiscal_year FROM stg_actuals)
             WHERE fiscal_year NOT BETWEEN 2019 AND 2026)
    UNION ALL SELECT 'side is Revenue or Spending', 'error',
           (SELECT COUNT(*) FROM (SELECT side FROM stg_budget UNION ALL SELECT side FROM stg_actuals)
             WHERE side NOT IN ('Revenue', 'Spending'))
    -- ---------- source integrity
    UNION ALL SELECT 'adopted budget balanced each year within $10 (revenue = spending, all funds)', 'error',
           (SELECT COUNT(*) FROM (SELECT fiscal_year,
                   SUM(amount) FILTER (WHERE side = 'Revenue') - SUM(amount) FILTER (WHERE side = 'Spending') AS gap
                   FROM stg_budget GROUP BY fiscal_year) WHERE ABS(gap) > 10)
    UNION ALL SELECT 'DQ fiscal years where the adopted budget is off balance by $1-$10 (source rounding)', 'warn',
           (SELECT COUNT(*) FROM (SELECT fiscal_year,
                   SUM(amount) FILTER (WHERE side = 'Revenue') - SUM(amount) FILTER (WHERE side = 'Spending') AS gap
                   FROM stg_budget GROUP BY fiscal_year) WHERE ABS(gap) BETWEEN 0.005 AND 10)
    -- ---------- model integrity
    UNION ALL SELECT 'fact grain unique', 'error',
           (SELECT COUNT(*) - COUNT(DISTINCT (fiscal_year, side, department_code, character_code, object_code, fund_type, fund_category))
              FROM fact_budget_actual)
    UNION ALL SELECT 'fact budget total = staged budget total (to the cent)', 'error',
           (SELECT (ABS((SELECT SUM(budget_amount) FROM fact_budget_actual) - (SELECT SUM(amount) FROM stg_budget)) > 0.01)::INT)
    UNION ALL SELECT 'fact actual total = staged actuals excl. related govt units (to the cent)', 'error',
           (SELECT (ABS((SELECT SUM(actual_amount) FROM fact_budget_actual)
                      - (SELECT SUM(amount) FROM stg_actuals WHERE NOT is_related_govt_unit)) > 0.01)::INT)
    UNION ALL SELECT 'fact.department_code in dim_department', 'error',
           (SELECT COUNT(*) FROM fact_budget_actual ANTI JOIN dim_department USING (department_code))
    UNION ALL SELECT 'fact account in dim_account', 'error',
           (SELECT COUNT(*) FROM fact_budget_actual ANTI JOIN dim_account USING (side, character_code, object_code))
    UNION ALL SELECT 'fact.fiscal_year in dim_fiscal_year', 'error',
           (SELECT COUNT(*) FROM fact_budget_actual ANTI JOIN dim_fiscal_year USING (fiscal_year))
    UNION ALL SELECT 'dimension keys unique', 'error',
           (SELECT (SELECT COUNT(*) - COUNT(DISTINCT department_code) FROM dim_department)
                 + (SELECT COUNT(*) - COUNT(DISTINCT (side, character_code, object_code)) FROM dim_account))
    UNION ALL SELECT 'variance = actual - budget on every line', 'error',
           (SELECT COUNT(*) FROM fact_budget_actual WHERE variance_amount <> actual_amount - budget_amount)
    -- ---------- analysis reconciliation
    UNION ALL SELECT 'a01 spending actual = core-scope fact total', 'error',
           (SELECT (ABS((SELECT SUM(spending_actual) FROM a01_core_summary_by_year)
                      - (SELECT SUM(actual_amount) FROM fact_budget_actual WHERE in_core_scope AND side = 'Spending')) > 0.01)::INT)
    UNION ALL SELECT 'a02 department variances sum to a01 spending variance (each year)', 'error',
           (SELECT COUNT(*) FROM a01_core_summary_by_year y
              JOIN (SELECT fiscal_year, SUM(variance) v FROM a02_department_variance GROUP BY 1) d USING (fiscal_year)
             WHERE ABS(y.spending_variance - d.v) > 0.01)
    UNION ALL SELECT 'a09 bridge steps sum to FY2026 spending variance', 'error',
           (SELECT (ABS((SELECT SUM(variance) FROM a09_variance_bridge_fy2026)
                      - (SELECT spending_variance FROM a01_core_summary_by_year WHERE fiscal_year = 2026)) > 0.01)::INT)
    UNION ALL SELECT 'a03 cost categories sum to FY2026 core spending', 'error',
           (SELECT (ABS((SELECT SUM(actual_fy2026) FROM a03_cost_category_trend)
                      - (SELECT spending_actual FROM a01_core_summary_by_year WHERE fiscal_year = 2026)) > 0.01)::INT)
    UNION ALL SELECT 'a06 overtime overrun by department sums to a05 total', 'error',
           (SELECT (ABS((SELECT SUM(ot_overrun_8yr) FROM a06_overtime_by_department)
                      - (SELECT SUM(ot_variance) FROM a05_overtime_vs_budget)) > 0.01)::INT)
    UNION ALL SELECT 'no core-scope department budget is more than 50% above its actual (allocation leak guard)', 'error',
           (SELECT COUNT(*) FROM a02_department_variance WHERE actual > 50e6 AND budget > actual * 1.5)
    UNION ALL SELECT 'internal allocations (GFSUP) net to zero per fiscal year', 'error',
           (SELECT COUNT(*) FROM (SELECT fiscal_year, SUM(amount) s FROM stg_budget WHERE character ILIKE 'GFSUP%'
             GROUP BY 1) WHERE ABS(s) > 1)
    -- ---------- documented characteristics (not data errors)
    UNION ALL SELECT 'DQ actual rows flagged related government unit (excluded)', 'warn',
           (SELECT COUNT(*) FROM stg_actuals WHERE is_related_govt_unit)
    UNION ALL SELECT 'DQ negative actual lines (refunds, reversals; kept)', 'warn',
           (SELECT COUNT(*) FROM stg_actuals WHERE amount < 0)
    UNION ALL SELECT 'DQ core spending lines with actuals but no budget', 'warn',
           (SELECT COUNT(*) FROM fact_budget_actual WHERE in_core_scope AND side = 'Spending' AND budget_amount = 0 AND actual_amount <> 0)
    UNION ALL SELECT 'DQ department codes whose name changed in the period', 'warn',
           (SELECT COUNT(*) FROM (SELECT department_code FROM stg_budget GROUP BY 1 HAVING COUNT(DISTINCT department) > 1))
) t;

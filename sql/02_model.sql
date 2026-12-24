-- 02_model.sql: budget-vs-actual star schema.
--
-- Grain of fact_budget_actual: fiscal year × side (Revenue/Spending) × department × character ×
-- object × fund type × fund category. Budget and actuals are aggregated to this grain separately
-- and FULL OUTER JOINed, so a line that was budgeted but never spent (or spent without a budget)
-- is kept with a zero on the other side instead of disappearing.
--
-- Classification flags (decided in docs/04_cleaning_transformation.md):
--   is_transfer   transfers and internal allocations between funds/departments. Counting them would
--                 double count money that is spent once by the receiving department. Includes the
--                 FY2019-only "GFSUP GENERAL FUND SUPPORT" allocation (positive in each department,
--                 offset by -$3.3B in General City) and "Carry-Forward Budgets Only" lines.
--   is_non_revenue_source  budget-only balancing items that are not revenue: unappropriated fund
--                 balance (prior-year savings used as a source) and retained revenue reserves.
--   is_recovery   expenditure recoveries: reimbursements from other departments for services.
--   in_core_scope General Fund + Operating fund category + not a transfer/non-revenue/recovery
--                 line. This is the like-for-like view used for budget-vs-actual KPIs.
-- Related government units (actuals only, about 3% of rows) are excluded from the fact; the budget
-- has no equivalent flag, so keeping them would inflate actuals.

CREATE OR REPLACE TABLE fact_budget_actual AS
WITH b AS (
    SELECT fiscal_year, side, department_code, character_code, object_code, fund_type, fund_category,
           SUM(amount) AS budget_amount
    FROM stg_budget
    GROUP BY ALL
),
a AS (
    SELECT fiscal_year, side, department_code, character_code, object_code, fund_type, fund_category,
           SUM(amount) AS actual_amount
    FROM stg_actuals
    WHERE NOT is_related_govt_unit
    GROUP BY ALL
),
j AS (
    SELECT
        COALESCE(b.fiscal_year, a.fiscal_year)         AS fiscal_year,
        COALESCE(b.side, a.side)                       AS side,
        COALESCE(b.department_code, a.department_code) AS department_code,
        COALESCE(b.character_code, a.character_code)   AS character_code,
        COALESCE(b.object_code, a.object_code)         AS object_code,
        COALESCE(b.fund_type, a.fund_type)             AS fund_type,
        COALESCE(b.fund_category, a.fund_category)     AS fund_category,
        COALESCE(b.budget_amount, 0)                   AS budget_amount,
        COALESCE(a.actual_amount, 0)                   AS actual_amount
    FROM b
    FULL OUTER JOIN a
      ON  b.fiscal_year = a.fiscal_year AND b.side = a.side AND b.department_code = a.department_code
      AND b.character_code = a.character_code AND b.object_code = a.object_code
      AND b.fund_type = a.fund_type AND b.fund_category = a.fund_category
)
SELECT
    ROW_NUMBER() OVER (ORDER BY fiscal_year, side, department_code, character_code, object_code,
                       fund_type, fund_category)                     AS line_key,
    j.*,
    j.actual_amount - j.budget_amount                                AS variance_amount,
    acc.is_transfer, acc.is_non_revenue_source, acc.is_recovery,
    (j.fund_type = 'General Fund' AND j.fund_category = 'Operating'
     AND NOT acc.is_transfer AND NOT acc.is_non_revenue_source AND NOT acc.is_recovery) AS in_core_scope
FROM j
JOIN (
    SELECT DISTINCT side, character_code, object_code,
        (character ILIKE '%transfer%' OR character ILIKE '%xfer%'
         OR character ILIKE 'GFSUP%' OR character = 'Carry-Forward Budgets Only') AS is_transfer,
        character IN ('Unappropriated Fund Balance', 'Unappropriated Rev Retained',
                      'Unappropriated Rev-Designated', 'Prior Year Designated Reserve') AS is_non_revenue_source,
        character = 'Expenditure Recovery'                                     AS is_recovery
    FROM (SELECT side, character_code, object_code, ANY_VALUE(character) AS character
          FROM (SELECT side, character_code, object_code, character FROM stg_budget
                UNION ALL SELECT side, character_code, object_code, character FROM stg_actuals)
          GROUP BY ALL)
) acc USING (side, character_code, object_code);

-- Department dimension: one row per code, with the most recent name and organization group.
-- Codes are stable across the period; names change (e.g. punctuation, reorganizations), so the
-- latest name is used everywhere for consistent labelling.
CREATE OR REPLACE TABLE dim_department AS
SELECT department_code,
       ARG_MAX(department, fiscal_year)  AS department,
       ARG_MAX(org_group, fiscal_year)   AS org_group,
       MIN(fiscal_year)                  AS first_fiscal_year,
       MAX(fiscal_year)                  AS last_fiscal_year
FROM (SELECT fiscal_year, department_code, department, org_group FROM stg_budget
      UNION ALL SELECT fiscal_year, department_code, department, org_group FROM stg_actuals)
GROUP BY department_code;

-- Account dimension: character (category) → object (account), per side.
CREATE OR REPLACE TABLE dim_account AS
SELECT side, character_code, object_code,
       ARG_MAX(character, fiscal_year) AS character,
       ARG_MAX(object, fiscal_year)    AS object,
       CASE
         WHEN side = 'Spending' AND ARG_MAX(character, fiscal_year) IN ('Salaries', 'Mandatory Fringe Benefits')
              THEN 'Personnel'
         WHEN side = 'Spending' THEN 'Non-personnel'
         WHEN ARG_MAX(character, fiscal_year) IN ('Property Taxes', 'Business Taxes', 'Other Local Taxes') THEN 'Local taxes'
         WHEN ARG_MAX(character, fiscal_year) LIKE 'Intergovernmental%' THEN 'Intergovernmental'
         ELSE 'Other revenue'
       END AS account_group,
       ARG_MAX(object, fiscal_year) = 'Overtime' AS is_overtime
FROM (SELECT fiscal_year, side, character_code, object_code, character, object FROM stg_budget
      UNION ALL SELECT fiscal_year, side, character_code, object_code, character, object FROM stg_actuals)
GROUP BY side, character_code, object_code;

CREATE OR REPLACE TABLE dim_fiscal_year AS
SELECT fy AS fiscal_year,
       'FY' || fy                                         AS fiscal_year_label,
       MAKE_DATE(fy - 1, 7, 1)                            AS start_date,
       MAKE_DATE(fy, 6, 30)                               AS end_date,
       fy IN (2020, 2021)                                 AS is_pandemic_year
FROM range(2019, 2027) t(fy);

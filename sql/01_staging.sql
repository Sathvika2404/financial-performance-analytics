-- 01_staging.sql: typed, trimmed staging tables for the SF Budget and Spending & Revenue extracts.
-- Raw files are read as text and cast explicitly, so a bad value fails loudly instead of
-- being guessed by type inference. {raw} is replaced by the pipeline with data/raw.

CREATE OR REPLACE TABLE stg_budget AS
SELECT
    CAST(fiscal_year AS INTEGER)                    AS fiscal_year,
    TRIM(revenue_or_spending)                       AS side,
    TRIM(organization_group_code)                   AS org_group_code,
    TRIM(organization_group)                        AS org_group,
    TRIM(department_code)                           AS department_code,
    TRIM(department)                                AS department,
    TRIM(program_code)                              AS program_code,
    TRIM(character_code)                            AS character_code,
    TRIM(character)                                 AS character,
    TRIM(object_code)                               AS object_code,
    TRIM(object)                                    AS object,
    TRIM(fund_type)                                 AS fund_type,
    TRIM(fund_code)                                 AS fund_code,
    TRIM(fund_category)                             AS fund_category,
    CAST(budget AS DECIMAL(18, 2))                  AS amount
FROM read_csv('{raw}/sf_budget.csv', all_varchar = true, header = true);

CREATE OR REPLACE TABLE stg_actuals AS
SELECT
    CAST(fiscal_year AS INTEGER)                    AS fiscal_year,
    TRIM(revenue_or_spending)                       AS side,
    TRIM(organization_group_code)                   AS org_group_code,
    TRIM(organization_group)                        AS org_group,
    TRIM(department_code)                           AS department_code,
    TRIM(department)                                AS department,
    TRIM(program_code)                              AS program_code,
    TRIM(character_code)                            AS character_code,
    TRIM(character)                                 AS character,
    TRIM(object_code)                               AS object_code,
    TRIM(object)                                    AS object,
    TRIM(fund_type)                                 AS fund_type,
    TRIM(fund_code)                                 AS fund_code,
    TRIM(fund_category)                             AS fund_category,
    CAST(amount AS DECIMAL(18, 2))                  AS amount,
    UPPER(TRIM(related_govt_units)) = 'YES'         AS is_related_govt_unit
FROM read_csv('{raw}/sf_actuals.csv', all_varchar = true, header = true);

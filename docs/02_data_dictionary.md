# 02 · Data dictionary

## Source files (data/raw, not committed)

| File | Dataset | Rows (FY2019–FY2026) | Grain |
|---|---|---|---|
| `sf_budget.csv` | Budget, `xdgd-c79v` | 229,961 | fiscal year × department × program × account × fund, adopted budget |
| `sf_actuals.csv` | Spending and Revenue, `bpnb-jwfb` | 215,127 | same keys, actual amount; includes a `related_govt_units` flag |

Columns used from both: `fiscal_year`, `revenue_or_spending`, `organization_group(_code)`, `department(_code)`,
`program_code`, `character(_code)`, `object(_code)`, `fund_type`, `fund_code`, `fund_category`, and the amount
(`budget` or `amount`). The account hierarchy is **character** (e.g. *Salaries*) → **object** (e.g. *Overtime*).

## Model tables (data/processed, Parquet)

### fact_budget_actual · 71,620 rows
Grain: fiscal year × side × department × character × object × fund type × fund category.

| Column | Type | Meaning |
|---|---|---|
| line_key | int | Surrogate key |
| fiscal_year | int | July–June year; FY2026 = Jul 2025–Jun 2026 |
| side | text | `Spending` or `Revenue` |
| department_code | text | Joins to dim_department |
| character_code, object_code | text | With side, join to dim_account |
| fund_type, fund_category | text | e.g. `General Fund` / `Operating` |
| budget_amount | decimal(18,2) | Original adopted budget; 0 if the line had none |
| actual_amount | decimal(18,2) | Actual; 0 if the line had none |
| variance_amount | decimal(18,2) | actual − budget |
| is_transfer | bool | Transfers in/out, `GFSUP` internal allocations, carry-forward-only lines |
| is_non_revenue_source | bool | Fund balance and reserves used to balance the budget |
| is_recovery | bool | Expenditure recoveries (charges back to other funds) |
| in_core_scope | bool | General Fund + Operating + none of the three flags above. **15,400 lines.** |

### dim_department · 61 rows
`department_code` (key), `department` (latest name, starts with the code, e.g. `POL Police`), `org_group`,
`first_fiscal_year`, `last_fiscal_year`.

### dim_account · 550 rows
Key: (`side`, `character_code`, `object_code`). Attributes `character`, `object`, `account_group`
(Personnel, Non-personnel, Local taxes, Intergovernmental, Other revenue), `is_overtime` (object = *Overtime*).

### dim_fiscal_year · 8 rows
`fiscal_year`, `fiscal_year_label`, `start_date`, `end_date`, `is_pandemic_year` (FY2020–FY2021).

## Excel extract (excel/data/gf_core_budget_actual.csv · 15,400 rows)
Core-scope lines with readable labels: Fiscal Year, Side, Department, Organization Group, Category (character),
Account (object), Account Group, Budget, Actual. Power Query drops 3 all-zero lines and adds Variance.

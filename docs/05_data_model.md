# 05 · Data model and architecture

```mermaid
flowchart LR
  A[DataSF SODA API<br/>Budget + Spending and Revenue] -->|download, SHA-256 manifest| B[data/raw/*.csv]
  B -->|01_staging.sql| C[stg_budget · stg_actuals]
  C -->|02_model.sql| D[(fact_budget_actual<br/>+ 3 dimensions)]
  D -->|03_analysis a01–a10| E[analysis tables]
  D & E -->|04_validation.sql| F{27 checks}
  F --> G[data/processed/*.parquet] --> H[Power BI report<br/>30/30 DAX checks]
  F --> I[excel/data extract] --> J[Excel workbook<br/>Power Query + formulas, 69/69 checks]
  F --> K[outputs/tables + results.json]
  B -.->|independent pandas recompute| L[pytest]
```

## Star schema (Power BI)

```mermaid
erDiagram
  dim_fiscal_year ||--o{ fact_gf_operating : fiscal_year
  dim_department  ||--o{ fact_gf_operating : department_code
  dim_account     ||--o{ fact_gf_operating : account_key
```

- `fact_gf_operating` is `fact_budget_actual` filtered to `in_core_scope` in Power Query, so no measure has to
  repeat the scope rule.
- `dim_account` has a three-part natural key. Power Query builds a single text `account_key`
  (`side|character_code|object_code`) on both sides so the relationship is single-column.
- All relationships are many-to-one, single direction, dimension filters fact.
- There is no date table: the data has no dates below fiscal year. Prior-year logic uses `fiscal_year − 1`
  instead of DAX time-intelligence functions, which require a contiguous date table.
- Budget and actual sit on the **same row** (one fact, two measures), not in two fact tables. That's possible
  because the SQL aligned them to one grain with a full outer join, and it makes every variance a simple
  `[Actual] − [Budget]`.

## Excel model
`tblBudgetActual` (Power Query, 15,397 rows) feeds a `Calc` sheet of `SUMIFS` formulas per year, which drive the
Dashboard. The same table feeds the two PivotTables, which share one cache and two slicers.

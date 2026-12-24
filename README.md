# Financial Performance Analytics: San Francisco General Fund, Budget vs Actual

**SQL (DuckDB) · Excel 2019 (Power Query, PivotTables, formulas) · Power BI (DAX, Power Query) · Python · pytest**

A budget-vs-actual review of San Francisco's real General Fund, FY2019–FY2026: 445,088 public budget and
spending records modelled in SQL, a **native Excel workbook** that works in Excel 2019, and a **native Power BI
report**. Every number reconciles: 27 SQL checks, an independent pandas test suite, 69 / 69 Excel checks run in
real Excel, and 30 / 30 DAX-vs-SQL checks run against the live Power BI model.

> **Status:** analysis, Excel workbook and Power BI report complete and validated (December 2026). Built with AI
> assistance; see [AUTHORSHIP.md](AUTHORSHIP.md) for what has and hasn't been independently rebuilt.

---

## Executive summary

The General Fund is San Francisco's main operating fund: $5.34B of operating spending and $7.40B of operating
revenue in FY2026 (July 2025–June 2026). Comparing actual results with the **original adopted budget**:

1. **Spending ran over budget in 7 of 8 years**, by +0.7% to +3.9%; FY2023 was the only year under (−0.4%).
   The 8-year overrun is $652.2M. FY2026: +1.5% ($78.6M), led by Public Health (+$64.1M).
2. **Overtime ran over budget every year: $501.7M in total**, peaking at +166% in FY2022. Police, Sheriff and Fire
   account for 89% of it. Over the same years **permanent salaries came in $844.1M under budget**, under in every
   year, which is consistent with vacancies being covered by overtime.
3. **Some budgets miss in the same direction every year.** Fire, Superior Court (averaging +50%) and City Attorney
   were over in all 8 years; Mayor, Juvenile Probation and Treasurer-Tax Collector under in all 8.
4. **Revenue forecasts are conservative.** Property tax (37% of the revenue budget) beat its budget in all 8 years,
   by +8.9% on average and $1.40B in total. Federal aid is the least predictable source (47% mean absolute error).
5. **Non-Personnel Services ran $141.3M (19.1%) over budget in FY2026**, the largest category variance, while
   salaries were within 0.6%.

Recommendations (proposals to test, not measured outcomes): [docs/08_recommendations.md](docs/08_recommendations.md).

## Excel workbook (native, Excel 2019)

[`excel/SF_General_Fund_Budget_vs_Actual.xlsx`](excel/SF_General_Fund_Budget_vs_Actual.xlsx): Power Query
table of 15,397 lines, a formula-driven dashboard with a fiscal-year selector, department and revenue matrices with
conditional formatting, an overtime analysis, and two PivotTables sharing slicers. No XLOOKUP, FILTER or dynamic
arrays, so it runs in Excel 2016/2019; the modern equivalents are in
[learning/02_technical_decisions.md](learning/02_technical_decisions.md).

![Excel dashboard: KPI tiles for the selected year, budget vs actual charts, largest over- and underspends](excel/screenshots/01_dashboard.jpg)

| | |
|---|---|
| ![PivotTables with fiscal-year and organization-group slicers](excel/screenshots/02_pivots_slicers.jpg) | ![Overtime vs budget and permanent salaries variance by year](excel/screenshots/03_overtime.jpg) |
| ![Department variance matrix with conditional formatting](excel/screenshots/04_departments.jpg) | ![Revenue forecast error heat map, MAPE and bias](excel/screenshots/05_revenue_accuracy.jpg) |

Power Query reads `excel/data/gf_core_budget_actual.csv` from the workbook's own folder, so keep the two together.
`excel/build_workbook.py` builds the workbook through Excel automation; `excel/verify_workbook.py` re-opens it,
refreshes it and checks it (69 checks, [excel/verification_results.json](excel/verification_results.json)).

## Power BI report (native)

[`powerbi/SFBudgetVsActual/`](powerbi/SFBudgetVsActual/) is a Power BI Project (PBIP). Open
`SFBudgetVsActual.pbip` in Power BI Desktop and click **Refresh** (the `DataFolder` parameter must point at your
`data/processed/`). Pages: Executive Overview · Department Variance · Persistent Patterns · Overtime & Personnel ·
Revenue Forecasting · QA (hidden). 32 DAX measures in [powerbi/measures.dax](powerbi/measures.dax).

![Power BI Executive Overview](powerbi/screenshots/01_executive_overview.jpg)

| | |
|---|---|
| ![Department Variance page](powerbi/screenshots/02_department_variance.jpg) | ![Overtime and Personnel page](powerbi/screenshots/04_overtime_personnel.jpg) |
| ![Persistent Patterns matrix](powerbi/screenshots/03_persistent_patterns.jpg) | ![Revenue Forecasting page](powerbi/screenshots/05_revenue_forecasting.jpg) |

Reconciliation: [powerbi/KPI_RECONCILIATION_CHECKLIST.md](powerbi/KPI_RECONCILIATION_CHECKLIST.md) (30 / 30).
Hand-rebuild guide: [powerbi/BUILD_GUIDE.md](powerbi/BUILD_GUIDE.md).

## Data

| | |
|---|---|
| Source | City and County of San Francisco on DataSF: [Budget](https://data.sf.gov/d/xdgd-c79v) and [Spending and Revenue](https://data.sf.gov/d/bpnb-jwfb) |
| License | ODC-PDDL 1.0, public domain ([DATA_LICENSE.md](DATA_LICENSE.md)) |
| Nature | **Real government data**, snapshot of 2026-12-24 (UTC) |
| Size | 229,961 budget rows + 215,127 actual rows → 71,620 fact lines → 15,400 General Fund operating lines; 61 departments |
| Scope | General Fund, Operating; transfers, internal allocations, balancing sources and recoveries excluded ([docs/04](docs/04_cleaning_transformation.md)) |
| Key limitation | Budget = original adopted budget; mid-year supplemental appropriations aren't in the data |

## Architecture

```mermaid
flowchart LR
  A[DataSF API] -->|download + SHA-256| B[data/raw]
  B -->|01_staging.sql| C[staging]
  C -->|02_model.sql| D[(fact_budget_actual + 3 dims)]
  D -->|a01–a10| E[analysis tables]
  D & E -->|27 checks| F{validation}
  F --> G[Parquet] --> H[Power BI · 30/30]
  F --> I[CSV extract] --> J[Excel · 69/69]
  B -.->|pandas recompute| K[pytest]
```

Model details: [docs/05_data_model.md](docs/05_data_model.md).

## Repository guide

| Path | Contents |
|---|---|
| `etl/download_data.py` | Paged SODA download with row counts and checksums |
| `sql/01_staging.sql` · `02_model.sql` | Typed staging; budget/actual alignment; scope flags; dimensions |
| `sql/03_analysis/` | a01 yearly summary · a02 department variance · a03 cost categories · a04 revenue accuracy · a05/a06 overtime · a07 persistent variance · a08 all funds · a09 FY2026 bridge · a10 personnel mix |
| `sql/04_validation.sql` | 27 validation checks |
| `python/run_pipeline.py` | Runs everything; exports Parquet, CSV, JSON, the Excel extract |
| `tests/` | Independent pandas recompute (7 tests) |
| `excel/` | Workbook, builder, verifier, screenshots |
| `powerbi/` | PBIP, generator, Power Query, DAX, reconciliation, screenshots |
| `docs/` | 01 business problem → 10 testing |
| `learning/` | Walkthrough, decisions, interview Q&A, exercises, checklist, pitch, resume bullets |

## Reproduce

```powershell
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements.txt
python etl/download_data.py        # about 150 MB from data.sf.gov
python python/run_pipeline.py      # builds build/finance.duckdb and all outputs
pytest -q
python excel/verify_workbook.py    # Windows + Excel only
```

## Project status

| Dimension | Status |
|---|---|
| AI-assisted development | ✅ Complete |
| Technical validation (SQL, pytest, Excel, DAX reconciliation) | ✅ Complete |
| Native Excel workbook | ✅ Built and verified in Excel 2019 |
| Native Power BI report | ✅ Built and tested in Power BI Desktop 2.161 (not published to the Service) |
| Independently demonstrated by Sathvika | ☐ In progress ([AUTHORSHIP.md](AUTHORSHIP.md)) |
| Interview readiness | ☐ In progress ([learning/](learning/)) |

## Documentation
[Business problem](docs/01_business_problem.md) · [Data dictionary](docs/02_data_dictionary.md) ·
[Data quality](docs/03_data_quality.md) · [Cleaning](docs/04_cleaning_transformation.md) ·
[Data model](docs/05_data_model.md) · [KPIs](docs/06_kpi_definitions.md) · [Findings](docs/07_findings.md) ·
[Recommendations](docs/08_recommendations.md) · [Limitations](docs/09_assumptions_limitations.md) ·
[Testing](docs/10_testing_validation.md)

## License
Code: MIT ([LICENSE](LICENSE)). Data: public domain, ODC-PDDL ([DATA_LICENSE.md](DATA_LICENSE.md)).

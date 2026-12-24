# 04 · Cleaning and transformation

Pipeline: `python python/run_pipeline.py` (DuckDB). Steps:

1. **Download** (`etl/download_data.py`): DataSF's SODA API, FY2019–FY2026 only, paged 50,000 rows with a stable
   `ORDER BY` so pages can't overlap. Row counts and SHA-256 go to `data/raw/MANIFEST.json`.
2. **Stage** (`sql/01_staging.sql`): read every column as text and cast explicitly (a bad value fails the run instead
   of being silently inferred), trim text, amounts to `DECIMAL(18,2)`, flag related government units.
3. **Model** (`sql/02_model.sql`):
   - aggregate budget and actuals **separately** to the fact grain, then `FULL OUTER JOIN` them. Joining first and
     aggregating second would duplicate amounts wherever one side has more detail rows than the other;
   - drop related government units from actuals;
   - flag transfers, internal allocations, non-revenue balancing sources and recoveries;
   - define `in_core_scope` = General Fund, Operating, none of those flags;
   - build the three dimensions (`dim_department` takes the latest name per code with `ARG_MAX`).
4. **Analyse** (`sql/03_analysis/a01`–`a10`): one question per file.
5. **Validate** (`sql/04_validation.sql`): 27 checks, including totals reconciled to the cent between stages.
6. **Export**: Parquet for Power BI, CSV tables, `outputs/results.json`, and the Excel extract.

## Why exclude transfers and balancing sources?
A budget must balance, so the City budgets fund balance and transfers as "revenue" to cover planned spending.
Those lines aren't income the City earns, and transfers move money between the City's own funds. Including them
would make revenue look forecast-perfect (the balancing lines are set to match) and double-count money moving
between funds. The core scope keeps what an operating review needs: taxes, fees and grants on one side,
department operating spending on the other.

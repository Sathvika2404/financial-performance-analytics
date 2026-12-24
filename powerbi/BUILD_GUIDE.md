# Power BI build guide

## Option A: open the generated report
1. Run `python python/run_pipeline.py` so `data/processed/*.parquet` exists.
2. Open `powerbi/SFBudgetVsActual/SFBudgetVsActual.pbip` in Power BI Desktop (tested on 2.161).
3. **Transform data → Edit parameters**: set `DataFolder` to your `...\data\processed\` (keep the trailing backslash).
4. Click **Refresh**. You may need to click it twice (relationships, then data).
5. Run the reconciliation (`KPI_RECONCILIATION_CHECKLIST.md`).

To change the report, edit `power_query/*.m`, `measures.dax` or `build_pbip.py`, then run
`python powerbi/build_pbip.py`. Don't save over the generated files from Desktop if you want to keep regenerating.

## Option B: rebuild it by hand (recommended for learning)
1. **Get data → Parquet** for the four files in `data/processed/`. In `fact_budget_actual`, filter
   `in_core_scope = TRUE`, keep the columns in `power_query/fact_gf_operating.m`, rename the query `fact_gf_operating`.
2. Add a custom column `account_key = [side] & "|" & [character_code] & "|" & [object_code]` to the fact and to
   `dim_account`.
3. **Model view:** relate fact → `dim_account` (account_key), `dim_department` (department_code),
   `dim_fiscal_year` (fiscal_year). Many-to-one, single direction.
4. **Enter data** to create an empty `_Measures` table, then add the measures in `measures.dax` in order
   (Base → Spending and revenue → Year over year → Overtime → Department flags → Revenue forecasting).
5. **Pages** (see the screenshots in `screenshots/`):
   - Executive Overview: fiscal-year slicer (single select, 2026), 6 cards, 3 clustered column charts by fiscal year.
     Set the slicer's interactions to *None* on the three charts (Format → Edit interactions).
   - Department Variance: page filter side = Spending; 4 cards; bar chart of `Spending Variance` by department
     sorted descending; table with budget, variance, variance % and `Variance Flag`.
   - Persistent Patterns: 3 cards; matrix rows = department, columns = fiscal year, value = `Spending Variance`.
   - Overtime & Personnel: 5 cards; column chart of `Overtime Variance` and `Permanent Salaries Variance` by year;
     bar chart of overtime variance by department with a Top N = 10 visual filter.
   - Revenue Forecasting: page filter side = Revenue; matrix of `Revenue Variance %` by character × year; table
     of `Revenue MAPE`, `Revenue Bias`, `Revenue Variance` by character.
6. Run the reconciliation and compare your numbers.

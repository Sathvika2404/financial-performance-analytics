# 10 · Testing and validation

| Layer | What | Result |
|---|---|---|
| SQL validation | `sql/04_validation.sql`: 27 checks (row counts vs raw, key integrity, grain uniqueness, totals to the cent across stages, budget balance, allocation guards, analysis tables reconcile to each other) | 23 pass, 4 warnings (documented data-quality counts), 0 errors |
| Independent recompute | `tests/test_pipeline.py`: re-implements the scope rules in pandas from the raw CSVs and checks yearly totals, overtime overruns, department shares, property-tax bias, FY2026 department variances, and the figures quoted in the docs | all pass (`pytest -q`) |
| Excel | `excel/verify_workbook.py` opens the real workbook in Excel through COM, refreshes Power Query, checks every year's dashboard KPIs against SQL, plus pivots, slicers, charts, error cells and Excel 2019 function compatibility | 69 / 69 |
| Power BI | `powerbi/reconciliation/run_checks.ps1` runs 30 DAX queries against the model open in Power BI Desktop and compares with SQL | 30 / 30 (`powerbi/KPI_RECONCILIATION_CHECKLIST.md`) |
| Visual review | Each Excel sheet and Power BI page inspected on screen; screenshots in `excel/screenshots/` and `powerbi/screenshots/` | done |

## Reproduce
```powershell
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements.txt
python etl/download_data.py
python python/run_pipeline.py
pytest -q
python excel/verify_workbook.py          # needs Excel on Windows
```
For Power BI: open `powerbi/SFBudgetVsActual/SFBudgetVsActual.pbip`, click **Refresh**, then run
`powershell -ExecutionPolicy Bypass -File powerbi\reconciliation\run_checks.ps1` and
`python python/make_reconciliation_checklist.py`.

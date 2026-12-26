# 02 · Technical decisions explained (and Excel 2019 vs modern Excel)

| Decision | Why | Alternative considered |
|---|---|---|
| Aggregate each side, then full outer join | Budget and actuals have different row granularity; joining raw rows multiplies amounts | Joining on raw rows (wrong totals) |
| One fact with budget and actual columns | Variance becomes `[Actual] − [Budget]`; one set of relationships | Two fact tables sharing dimensions (also valid, more DAX) |
| Scope as a flag, not a delete | All-funds totals stay available for context (a08) and reconciliation | Filtering rows out in staging |
| GFSUP lines treated as internal allocations | They net to zero citywide and doubled FY2019 department budgets | Leaving them in (Police appeared 47% under budget in FY2019) |
| Materiality rule >5% **and** >$1M | Percent alone flags tiny departments; dollars alone flags only the largest | Single threshold |
| MAPE and bias | MAPE measures size of error; bias shows direction | RMSE (dominated by the largest sources) |
| `fiscal_year − 1` for prior year in DAX | No date table exists below fiscal year; `SAMEPERIODLASTYEAR` needs dates | Building a fake daily date table |
| Fact filtered to core scope in Power Query | Measures stay simple; can't forget the filter | `CALCULATE(..., in_core_scope = TRUE)` in every measure |
| Excel extract instead of Power Query to Parquet | Excel 2019 Power Query has no Parquet connector | Loading 150 MB raw CSV into Excel |
| Raw CSVs not committed, checksummed instead | Size, and the source is public and re-downloadable | Committing 150 MB |

## Excel 2019 formulas used, and their modern Excel (365 / 2021+) equivalents
The workbook must run in Excel 2019, which lacks dynamic arrays.

| Task | Excel 2019 (in this workbook) | Modern Excel |
|---|---|---|
| Look up the selected year's KPI | `=INDEX(Calc!E2:E9, MATCH($C$4, Calc!A2:A9, 0))` | `=XLOOKUP($C$4, Calc!A2:A9, Calc!E2:E9)` |
| Sum for one year and side | `=SUMIFS(tblBudgetActual[Actual], tblBudgetActual[Fiscal Year], A2, tblBudgetActual[Side], "Spending")` | same, or `=SUM(FILTER(tblBudgetActual[Actual], (tblBudgetActual[Fiscal Year]=A2)*(tblBudgetActual[Side]="Spending")))` |
| Top 8 overspends | `LARGE` on a helper column, then `INDEX/MATCH` on the rank | `=TAKE(SORTBY(FILTER(...), variance, -1), 8)` |
| Unique list of years | typed into Calc!A2:A9 | `=SORT(UNIQUE(tblBudgetActual[Fiscal Year]))` |
| Repeated sub-expression | repeated inline | `=LET(b, ..., a, ..., a/b-1)` |
| MAPE across a row | `=SUMPRODUCT(ABS(N(+C6:J6)))/COUNT(C6:J6)` | `=AVERAGE(ABS(C6:J6))` (dynamic arrays evaluate it directly) |
| Error-safe ratio | `=IFERROR(a/b-1, "")` | same, or `=IF(b=0, "", a/b-1)` |

Why `N(+range)` in the MAPE formula: in Excel 2019, `ABS(range)` inside `SUMPRODUCT` works, but blank cells can
break it; `+range` coerces, `N()` turns text to 0. In modern Excel the plain version works because arrays spill.

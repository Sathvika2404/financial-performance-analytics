# KPI reconciliation checklist: Power BI (DAX) vs SQL

Each row runs one DAX query against the native report (`powerbi/SFBudgetVsActual/`) and compares it
with the same figure computed in SQL (`build/finance.duckdb`, the tables in `outputs/tables/`).

How to run it:

1. `python python/run_pipeline.py`, then `python python/make_reconciliation_checklist.py`.
2. Open `powerbi/SFBudgetVsActual/SFBudgetVsActual.pbip` in Power BI Desktop and click **Refresh**.
3. `powershell -ExecutionPolicy Bypass -File powerbi\reconciliation\run_checks.ps1`
4. `python python/make_reconciliation_checklist.py` again to fill the Pass column.

Tolerance: $0.01 for amounts, exact for counts, 1e-9 for ratios (1e-6 where the SQL table rounds to 6 dp).

| ID | Check | Measure | Expected (SQL) | Power BI (DAX) | Pass |
|---|---|---|---|---|---|
| F01 | Spending Actual FY2019 | Spending Actual | $3,851,556,635.88 | $3,851,556,635.88 | ✅ |
| F02 | Spending Budget FY2019 | Spending Budget | $3,764,927,321.00 | $3,764,927,321.00 | ✅ |
| F03 | Revenue Actual FY2019 | Revenue Actual | $5,822,618,748.49 | $5,822,618,748.49 | ✅ |
| F04 | Revenue Variance % FY2019 | Revenue Variance % | 16.2385% | 16.2385% | ✅ |
| F05 | Overtime Variance FY2019 | Overtime Variance | $13,265,147.42 | $13,265,147.42 | ✅ |
| F06 | Spending Actual FY2022 | Spending Actual | $4,412,681,424.75 | $4,412,681,424.75 | ✅ |
| F07 | Spending Budget FY2022 | Spending Budget | $4,284,792,430.00 | $4,284,792,430.00 | ✅ |
| F08 | Revenue Actual FY2022 | Revenue Actual | $6,184,886,418.19 | $6,184,886,418.19 | ✅ |
| F09 | Revenue Variance % FY2022 | Revenue Variance % | 15.5301% | 15.5301% | ✅ |
| F10 | Overtime Variance FY2022 | Overtime Variance | $107,464,005.09 | $107,464,005.09 | ✅ |
| F11 | Spending Actual FY2026 | Spending Actual | $5,344,465,468.50 | $5,344,465,468.50 | ✅ |
| F12 | Spending Budget FY2026 | Spending Budget | $5,265,842,098.00 | $5,265,842,098.00 | ✅ |
| F13 | Revenue Actual FY2026 | Revenue Actual | $7,396,216,818.74 | $7,396,216,818.74 | ✅ |
| F14 | Revenue Variance % FY2026 | Revenue Variance % | 13.2148% | 13.2148% | ✅ |
| F15 | Overtime Variance FY2026 | Overtime Variance | $46,510,199.27 | $46,510,199.27 | ✅ |
| F16 | Spending Variance % FY2026 | Spending Variance % | 1.4931% | 1.4931% | ✅ |
| F17 | Operating Result Actual FY2026 | Operating Result Actual | $2,051,751,350.24 | $2,051,751,350.24 | ✅ |
| F18 | Overtime Variance, all years | Overtime Variance | $501,683,087.81 | $501,683,087.81 | ✅ |
| F19 | Overtime Variance, Police, all years | Overtime Variance | $225,592,756.54 | $225,592,756.54 | ✅ |
| F20 | Permanent Salaries Variance FY2026 | Permanent Salaries Variance | $-85,040,975.63 | $-85,040,975.63 | ✅ |
| F21 | Spending Variance, Public Health FY2026 | Spending Variance | $64,085,378.85 | $64,085,378.85 | ✅ |
| F22 | Spending Variance, Public Health, all years | Spending Variance | $339,602,816.63 | $339,602,816.63 | ✅ |
| F23 | Personnel Share % FY2026 | Personnel Share % | 56.7479% | 56.7479% | ✅ |
| F24 | Spending YoY % FY2026 | Spending YoY % | 3.9795% | 3.9795% | ✅ |
| F25 | Departments Over Budget FY2026 | Departments Over Budget | 5 | 5 | ✅ |
| F26 | Departments Under Budget FY2026 | Departments Under Budget | 4 | 4 | ✅ |
| F27 | Years Over Budget, Fire | Years Over Budget | 8 | 8 | ✅ |
| F28 | Revenue MAPE, Property Taxes | Revenue MAPE | 8.9496% | 8.9496% | ✅ |
| F29 | Revenue Bias, Property Taxes | Revenue Bias | 8.9496% | 8.9496% | ✅ |
| F30 | Revenue Variance, Property Taxes, all years | Revenue Variance | $1,401,926,041.59 | $1,401,926,041.59 | ✅ |

## Sign-off

**30/30 checks passed** on 2026-12-23 19:05, Power BI Desktop 2.161.851.0.

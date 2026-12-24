# 03 · Data quality assessment

All checks run in `sql/04_validation.sql` on every pipeline run (**23 passed, 4 warnings, 0 errors**).

| Finding | Size | Treatment |
|---|---|---|
| Actual rows for related government units (e.g. entities reported alongside the City) | 6,300 rows | Excluded: they aren't City departments and have no budget lines |
| Negative actual lines (refunds, reversals, corrections) | 13,365 lines | **Kept.** They're real accounting entries; dropping them would overstate spending |
| Core spending lines with actuals but no budget | 2,702 lines | Kept: spending charged to an account that wasn't budgeted is exactly what a variance review should surface |
| FY2025 adopted budget off balance by $5 (revenue ≠ spending, all funds) | 1 year | Accepted as source rounding; the balance check uses a $10 tolerance and raises a warning |
| FY2019 `GFSUP GENERAL FUND SUPPORT` lines: +$3.3B spread over departments' budgets, offset by −$3.3B in General City | FY2019 only | Reclassified as an internal allocation (transfer). Without this, Police's FY2019 budget read $1,025M against $541M actual |
| Department names change over time | 0 codes in this period | `dim_department` keeps the latest name per code anyway |
| Budget data is the **original adopted budget**, not the revised budget | all years | Can't be fixed from these datasets; stated as a limitation |

## How the GFSUP problem was found
The first version of the department-variance query showed Police and Fire *under* budget by hundreds of millions
in FY2019 while every other year was close. A department budget that is double its actuals for one year only is
implausible, so the budget lines were inspected by character. The FY2019 extract contains a one-off allocation
character (`GFSUP GENERAL FUND SUPPORT`) that nets to zero across the City. Two guard checks now protect against
this class of error: allocations must net to zero each year, and no core-scope department may have a budget more
than 50% above its actuals.

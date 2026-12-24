# 06 · KPI definitions

Variance is always **actual − adopted budget**. Spending over budget is unfavourable; revenue over budget is favourable.

| KPI | Definition | SQL | DAX measure | Excel |
|---|---|---|---|---|
| Spending variance | Σ actual − Σ budget, side = Spending | a01 | `Spending Variance` | Calc!F |
| Spending variance % | spending variance ÷ spending budget | a01 | `Spending Variance %` | Dashboard D7 |
| Revenue variance % | revenue variance ÷ revenue budget | a01 | `Revenue Variance %` | Dashboard H7 |
| Operating result | revenue actual − spending actual, core scope, before transfers | a01 | `Operating Result Actual` | Dashboard L7 |
| Department flag | Over/Under if \|variance\| > 5% of budget **and** > $1M, else Within tolerance | a02 | `Variance Flag` | Departments sheet (conditional format) |
| Years over budget | count of years with budget > 0 and actual > budget | a07 | `Years Over Budget` | Departments L |
| Persistent pattern | over (or under) in ≥ 6 of 8 years; departments with ≥ 6 budgeted years and avg budget > $10M | a07 | — | — |
| Overtime variance | actual − budget for object *Overtime* | a05/a06 | `Overtime Variance` | Overtime sheet |
| Permanent salaries variance | actual − budget for object *Permanent Salaries - Misc* | a05 | `Permanent Salaries Variance` | Overtime sheet |
| Personnel share | personnel actual ÷ spending actual | a10 | `Personnel Share %` | — |
| Forecast error | actual ÷ budget − 1, per revenue source and year | a04 | `Revenue Variance %` | Revenue sheet |
| MAPE | mean of \|forecast error\| across years | a04 | `Revenue MAPE` | Revenue L |
| Bias | mean of signed forecast error | a04 | `Revenue Bias` | Revenue M |

## Why ratios of sums
`Spending Variance %` is total variance ÷ total budget, never an average of department percentages. A $33M court
budget that runs 50% over would otherwise weigh as much as a $1B health budget.

## Why MAPE and bias together
MAPE says how far off forecasts are; bias says whether they lean one way. Property tax has MAPE = bias = 8.9%:
every year's error was positive, so the forecast is consistently conservative, not noisy.

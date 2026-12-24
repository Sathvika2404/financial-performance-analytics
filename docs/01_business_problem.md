# 01 · Business problem and requirements

## Context
San Francisco adopts a budget every year for its General Fund, the City's main operating fund (about $5.3B of
operating spending in FY2026). During the year departments spend against that budget and the City collects taxes
and other revenue against its revenue budget. The question every budget office and finance team asks afterwards is
the same one a corporate FP&A team asks: **did we spend and collect what we planned, where did we miss, and is the
miss a one-off or a pattern?**

## Business problem
The Budget Office wants a repeatable budget-vs-actual review of FY2019–FY2026 that:

1. shows the variance between the adopted budget and actual results, for spending and for revenue, every year;
2. identifies which departments drive the spending variance, using a rule that ignores immaterial noise;
3. separates one-off misses from **persistent** patterns that should change how budgets are set;
4. tests a specific hypothesis: **overtime overruns are funded by salary savings from vacant positions**;
5. measures how accurate and how biased the revenue forecasts are, by revenue source.

## Stakeholders and what they need

| Stakeholder | Need | Where it's answered |
|---|---|---|
| Budget director | One-page view of spending and revenue vs budget, by year | Excel *Dashboard*, Power BI *Executive Overview* |
| Department finance managers | Their department's variance, and how it compares | Excel *Departments*, Power BI *Department Variance* |
| Controller / analysts | Every number reproducible and reconciled | `sql/`, `tests/`, `KPI_RECONCILIATION_CHECKLIST.md` |
| Revenue forecasting team | Accuracy and bias by revenue source | Excel *Revenue*, Power BI *Revenue Forecasting* |
| HR / public-safety budget leads | Overtime vs vacancy savings | Excel *Overtime*, Power BI *Overtime & Personnel* |

## Requirements
- **R1** Variance = actual − adopted budget, shown in dollars and as a percent of budget.
- **R2** Materiality: a department is *flagged* only if its variance is more than 5% of its budget **and** more than $1M.
- **R3** Scope: General Fund operating activity only. Transfers between funds, internal allocations and non-revenue
  balancing sources are excluded and the exclusion is documented (`docs/04_cleaning_transformation.md`).
- **R4** Every reported figure must be reproducible from public data with one command, and the Excel and Power BI
  numbers must reconcile to SQL.
- **R5** Deliver in the tools the finance team uses: an Excel workbook that works in Excel 2019, and a Power BI report.

## Out of scope
- Mid-year budget revisions (supplemental appropriations). The datasets carry the original adopted budget only,
  so a department that received extra funding mid-year still shows as over budget. See limitations.
- Program-level and project-level analysis.
- Forecasting future years.

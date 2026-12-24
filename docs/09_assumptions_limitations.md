# 09 · Assumptions and limitations

1. **Original adopted budget only.** Supplemental appropriations and mid-year transfers aren't in the Budget
   dataset, so variances overstate true overspending by whatever was added mid-year.
2. **Scope is a definition.** "Core scope" (General Fund, Operating, excluding transfers, internal allocations,
   balancing sources and recoveries) is this project's rule, documented in `docs/04`. A different rule gives
   different totals; the all-funds view (a08) is kept for context.
3. **Snapshot data.** Downloaded 2026-12-24 (UTC). The City can revise actuals; `MANIFEST.json` records the
   checksums of the snapshot used. Re-running later may change figures slightly.
4. **Association, not causation.** Overtime overruns and salary underspends move together, which fits the vacancy
   explanation, but the data has no headcount or vacancy counts to prove it.
5. **Account changes.** Departments and accounts can be renamed or restructured; the model keys on codes and keeps
   the latest name. No department code changed name in this period.
6. **Small-base percentages.** Sources like *Fines, Forfeiture & Penalties* show errors above 1,000% on budgets of a
   few million dollars. Read percentage errors alongside dollar sizes.
7. **Pandemic years.** FY2020–FY2021 contain unusual federal aid and spending; they're flagged in `dim_fiscal_year`
   but not excluded.
8. **Power BI** was tested in Power BI Desktop 2.161 only; it hasn't been published to the Power BI Service.
   **Excel** was tested in Excel 2019 (build 16.0.19127) on Windows only.

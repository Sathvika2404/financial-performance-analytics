"""KPI reconciliation for the native Power BI report: DAX vs SQL.

    python python/make_reconciliation_checklist.py     # writes checks.json (+ the checklist)

1. Computes each expected value with SQL against build/finance.duckdb (run_pipeline.py first).
2. Writes powerbi/reconciliation/checks.json: one DAX query per check.
3. powerbi/reconciliation/run_checks.ps1 runs those queries against the open report and writes
   results.csv. Run this script again afterwards to fill the Pass column and the sign-off.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import duckdb

REPO = Path(__file__).resolve().parents[1]
REC = REPO / "powerbi" / "reconciliation"
OUT_MD = REPO / "powerbi" / "KPI_RECONCILIATION_CHECKLIST.md"

CORE = "FROM fact_budget_actual f JOIN dim_account a USING (side, character_code, object_code) WHERE f.in_core_scope"


def fy(y):
    return f"dim_fiscal_year[fiscal_year] = {y}"


# id, measure, DAX filters, SQL returning one value, kind
CHECKS = []
for y in (2019, 2022, 2026):
    CHECKS += [
        (f"Spending Actual FY{y}", "Spending Actual", [fy(y)],
         f"SELECT SUM(actual_amount) {CORE} AND f.side='Spending' AND f.fiscal_year={y}", "usd"),
        (f"Spending Budget FY{y}", "Spending Budget", [fy(y)],
         f"SELECT SUM(budget_amount) {CORE} AND f.side='Spending' AND f.fiscal_year={y}", "usd"),
        (f"Revenue Actual FY{y}", "Revenue Actual", [fy(y)],
         f"SELECT SUM(actual_amount) {CORE} AND f.side='Revenue' AND f.fiscal_year={y}", "usd"),
        (f"Revenue Variance % FY{y}", "Revenue Variance %", [fy(y)],
         f"SELECT SUM(actual_amount)/SUM(budget_amount)-1 {CORE} AND f.side='Revenue' AND f.fiscal_year={y}", "pct"),
        (f"Overtime Variance FY{y}", "Overtime Variance", [fy(y)],
         f"SELECT SUM(actual_amount-budget_amount) {CORE} AND f.side='Spending' AND a.is_overtime AND f.fiscal_year={y}",
         "usd"),
    ]
CHECKS += [
    ("Spending Variance % FY2026", "Spending Variance %", [fy(2026)],
     f"SELECT SUM(actual_amount)/SUM(budget_amount)-1 {CORE} AND f.side='Spending' AND f.fiscal_year=2026", "pct"),
    ("Operating Result Actual FY2026", "Operating Result Actual", [fy(2026)],
     f"SELECT SUM(CASE WHEN f.side='Revenue' THEN actual_amount ELSE -actual_amount END) {CORE} AND f.fiscal_year=2026",
     "usd"),
    ("Overtime Variance, all years", "Overtime Variance", [],
     f"SELECT SUM(actual_amount-budget_amount) {CORE} AND f.side='Spending' AND a.is_overtime", "usd"),
    ("Overtime Variance, Police, all years", "Overtime Variance", ['dim_department[department_code] = "POL"'],
     f"SELECT SUM(actual_amount-budget_amount) {CORE} AND f.side='Spending' AND a.is_overtime AND f.department_code='POL'",
     "usd"),
    ("Permanent Salaries Variance FY2026", "Permanent Salaries Variance", [fy(2026)],
     f"SELECT SUM(actual_amount-budget_amount) {CORE} AND f.side='Spending' AND a.object='Permanent Salaries - Misc' "
     "AND f.fiscal_year=2026", "usd"),
    ("Spending Variance, Public Health FY2026", "Spending Variance",
     [fy(2026), 'dim_department[department_code] = "DPH"'],
     f"SELECT SUM(actual_amount-budget_amount) {CORE} AND f.side='Spending' AND f.department_code='DPH' AND f.fiscal_year=2026",
     "usd"),
    ("Spending Variance, Public Health, all years", "Spending Variance", ['dim_department[department_code] = "DPH"'],
     f"SELECT SUM(actual_amount-budget_amount) {CORE} AND f.side='Spending' AND f.department_code='DPH'", "usd"),
    ("Personnel Share % FY2026", "Personnel Share %", [fy(2026)],
     f"SELECT SUM(actual_amount) FILTER (WHERE a.account_group='Personnel')/SUM(actual_amount) {CORE} "
     "AND f.side='Spending' AND f.fiscal_year=2026", "pct"),
    ("Spending YoY % FY2026", "Spending YoY %", [fy(2026)],
     f"SELECT SUM(actual_amount) FILTER (WHERE fiscal_year=2026)/SUM(actual_amount) FILTER (WHERE fiscal_year=2025)-1 "
     f"{CORE} AND f.side='Spending'", "pct"),
    ("Departments Over Budget FY2026", "Departments Over Budget", [fy(2026)],
     "SELECT COUNT(*) FROM read_csv_auto('outputs/tables/a02_department_variance.csv') "
     "WHERE fiscal_year=2026 AND variance_flag='Over budget'", "count"),
    ("Departments Under Budget FY2026", "Departments Under Budget", [fy(2026)],
     "SELECT COUNT(*) FROM read_csv_auto('outputs/tables/a02_department_variance.csv') "
     "WHERE fiscal_year=2026 AND variance_flag='Under budget'", "count"),
    ("Years Over Budget, Fire", "Years Over Budget", ['dim_department[department_code] = "FIR"'],
     "SELECT years_over FROM read_csv_auto('outputs/tables/a07_persistent_variance.csv') WHERE department_code='FIR'",
     "count"),
    ("Revenue MAPE, Property Taxes", "Revenue MAPE", ['dim_account[character] = "Property Taxes"'],
     "SELECT mape FROM read_csv_auto('outputs/tables/a04_revenue_forecast_accuracy.csv') WHERE revenue_source='Property Taxes'",
     "pct6"),
    ("Revenue Bias, Property Taxes", "Revenue Bias", ['dim_account[character] = "Property Taxes"'],
     "SELECT mean_bias FROM read_csv_auto('outputs/tables/a04_revenue_forecast_accuracy.csv') "
     "WHERE revenue_source='Property Taxes'", "pct6"),
    ("Revenue Variance, Property Taxes, all years", "Revenue Variance", ['dim_account[character] = "Property Taxes"'],
     f"SELECT SUM(actual_amount-budget_amount) {CORE} AND f.side='Revenue' AND a.character='Property Taxes'", "usd"),
]
TOL = {"usd": 0.01, "pct": 1e-9, "pct6": 1e-6, "count": 0}
SHOW = {"usd": lambda v: f"${v:,.2f}", "pct": lambda v: f"{v:.4%}", "pct6": lambda v: f"{v:.4%}",
        "count": lambda v: f"{v:,.0f}"}


def main():
    con = duckdb.connect(str(REPO / "build" / "finance.duckdb"), read_only=True)
    import os
    os.chdir(REPO)
    checks = []
    for i, (label, measure, filters, sql, kind) in enumerate(CHECKS, start=1):
        exp = float(con.execute(sql).fetchone()[0])
        args = "".join(f", {f}" for f in filters)
        checks.append({"id": f"F{i:02d}", "label": label, "measure": measure, "expected": exp,
                       "tolerance": TOL[kind], "kind": kind,
                       "dax": f'EVALUATE ROW("v", CALCULATE([{measure}]{args}))'})
    REC.mkdir(parents=True, exist_ok=True)
    (REC / "checks.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")

    results, run_at, version = {}, None, None
    res_path = REC / "results.csv"
    if res_path.exists():
        with res_path.open(encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                results[r["id"]] = r
                run_at, version = r["run_at"], r["pbi_version"]

    lines = ["# KPI reconciliation checklist: Power BI (DAX) vs SQL", "",
             "Each row runs one DAX query against the native report (`powerbi/SFBudgetVsActual/`) and compares it",
             "with the same figure computed in SQL (`build/finance.duckdb`, the tables in `outputs/tables/`).", "",
             "How to run it:", "",
             "1. `python python/run_pipeline.py`, then `python python/make_reconciliation_checklist.py`.",
             "2. Open `powerbi/SFBudgetVsActual/SFBudgetVsActual.pbip` in Power BI Desktop and click **Refresh**.",
             "3. `powershell -ExecutionPolicy Bypass -File powerbi\\reconciliation\\run_checks.ps1`",
             "4. `python python/make_reconciliation_checklist.py` again to fill the Pass column.", "",
             "Tolerance: $0.01 for amounts, exact for counts, 1e-9 for ratios (1e-6 where the SQL table rounds to 6 dp).",
             "", "| ID | Check | Measure | Expected (SQL) | Power BI (DAX) | Pass |", "|---|---|---|---|---|---|"]
    passed = 0
    for c in checks:
        r = results.get(c["id"])
        got, ok = "not run", ""
        if r and r["value"] != "":
            v = float(r["value"])
            got = SHOW[c["kind"]](v)
            okb = abs(v - c["expected"]) <= c["tolerance"] + 1e-12
            ok = "✅" if okb else "❌"
            passed += okb
        elif r:
            got, ok = f"error: {r['error'][:60]}", "❌"
        lines.append(f"| {c['id']} | {c['label']} | {c['measure']} | {SHOW[c['kind']](c['expected'])} | {got} | {ok} |")
    lines += ["", "## Sign-off", ""]
    if results:
        lines.append(f"**{passed}/{len(checks)} checks passed** on {run_at}, Power BI Desktop {version}.")
    else:
        lines.append("Not run yet.")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(checks)} checks; passed {passed}" + ("" if results else " (no results.csv yet)"))


if __name__ == "__main__":
    main()

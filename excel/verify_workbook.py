"""Verify the Excel workbook in desktop Excel against the validated SQL results.

Checks, all run inside Excel (COM automation) on the saved .xlsx:
  1. Data ▸ Refresh All succeeds from the saved location (Power Query reloads the CSV).
  2. No cell in any sheet evaluates to an Excel error (#N/A, #REF!, #VALUE!, #DIV/0!, ...).
  3. No formula uses a function missing from Excel 2019 (XLOOKUP, FILTER, LET, dynamic arrays ...).
  4. For every fiscal year, the Dashboard KPIs (driven by the year selector) equal the SQL results
     in outputs/results.json, and the top overspend matches SQL query a02.
  5. Overtime totals, the department 8-year variance and revenue MAPE match SQL.

Writes excel/verification_results.json and exits non-zero on any failure.
Usage:  python excel/verify_workbook.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import duckdb
import pythoncom
import win32com.client as win32

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "excel" / "SF_General_Fund_Budget_vs_Actual.xlsx"
NOT_IN_2019 = ["XLOOKUP", "XMATCH", "FILTER", "UNIQUE", "SORT", "SORTBY", "SEQUENCE", "RANDARRAY", "LET",
               "LAMBDA", "VSTACK", "HSTACK", "TAKE", "DROP", "TEXTSPLIT", "CHOOSECOLS", "CHOOSEROWS"]
ERRORS = {-2146826281: "#DIV/0!", -2146826246: "#N/A", -2146826259: "#NAME?", -2146826288: "#NULL!",
          -2146826252: "#NUM!", -2146826265: "#REF!", -2146826273: "#VALUE!"}


def main() -> int:
    res = json.loads((ROOT / "outputs" / "results.json").read_text(encoding="utf-8"))
    by_year = {r["fiscal_year"]: r for r in res["core_by_year"]}
    con = duckdb.connect(str(ROOT / "build" / "finance.duckdb"), read_only=True)
    checks: list[dict] = []

    def check(name, got, exp, tol):
        ok = got is not None and exp is not None and abs(float(got) - float(exp)) <= tol
        checks.append({"check": name, "excel": got, "sql": exp, "tolerance": tol, "pass": bool(ok)})

    pythoncom.CoInitialize()
    xl = win32.DispatchEx("Excel.Application")
    xl.Visible = False
    xl.DisplayAlerts = False
    try:
        wb = xl.Workbooks.Open(str(BOOK))
        checks.append({"check": "Excel version", "excel": f"{xl.Version} build {xl.Build}", "pass": True})
        wb.RefreshAll()
        xl.CalculateUntilAsyncQueriesDone()
        rows = wb.Worksheets("Data").ListObjects("tblBudgetActual").ListRows.Count
        checks.append({"check": "Refresh All reloads tblBudgetActual", "excel": rows,
                       "sql": "15,400 CSV rows minus all-zero lines", "pass": rows > 15000})
        xl.CalculateFull()

        # 2 + 3: errors and Excel 2019 compatibility
        err_cells, bad_funcs = [], []
        pat = re.compile(r"\b(" + "|".join(NOT_IN_2019) + r")\s*\(", re.I)
        for ws in wb.Worksheets:
            used = ws.UsedRange
            vals = used.Value
            forms = used.Formula
            if not isinstance(vals, tuple):
                vals, forms = ((vals,),), ((forms,),)
            for i, row in enumerate(vals):
                for j, v in enumerate(row):
                    if isinstance(v, int) and v in ERRORS:
                        err_cells.append(f"{ws.Name}!{used.Cells(i + 1, j + 1).Address}")
                    f = forms[i][j]
                    if isinstance(f, str) and f.startswith("=") and pat.search(f):
                        bad_funcs.append(f"{ws.Name}!{used.Cells(i + 1, j + 1).Address}")
        checks.append({"check": "no error values in any sheet", "excel": err_cells[:10], "pass": not err_cells})
        checks.append({"check": "no functions missing from Excel 2019", "excel": bad_funcs[:10], "pass": not bad_funcs})

        # 4: dashboard KPIs for every year via the selector
        db = wb.Worksheets("Dashboard")
        for fy in range(2019, 2027):
            db.Range("C4").Value = fy
            xl.Calculate()
            r = by_year[fy]
            check(f"FY{fy} spending actual", db.Range("B7").Value, r["spending_actual"], 0.01)
            check(f"FY{fy} spending vs budget %", db.Range("D7").Value, r["spending_variance_pct"], 1e-6)
            check(f"FY{fy} revenue actual", db.Range("F7").Value, r["revenue_actual"], 0.01)
            check(f"FY{fy} revenue vs budget %", db.Range("H7").Value, r["revenue_variance_pct"], 1e-6)
            check(f"FY{fy} operating result", db.Range("L7").Value, r["operating_result_actual"], 0.01)
            top = con.execute("SELECT department, variance FROM a02_department_variance WHERE fiscal_year = ? "
                              "ORDER BY variance DESC LIMIT 1", [fy]).fetchone()
            checks.append({"check": f"FY{fy} largest overspend department", "excel": db.Range("B29").Value,
                           "sql": top[0], "pass": db.Range("B29").Value == top[0]})
            check(f"FY{fy} largest overspend amount", db.Range("E29").Value, top[1], 0.01)
        db.Range("C4").Value = 2026
        xl.Calculate()

        # 5: overtime, departments, revenue
        ov = wb.Worksheets("Overtime")
        ot = con.execute("SELECT SUM(ot_budget), SUM(ot_actual) FROM a05_overtime_vs_budget").fetchone()
        check("8-yr overtime budget", ov.Range("C14").Value, ot[0], 0.01)
        check("8-yr overtime actual", ov.Range("D14").Value, ot[1], 0.01)
        pol = con.execute("SELECT ot_overrun_8yr FROM a06_overtime_by_department WHERE department_code = 'POL'").fetchone()[0]
        check("Police 8-yr overtime overrun", ov.Range("E18").Value, pol, 0.01)
        dp = wb.Worksheets("Departments")
        last = dp.Range("B6").End(-4121).Row  # xlDown
        names = [c.Value for c in dp.Range(f"B6:B{last}")]
        i = names.index("DPH Public Health")
        dph = con.execute("SELECT cumulative_variance FROM a07_persistent_variance WHERE department_code = 'DPH'").fetchone()[0]
        check("Public Health 8-yr variance", dp.Range(f"K{6 + i}").Value, dph, 0.01)
        rv = wb.Worksheets("Revenue")
        srcs = [c.Value for c in rv.Range("B6:B20")]
        j = srcs.index("Property Taxes")
        mape = con.execute("SELECT mape, mean_bias FROM a04_revenue_forecast_accuracy WHERE revenue_source = 'Property Taxes'").fetchone()
        check("Property tax MAPE", rv.Range(f"K{6 + j}").Value, mape[0], 1e-6)
        check("Property tax bias", rv.Range(f"L{6 + j}").Value, mape[1], 1e-6)
        pv = wb.Worksheets("Pivots")
        checks.append({"check": "PivotTables present", "excel": pv.PivotTables().Count, "sql": 2,
                       "pass": pv.PivotTables().Count == 2})
        checks.append({"check": "slicers present", "excel": wb.SlicerCaches.Count, "sql": 2,
                       "pass": wb.SlicerCaches.Count == 2})
        n_charts = sum(ws.ChartObjects().Count for ws in wb.Worksheets)
        checks.append({"check": "native charts present", "excel": n_charts, "sql": ">= 3", "pass": n_charts >= 3})
        wb.Close(False)
    finally:
        xl.Quit()
        pythoncom.CoUninitialize()

    passed = sum(c["pass"] for c in checks)
    out = ROOT / "excel" / "verification_results.json"
    out.write_text(json.dumps({"passed": passed, "total": len(checks), "checks": checks}, indent=2, default=str),
                   encoding="utf-8")
    for c in checks:
        if not c["pass"]:
            print("FAIL", c)
    print(f"Excel verification: {passed}/{len(checks)} checks passed -> {out.name}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())

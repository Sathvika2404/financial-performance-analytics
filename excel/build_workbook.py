"""Build excel/SF_General_Fund_Budget_vs_Actual.xlsx by driving Microsoft Excel (COM automation).

Excel itself creates every object, so the workbook contains genuine native features:
  - a Power Query query (qBudgetActual) that loads excel/data/gf_core_budget_actual.csv, types the
    columns and adds Variance, loaded to the Excel Table tblBudgetActual
  - formula sheets (SUMIFS, INDEX/MATCH, LARGE/SMALL, SUMPRODUCT, IFERROR) limited to functions
    available in Excel 2019 (no XLOOKUP, FILTER, UNIQUE, SORT, LET or dynamic arrays)
  - a fiscal-year selector (data validation) that drives the dashboard
  - PivotTables with slicers, and native charts

Requires Windows + desktop Excel 2016 or later (tested with Excel 2019, version 16.0).
Run after python/run_pipeline.py:   python excel/build_workbook.py
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pythoncom
import win32com.client as win32

ROOT = Path(__file__).resolve().parents[1]
XL_DIR = ROOT / "excel"
CSV = XL_DIR / "data" / "gf_core_budget_actual.csv"
OUT = XL_DIR / "SF_General_Fund_Budget_vs_Actual.xlsx"
YEARS = list(range(2019, 2027))

NAVY, NAVY_2, GREY, LIGHT, RED, GREEN, WHITE = 0x3D2412, 0x9A4E1F, 0x6B5E52, 0xF7F3EF, 0x2C39B4, 0x4A8A2E, 0xFFFFFF
# Excel colours are BGR integers: 0x3D2412 = RGB(18, 36, 61), the site's navy.
M = '$#,##0.0,,"M";($#,##0.0,,"M");"-"'
PCT = '+0.0%;-0.0%;0.0%'

# Excel constants used below (from the Excel object model).
xlSrcExternal, xlCmdSql, xlDatabase, xlPivotTableVersion15 = 0, 2, 1, 5
xlRowField, xlColumnField, xlPageField = 1, 2, 3
xlSum = -4157
xlColumnClustered, xlBarClustered, xlLineMarkers = 51, 57, 65
xlValidateList, xlCellValue, xlGreater, xlLess = 3, 1, 5, 6
xlCenter, xlLeft, xlRight = -4108, -4131, -4152
xlOpenXMLWorkbook = 51
xlContinuous, xlEdgeBottom, xlThin = 1, 9, 2


def read_lists() -> tuple[list[str], list[str]]:
    depts, sources = set(), {}
    with CSV.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["Side"] == "Spending":
                depts.add(r["Department"])
            elif r["Fiscal Year"] == "2026":
                sources[r["Category"]] = sources.get(r["Category"], 0) + float(r["Budget"])
    srcs = [k for k, v in sorted(sources.items(), key=lambda kv: -kv[1]) if v > 0]
    return sorted(depts), srcs


M_QUERY = r'''let
    // Workbook folder comes from the named cell WorkbookFolder (README sheet), which uses
    // CELL("filename") so the workbook finds excel\data\ wherever the repository is cloned.
    Folder = Excel.CurrentWorkbook(){[Name = "WorkbookFolder"]}[Content]{0}[Column1],
    Source = Csv.Document(File.Contents(Folder & "data\gf_core_budget_actual.csv"),
                          [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"Fiscal Year", Int64.Type}, {"Side", type text}, {"Department", type text},
        {"Organization Group", type text}, {"Category", type text}, {"Account", type text},
        {"Account Group", type text}, {"Budget", type number}, {"Actual", type number}}, "en-US"),
    Trimmed = Table.TransformColumns(Typed, {{"Department", Text.Trim, type text}, {"Account", Text.Trim, type text}}),
    NonZero = Table.SelectRows(Trimmed, each [Budget] <> 0 or [Actual] <> 0),
    WithVariance = Table.AddColumn(NonZero, "Variance", each [Actual] - [Budget], type number),
    WithLabel = Table.AddColumn(WithVariance, "FY", each "FY" & Text.From([Fiscal Year]), type text)
in
    WithLabel'''


def header(ws, rng: str, text: str, size: int = 11) -> None:
    c = ws.Range(rng)
    c.Value = text
    c.Font.Bold = True
    c.Font.Size = size
    c.Font.Color = NAVY


def style_table_header(r) -> None:
    r.Font.Bold = True
    r.Font.Color = WHITE
    r.Interior.Color = NAVY
    r.HorizontalAlignment = xlCenter


def build() -> None:
    depts, sources = read_lists()
    pythoncom.CoInitialize()
    xl = win32.DispatchEx("Excel.Application")
    xl.Visible = False
    xl.DisplayAlerts = False
    xl.ScreenUpdating = False
    try:
        wb = xl.Workbooks.Add()
        names = ["README", "Dashboard", "Departments", "Revenue", "Overtime", "Pivots", "Data", "Calc"]
        while wb.Worksheets.Count < len(names):
            wb.Worksheets.Add()
        # Name sheets by position, so the tab order is exactly `names`.
        for i, n in enumerate(names, start=1):
            wb.Worksheets(i).Name = n
        calc = wb.Worksheets("Calc")
        for ws in wb.Worksheets:
            ws.Cells.Font.Name = "Segoe UI"
            ws.Cells.Font.Size = 10
            ws.Activate()
            xl.ActiveWindow.DisplayGridlines = False

        # ---------------- README (and the WorkbookFolder name used by Power Query)
        rd = wb.Worksheets("README")
        header(rd, "B2", "San Francisco General Fund: Budget vs Actual, FY2019–FY2026", 16)
        lines = [
            "Purpose: compare the City and County of San Francisco's adopted General Fund operating budget with actual results, by year, department, cost category, revenue source and overtime.",
            "Source: DataSF Budget (xdgd-c79v) and Spending and Revenue (bpnb-jwfb) datasets. Public domain (ODC-PDDL). Snapshot date is recorded in data/raw/MANIFEST.json.",
            "Scope: General Fund, Operating fund category. Transfers, internal allocations, fund-balance sources and expenditure recoveries are excluded so budget and actual are like for like.",
            "Budget = original adopted budget (not the revised budget after supplemental appropriations). Fiscal year = July–June (FY2026 = July 2025–June 2026).",
            "",
            "How to use",
            "1. Dashboard: pick a fiscal year in the yellow cell. Every KPI, ranking and chart on the sheet updates.",
            "2. Departments, Revenue, Overtime: formula-driven analysis sheets (SUMIFS on the data table).",
            "3. Pivots: two PivotTables controlled by the Fiscal Year and Organization Group slicers.",
            "4. Data: the table tblBudgetActual, loaded by the Power Query query qBudgetActual (Data ▸ Queries & Connections).",
            "5. To reload the CSV: save the workbook inside the repository's excel folder, then Data ▸ Refresh All.",
            "",
            "Compatibility: built with functions available in Excel 2016/2019 (SUMIFS, INDEX/MATCH, LARGE/SMALL, SUMPRODUCT, IFERROR). No XLOOKUP, FILTER, UNIQUE, LET or dynamic arrays.",
            "Variance sign convention: Variance = Actual − Budget. For spending, positive = over budget (unfavourable). For revenue, positive = above budget (favourable).",
        ]
        for i, t in enumerate(lines):
            rd.Range(f"B{4 + i}").Value = t
        rd.Range("B9").Font.Bold = True
        rd.Columns("B").ColumnWidth = 150
        rd.Range("B22").Value = "Workbook folder (used by Power Query, do not edit):"
        rd.Range("B23").Formula = '=IFERROR(LEFT(CELL("filename",A1),FIND("[",CELL("filename",A1))-1),"")'
        rd.Range("B23").Font.Color = GREY
        wb.Names.Add(Name="WorkbookFolder", RefersTo="=README!$B$23")

        # ---------------- Data: Power Query load (written after the workbook is saved once, so
        # CELL("filename") returns the folder)
        wb.SaveAs(str(OUT), FileFormat=xlOpenXMLWorkbook)
        xl.Calculate()
        wb.Queries.Add("qBudgetActual", M_QUERY, "SF General Fund core-scope budget vs actual (CSV from the pipeline)")
        data = wb.Worksheets("Data")
        conn = ('OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;'
                'Location=qBudgetActual;Extended Properties=""')
        # Positional arguments: SourceType, Source, LinkSource (must be True for a query), HasHeaders, Destination
        lo = data.ListObjects.Add(xlSrcExternal, conn, True, 1, data.Range("$A$1"))
        lo.QueryTable.CommandType = xlCmdSql
        lo.QueryTable.CommandText = "SELECT * FROM [qBudgetActual]"
        lo.QueryTable.RowNumbers = False
        lo.QueryTable.AdjustColumnWidth = True
        lo.QueryTable.Refresh(False)
        lo.Name = "tblBudgetActual"
        lo.TableStyle = "TableStyleMedium2"
        rows = lo.ListRows.Count
        print(f"  Power Query loaded {rows:,} rows into tblBudgetActual")
        for col in ("Budget", "Actual", "Variance"):
            lo.ListColumns(col).DataBodyRange.NumberFormat = "#,##0.00"

        T = "tblBudgetActual"
        S = lambda side, extra="": (f'SUMIFS({T}[{{m}}],{T}[Fiscal Year],$A{{r}},{T}[Side],"{side}"{extra})')

        # ---------------- Calc: one row per fiscal year, all formulas
        heads = ["Fiscal Year", "Spending Budget", "Spending Actual", "Spending Variance", "Spending Var %",
                 "Revenue Budget", "Revenue Actual", "Revenue Variance", "Revenue Var %",
                 "Overtime Budget", "Overtime Actual", "Overtime Var %", "Operating Result (Actual)",
                 "Perm. Salaries Variance"]
        calc.Range("A1:N1").Value = [heads]
        style_table_header(calc.Range("A1:N1"))
        for i, fy in enumerate(YEARS):
            r = i + 2
            calc.Range(f"A{r}").Value = fy
            calc.Range(f"B{r}").Formula = "=" + S("Spending").format(m="Budget", r=r)
            calc.Range(f"C{r}").Formula = "=" + S("Spending").format(m="Actual", r=r)
            calc.Range(f"D{r}").Formula = f"=C{r}-B{r}"
            calc.Range(f"E{r}").Formula = f"=IFERROR(C{r}/B{r}-1,0)"
            calc.Range(f"F{r}").Formula = "=" + S("Revenue").format(m="Budget", r=r)
            calc.Range(f"G{r}").Formula = "=" + S("Revenue").format(m="Actual", r=r)
            calc.Range(f"H{r}").Formula = f"=G{r}-F{r}"
            calc.Range(f"I{r}").Formula = f"=IFERROR(G{r}/F{r}-1,0)"
            ot = f',{T}[Account],"Overtime"'
            calc.Range(f"J{r}").Formula = "=" + S("Spending", ot).format(m="Budget", r=r)
            calc.Range(f"K{r}").Formula = "=" + S("Spending", ot).format(m="Actual", r=r)
            calc.Range(f"L{r}").Formula = f"=IFERROR(K{r}/J{r}-1,0)"
            calc.Range(f"M{r}").Formula = f"=G{r}-C{r}"
            ps = f',{T}[Account],"Permanent Salaries - Misc"'
            calc.Range(f"N{r}").Formula = ("=" + S("Spending", ps).format(m="Actual", r=r) + "-"
                                           + S("Spending", ps).format(m="Budget", r=r))
        calc.Range("B2:D9,F2:H9,J2:K9,M2:N9").NumberFormat = M
        calc.Range("E2:E9,I2:I9,L2:L9").NumberFormat = PCT

        # Department helper: static list of departments (refreshed by this builder) + formulas for
        # the selected year. Rank key adds a tiny row-based tie-breaker so LARGE/MATCH is unique.
        calc.Range("P1:V1").Value = [["Department", "Budget (sel. FY)", "Actual (sel. FY)", "Variance",
                                      "Variance %", "Rank key", "Abs key"]]
        style_table_header(calc.Range("P1:V1"))
        n = len(depts)
        calc.Range(f"P2:P{n + 1}").Value = [[d] for d in depts]
        for col, m in (("Q", "Budget"), ("R", "Actual")):
            calc.Range(f"{col}2:{col}{n + 1}").Formula = (
                f'=SUMIFS({T}[{m}],{T}[Fiscal Year],Dashboard!$C$4,{T}[Side],"Spending",{T}[Department],$P2)')
        calc.Range(f"S2:S{n + 1}").Formula = "=R2-Q2"
        calc.Range(f"T2:T{n + 1}").Formula = '=IF(Q2=0,"",R2/Q2-1)'
        calc.Range(f"U2:U{n + 1}").Formula = "=IF(AND(Q2=0,R2=0),-1E+15,S2+ROW()/1E+6)"
        calc.Range(f"V2:V{n + 1}").Formula = "=IF(AND(Q2=0,R2=0),1E+15,S2-ROW()/1E+6)"
        calc.Range(f"Q2:S{n + 1}").NumberFormat = M
        calc.Range(f"T2:T{n + 1}").NumberFormat = PCT
        calc.Columns("A:V").AutoFit()
        wb.Names.Add(Name="FiscalYears", RefersTo="=Calc!$A$2:$A$9")

        # ---------------- Dashboard
        db = wb.Worksheets("Dashboard")
        header(db, "B1", "San Francisco General Fund: Budget vs Actual", 18)
        db.Range("B2").Value = ("Adopted budget vs actual, General Fund operating scope (transfers and internal allocations "
                                "excluded). Variance = Actual − Budget.")
        db.Range("B2").Font.Color = GREY
        db.Range("B4").Value = "Fiscal year"
        db.Range("B4").Font.Bold = True
        sel = db.Range("C4")
        sel.Value = 2026
        sel.Interior.Color = 0x99F2FF  # pale yellow input cell
        sel.Font.Bold = True
        sel.HorizontalAlignment = xlCenter
        sel.Validation.Delete()
        sel.Validation.Add(Type=xlValidateList, AlertStyle=1, Operator=1, Formula1="=FiscalYears")
        db.Range("D4").Value = "◀ choose a year (FY2026 = July 2025–June 2026)"
        db.Range("D4").Font.Color = GREY

        pick = lambda col: f"=INDEX(Calc!${col}$2:${col}$9,MATCH($C$4,Calc!$A$2:$A$9,0))"
        tiles = [("B", "Spending, actual", pick("C"), M), ("D", "Spending vs budget", pick("E"), PCT),
                 ("F", "Revenue, actual", pick("G"), M), ("H", "Revenue vs budget", pick("I"), PCT),
                 ("J", "Overtime vs budget", pick("L"), PCT), ("L", "Operating result", pick("M"), M)]
        for col, label, f, fmt in tiles:
            nxt = chr(ord(col) + 1)
            box = db.Range(f"{col}6:{nxt}8")
            box.Interior.Color = LIGHT
            db.Range(f"{col}6:{nxt}6").Merge()
            db.Range(f"{col}7:{nxt}8").Merge()
            db.Range(f"{col}6").Value = label
            db.Range(f"{col}6").Font.Color = GREY
            v = db.Range(f"{col}7")
            v.Formula = f
            v.NumberFormat = fmt
            v.Font.Size = 20
            v.Font.Bold = True
            v.Font.Color = NAVY
            v.HorizontalAlignment = xlLeft
        # Unfavourable variances in red: spending over budget, revenue under budget, overtime over budget.
        for addr, op in (("D7", xlGreater), ("J7", xlGreater), ("H7", xlLess)):
            db.Range(addr).FormatConditions.Add(Type=xlCellValue, Operator=op, Formula1="=0").Font.Color = RED
        db.Range("B9").Value = ("Spending above budget and overtime above budget are unfavourable; revenue above budget is "
                                "favourable. Operating result = revenue − spending in this scope (before transfers).")
        db.Range("B9").Font.Color = GREY
        db.Range("B9").Font.Italic = True

        # Rankings for the selected year
        header(db, "B27", "Largest overspends, selected year")
        header(db, "H27", "Largest underspends, selected year")
        for c0, fn, key in (("B", "LARGE", "U"), ("H", "SMALL", "V")):
            c1, c2, c3 = (chr(ord(c0) + k) for k in (1, 2, 3))
            db.Range(f"{c0}28:{c3}28").Value = [["Department", "Budget", "Actual", "Variance"]]
            style_table_header(db.Range(f"{c0}28:{c3}28"))
            for k in range(1, 9):
                r = 28 + k
                m = f"MATCH({fn}(Calc!${key}$2:${key}${n + 1},{k}),Calc!${key}$2:${key}${n + 1},0)"
                db.Range(f"{c0}{r}").Formula = f"=INDEX(Calc!$P$2:$P${n + 1},{m})"
                db.Range(f"{c1}{r}").Formula = f"=INDEX(Calc!$Q$2:$Q${n + 1},{m})"
                db.Range(f"{c2}{r}").Formula = f"=INDEX(Calc!$R$2:$R${n + 1},{m})"
                db.Range(f"{c3}{r}").Formula = f"=INDEX(Calc!$S$2:$S${n + 1},{m})"
            db.Range(f"{c1}29:{c3}36").NumberFormat = M
        v = db.Range("E29:E36")
        v.FormatConditions.Add(Type=xlCellValue, Operator=xlGreater, Formula1="=0").Font.Color = RED
        v = db.Range("K29:K36")
        v.FormatConditions.Add(Type=xlCellValue, Operator=xlLess, Formula1="=0").Font.Color = GREEN
        db.Columns("A").ColumnWidth = 2
        for c in "BCDEFGHIJKLM":
            db.Columns(c).ColumnWidth = 14
        db.Columns("B").ColumnWidth = 30
        db.Columns("H").ColumnWidth = 30

        def chart(ws, left, top, width, height, title, kind, series, cats, fmt=None):
            co = ws.ChartObjects().Add(left, top, width, height)
            ch = co.Chart
            ch.ChartType = kind
            while ch.SeriesCollection().Count:
                ch.SeriesCollection(1).Delete()
            for name, rng, color in series:
                s = ch.SeriesCollection().NewSeries()
                s.Name = name
                s.Values = rng
                s.XValues = cats
                s.Format.Fill.ForeColor.RGB = color
                if kind == xlLineMarkers:
                    s.Format.Line.ForeColor.RGB = color
            ch.HasTitle = True
            ch.ChartTitle.Text = title
            ch.ChartTitle.Font.Size = 11
            ch.ChartTitle.Font.Bold = True
            ch.HasLegend = len(series) > 1
            if ch.HasLegend:
                ch.Legend.Position = -4107  # bottom
            if fmt:
                ch.Axes(2).TickLabels.NumberFormat = fmt
            ch.Axes(2).HasMajorGridlines = True
            ch.Axes(2).MajorGridlines.Format.Line.ForeColor.RGB = 0xE6E1DC
            return ch

        top = db.Range("B11").Top
        chart(db, db.Range("B11").Left, top, 420, 230, "Spending: budget vs actual ($M)", xlColumnClustered,
              [("Budget", calc.Range("B2:B9"), 0xD9C7B8), ("Actual", calc.Range("C2:C9"), NAVY)],
              calc.Range("A2:A9"), '$#,##0,,"M"')
        chart(db, db.Range("G11").Left + 30, top, 420, 230, "Revenue: budget vs actual ($M)", xlColumnClustered,
              [("Budget", calc.Range("F2:F9"), 0xD9C7B8), ("Actual", calc.Range("G2:G9"), NAVY_2)],
              calc.Range("A2:A9"), '$#,##0,,"M"')

        # ---------------- Departments sheet: multi-year variance matrix (formulas)
        dp = wb.Worksheets("Departments")
        header(dp, "B2", "Spending variance by department and fiscal year (Actual − Budget)", 14)
        dp.Range("B3").Value = ("Red = over budget by more than 5% and $1M; green = under budget by more than 5% and $1M. "
                                "Departments with no activity in a year show 0.")
        dp.Range("B3").Font.Color = GREY
        dp.Range("B5").Value = "Department"
        dp.Range("C5:J5").Value = [[f"FY{y}" for y in YEARS]]
        dp.Range("K5:L5").Value = [["8-yr variance", "Years over"]]
        style_table_header(dp.Range("B5:L5"))
        dp.Range(f"B6:B{n + 5}").Value = [[d] for d in depts]
        for i, fy in enumerate(YEARS):
            col = chr(ord("C") + i)
            dp.Range(f"{col}6:{col}{n + 5}").Formula = (
                f'=SUMIFS({T}[Variance],{T}[Fiscal Year],{fy},{T}[Side],"Spending",{T}[Department],$B6)')
        dp.Range(f"K6:K{n + 5}").Formula = "=SUM(C6:J6)"
        dp.Range(f"L6:L{n + 5}").Formula = '=COUNTIF(C6:J6,">0")'
        dp.Range(f"C6:K{n + 5}").NumberFormat = M
        # Budget matrix in N:U (grouped and collapsed). Conditional-format formulas cannot use
        # structured references, so the 5% test points at this block instead.
        dp.Range("N5:U5").Value = [[f"Budget FY{y}" for y in YEARS]]
        style_table_header(dp.Range("N5:U5"))
        for i, fy in enumerate(YEARS):
            col = chr(ord("N") + i)
            dp.Range(f"{col}6:{col}{n + 5}").Formula = (
                f'=SUMIFS({T}[Budget],{T}[Fiscal Year],{fy},{T}[Side],"Spending",{T}[Department],$B6)')
        dp.Range(f"N6:U{n + 5}").NumberFormat = M
        dp.Columns("N:U").Group()
        dp.Outline.ShowLevels(0, 1)
        body = dp.Range(f"C6:J{n + 5}")
        # Formulas are relative to C6: the budget cell for C6 is N6, 11 columns to the right.
        red = body.FormatConditions.Add(Type=2, Operator=1, Formula1="=AND(C6>1000000,C6>0.05*N6)")
        red.Interior.Color = 0xD9D9F8
        red.Font.Color = RED
        grn = body.FormatConditions.Add(Type=2, Operator=1, Formula1="=AND(C6<-1000000,-C6>0.05*N6)")
        grn.Interior.Color = 0xDDF0DD
        grn.Font.Color = GREEN
        dp.Columns("A").ColumnWidth = 2
        dp.Columns("B").ColumnWidth = 34
        dp.Columns("C:L").ColumnWidth = 12
        dp.Activate()
        dp.Range("C6").Select()
        xl.ActiveWindow.FreezePanes = True

        # ---------------- Revenue sheet: forecast error matrix
        rv = wb.Worksheets("Revenue")
        header(rv, "B2", "Revenue forecast accuracy by source (Actual ÷ Budget − 1)", 14)
        rv.Range("B3").Value = ("MAPE = mean absolute error across years (over- and under-forecasts don't cancel). "
                                "Bias = mean signed error (positive = budget too conservative).")
        rv.Range("B3").Font.Color = GREY
        rv.Range("B5").Value = "Revenue source"
        rv.Range("C5:J5").Value = [[f"FY{y}" for y in YEARS]]
        rv.Range("K5:M5").Value = [["MAPE", "Bias", "FY2026 budget"]]
        style_table_header(rv.Range("B5:M5"))
        k = len(sources)
        rv.Range(f"B6:B{k + 5}").Value = [[s] for s in sources]
        for i, fy in enumerate(YEARS):
            col = chr(ord("C") + i)
            sb = f'SUMIFS({T}[Budget],{T}[Fiscal Year],{fy},{T}[Side],"Revenue",{T}[Category],$B6)'
            sa = f'SUMIFS({T}[Actual],{T}[Fiscal Year],{fy},{T}[Side],"Revenue",{T}[Category],$B6)'
            rv.Range(f"{col}6:{col}{k + 5}").Formula = f'=IF({sb}=0,"",{sa}/{sb}-1)'
        rv.Range(f"K6:K{k + 5}").Formula = '=IFERROR(SUMPRODUCT(ABS(N(+C6:J6)))/COUNT(C6:J6),"")'
        rv.Range(f"L6:L{k + 5}").Formula = '=IFERROR(AVERAGE(C6:J6),"")'
        rv.Range(f"M6:M{k + 5}").Formula = f'=SUMIFS({T}[Budget],{T}[Fiscal Year],2026,{T}[Side],"Revenue",{T}[Category],$B6)'
        rv.Range(f"C6:L{k + 5}").NumberFormat = PCT
        rv.Range(f"M6:M{k + 5}").NumberFormat = M
        cs = rv.Range(f"C6:J{k + 5}").FormatConditions.AddColorScale(3)
        cs.ColorScaleCriteria(1).Type = 0
        cs.ColorScaleCriteria(1).Value = -0.25
        cs.ColorScaleCriteria(1).FormatColor.Color = 0x7B7BF8
        cs.ColorScaleCriteria(2).Type = 0
        cs.ColorScaleCriteria(2).Value = 0
        cs.ColorScaleCriteria(2).FormatColor.Color = WHITE
        cs.ColorScaleCriteria(3).Type = 0
        cs.ColorScaleCriteria(3).Value = 0.25
        cs.ColorScaleCriteria(3).FormatColor.Color = 0x8BC78B
        rv.Columns("A").ColumnWidth = 2
        rv.Columns("B").ColumnWidth = 32
        rv.Columns("C:L").ColumnWidth = 11
        rv.Columns("M").ColumnWidth = 15
        rv.Range(f"B{k + 7}").Value = ("Reading: green = actual above budget. Small sources (fines, other revenues) show very large "
                                       "percentage errors on small dollar budgets; judge them by the FY2026 budget column.")
        rv.Range(f"B{k + 7}").Font.Color = GREY

        # ---------------- Overtime sheet
        ov = wb.Worksheets("Overtime")
        header(ov, "B2", "Overtime: budget vs actual", 14)
        ov.Range("B3").Value = ("Overtime ran over budget in every fiscal year, while permanent salaries ran under budget "
                                "(vacancies). The table tests that offset year by year.")
        ov.Range("B3").Font.Color = GREY
        ov.Range("B5:G5").Value = [["Fiscal year", "Overtime budget", "Overtime actual", "Overtime var %",
                                     "Overtime variance", "Perm. salaries variance"]]
        style_table_header(ov.Range("B5:G5"))
        for i in range(8):
            r, c = 6 + i, 2 + i
            ov.Range(f"B{r}").Formula = f"=Calc!A{c}"
            ov.Range(f"C{r}").Formula = f"=Calc!J{c}"
            ov.Range(f"D{r}").Formula = f"=Calc!K{c}"
            ov.Range(f"E{r}").Formula = f"=Calc!L{c}"
            ov.Range(f"F{r}").Formula = f"=D{r}-C{r}"
            ov.Range(f"G{r}").Formula = f"=Calc!N{c}"
        ov.Range("B14").Value = "Total"
        ov.Range("C14:D14").Formula = "=SUM(C6:C13)"
        ov.Range("E14").Formula = "=D14/C14-1"
        ov.Range("F14:G14").Formula = "=SUM(F6:F13)"
        ov.Range("B14:G14").Font.Bold = True
        ov.Range("C6:D14,F6:G14").NumberFormat = M
        ov.Range("E6:E14").NumberFormat = PCT
        ov.Range("B17:E17").Value = [["Department", "8-yr OT budget", "8-yr OT actual", "8-yr overrun"]]
        style_table_header(ov.Range("B17:E17"))
        top_ot = ["POL Police", "SHF Sheriff", "FIR Fire Department", "DPH Public Health",
                  "HSA Human Services Agency", "DEM Emergency Management"]
        for i, d in enumerate(top_ot):
            r = 18 + i
            ov.Range(f"B{r}").Value = d
            for col, m in (("C", "Budget"), ("D", "Actual")):
                ov.Range(f"{col}{r}").Formula = (
                    f'=SUMIFS({T}[{m}],{T}[Side],"Spending",{T}[Account],"Overtime",{T}[Department],$B{r})')
            ov.Range(f"E{r}").Formula = f"=D{r}-C{r}"
        ov.Range("C18:E23").NumberFormat = M
        ov.Columns("A").ColumnWidth = 2
        ov.Columns("B").ColumnWidth = 30
        ov.Columns("C:E").ColumnWidth = 16
        ov.Columns("F:G").ColumnWidth = 23
        chart(ov, ov.Range("I5").Left, ov.Range("I5").Top, 460, 250, "Overtime: budget vs actual ($M)",
              xlColumnClustered, [("Budget", calc.Range("J2:J9"), 0xD9C7B8), ("Actual", calc.Range("K2:K9"), RED)],
              calc.Range("A2:A9"), '$#,##0,,"M"')

        # ---------------- Pivots with slicers
        pv = wb.Worksheets("Pivots")
        header(pv, "B2", "PivotTables (use the slicers to filter both)", 14)
        cache = wb.PivotCaches().Create(SourceType=xlDatabase, SourceData=T, Version=xlPivotTableVersion15)
        pt1 = cache.CreatePivotTable(TableDestination=pv.Range("B24"), TableName="ptDepartment",
                                     DefaultVersion=xlPivotTableVersion15)
        pt1.PivotFields("Side").Orientation = xlPageField
        pt1.PivotFields("Side").CurrentPage = "Spending"
        pt1.PivotFields("Department").Orientation = xlRowField
        for name, caption in (("Budget", "Budget "), ("Actual", "Actual "), ("Variance", "Variance ")):
            f = pt1.AddDataField(pt1.PivotFields(name), caption, xlSum)
            f.NumberFormat = M
        pt1.PivotFields("Department").AutoSort(2, "Variance ")  # descending: largest overspend first
        pt1.RowAxisLayout(1)  # tabular
        pt1.TableStyle2 = "PivotStyleMedium2"

        pt2 = cache.CreatePivotTable(TableDestination=pv.Range("H24"), TableName="ptCategory",
                                     DefaultVersion=xlPivotTableVersion15)
        pt2.PivotFields("Side").Orientation = xlPageField
        pt2.PivotFields("Side").CurrentPage = "Spending"
        pt2.PivotFields("Category").Orientation = xlRowField
        for name, caption in (("Budget", "Budget "), ("Actual", "Actual "), ("Variance", "Variance ")):
            f = pt2.AddDataField(pt2.PivotFields(name), caption, xlSum)
            f.NumberFormat = M
        pt2.RowAxisLayout(1)
        pt2.TableStyle2 = "PivotStyleMedium2"
        pv.Columns("B").ColumnWidth = 32
        pv.Columns("C:E").ColumnWidth = 13
        pv.Columns("H").ColumnWidth = 32
        pv.Columns("I:K").ColumnWidth = 13

        sc_fy = wb.SlicerCaches.Add2(pt1, "Fiscal Year")
        sc_fy.PivotTables.AddPivotTable(pt2)
        # Vertical slicers (setting NumberOfColumns through COM crashed Excel 2019 during testing).
        sl = sc_fy.Slicers.Add(pv, pythoncom.Missing, "slFiscalYear", "Fiscal Year")
        sl.Top, sl.Left, sl.Width, sl.Height = pv.Range("B5").Top, pv.Range("B5").Left, 130, 245
        for item in sc_fy.SlicerItems:
            item.Selected = (item.Name == "2026")
        sc_og = wb.SlicerCaches.Add2(pt1, "Organization Group")
        sc_og.PivotTables.AddPivotTable(pt2)
        sl = sc_og.Slicers.Add(pv, pythoncom.Missing, "slOrgGroup", "Organization Group")
        sl.Top, sl.Left, sl.Width, sl.Height = pv.Range("B5").Top, pv.Range("B5").Left + 145, 290, 245
        pv.Columns("A").ColumnWidth = 2
        pv.Range("B3").Value = "Fiscal year slicer starts on 2026. Select several years with Ctrl+click."
        pv.Range("B3").Font.Color = GREY

        # ---------------- finish
        calc.Tab.Color = GREY
        data.Tab.Color = GREY
        db.Tab.Color = NAVY
        db.Activate()
        db.Range("C4").Select()
        xl.CalculateFull()
        wb.Save()
        print(f"Wrote {OUT}")
    finally:
        try:
            xl.ScreenUpdating = True
            for w in list(xl.Workbooks):
                w.Close(False)
        finally:
            xl.Quit()
            pythoncom.CoUninitialize()


if __name__ == "__main__":
    if not CSV.exists():
        sys.exit("Run python/run_pipeline.py first (it writes excel/data/gf_core_budget_actual.csv).")
    build()

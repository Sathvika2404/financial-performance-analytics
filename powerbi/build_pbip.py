"""Generate the native Power BI Project for the San Francisco budget-vs-actual report.

    python powerbi/build_pbip.py            # writes powerbi/SFBudgetVsActual/

Sources of truth (edit these, then regenerate):
  * powerbi/power_query/*.m   Power Query (M) for each table
  * powerbi/measures.dax      DAX measure library
  * powerbi/theme.json        report theme
Open powerbi/SFBudgetVsActual/SFBudgetVsActual.pbip in Power BI Desktop, then Home > Refresh.
The DataFolder parameter points at this repo's data/processed/.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
from pbip_lib import (C, M, Column, Measure, Model, Page, Report, Table, color, in_filter, lit,  # noqa: E402
                      page_filter, parse_dax_library, textbox, uid, visual, write_project)

NAME = "SFBudgetVsActual"
OUT = HERE / NAME
DATA = REPO / "data" / "processed"
MS = "_Measures"
NAVY, MUTED, ACCENT = "#0B1F3A", "#5B6B82", "#1F4E9A"

MONEY = r"\$#,0;(\$#,0);\$#,0"
PCT = "+0.0%;-0.0%;0.0%"
SHARE = "0.0%"
INT = "#,0"


def measure_format(name: str) -> str | None:
    if name == "Variance Flag":
        return None
    if name in ("Personnel Share %", "Revenue MAPE"):
        return SHARE
    if name.endswith("%") or name == "Revenue Bias":
        return PCT
    if name.startswith(("Departments", "Years")):
        return INT
    return MONEY


# ----------------------------------------------------------------------------- model
def build_model() -> Model:
    model = Model(NAME)
    model.expressions.append((
        "DataFolder",
        f'"{DATA}\\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]',
        "Folder holding the processed Parquet files (ends with a backslash)."))

    def m(name):
        return (HERE / "power_query" / f"{name}.m").read_text(encoding="utf-8")

    model.tables.append(Table("fact_gf_operating", [
        Column("line_key", "int64", hidden=True),
        Column("fiscal_year", "int64", hidden=True),
        Column("side", "string"),
        Column("department_code", "string", hidden=True),
        Column("character_code", "string", hidden=True),
        Column("object_code", "string", hidden=True),
        Column("budget_amount", "double", summarize="sum", fmt=MONEY),
        Column("actual_amount", "double", summarize="sum", fmt=MONEY),
        Column("variance_amount", "double", summarize="sum", fmt=MONEY),
        Column("account_key", "string", hidden=True),
    ], m("fact_gf_operating"), description="General Fund operating lines (core scope), budget and actual."))
    model.tables.append(Table("dim_account", [
        Column("side", "string"), Column("character_code", "string"), Column("object_code", "string"),
        Column("character", "string"), Column("object", "string"), Column("account_group", "string"),
        Column("is_overtime", "boolean"), Column("account_key", "string", hidden=True),
    ], m("dim_account")))
    model.tables.append(Table("dim_department", [
        Column("department_code", "string"), Column("department", "string"), Column("org_group", "string"),
        Column("first_fiscal_year", "int64"), Column("last_fiscal_year", "int64"),
    ], m("dim_department")))
    model.tables.append(Table("dim_fiscal_year", [
        Column("fiscal_year", "int64"), Column("fiscal_year_label", "string", sort_by="fiscal_year"),
        Column("start_date", "dateTime", fmt="yyyy-mm-dd"), Column("end_date", "dateTime", fmt="yyyy-mm-dd"),
        Column("is_pandemic_year", "boolean"),
    ], m("dim_fiscal_year")))

    measures = [Measure(x["name"], x["expr"], fmt=measure_format(x["name"]), folder=x["folder"])
                for x in parse_dax_library(HERE / "measures.dax")]
    model.tables.append(Table(
        MS, [Column("Placeholder", "string", hidden=True)],
        'let\n    Source = #table(type table [Placeholder = text], {})\nin\n    Source',
        measures=measures, description="Home table for every report measure (see powerbi/measures.dax)."))

    model.relationships += [
        ("fact_gf_operating", "account_key", "dim_account", "account_key"),
        ("fact_gf_operating", "department_code", "dim_department", "department_code"),
        ("fact_gf_operating", "fiscal_year", "dim_fiscal_year", "fiscal_year"),
    ]
    return model


# ----------------------------------------------------------------------------- report helpers
W, H, PAD, GAP = 1280, 720, 24, 12
H1 = {"fontWeight": "bold", "fontSize": "20pt", "color": NAVY, "fontFamily": "Segoe UI Semibold"}
SUB = {"fontSize": "11pt", "color": MUTED}
BODY = {"fontSize": "10.5pt", "color": NAVY}
BOLD = {"fontSize": "10.5pt", "color": NAVY, "fontWeight": "bold"}
NOTE = {"fontSize": "8.5pt", "color": MUTED, "fontStyle": "italic"}
FOOTER = ("Source: City and County of San Francisco, Budget and Spending datasets (DataSF, ODC-PDDL public domain). "
          "General Fund operating scope; variance vs the original adopted budget. Built by Sathvika Bolishetty.")


def slicer(x, y, w, h, field, label, selected, z=0):
    objects = {"data": [{"properties": {"mode": lit("Dropdown")}}],
               "header": [{"properties": {"show": lit(True), "text": lit(label), "fontColor": color(MUTED)}}]}
    if selected:
        objects["general"] = [{"properties": {"filter": {"filter": in_filter(field[1], field[2], selected)}}}]
    return visual("slicer", x, y, w, h, roles={"Values": [field]}, objects=objects, z=z,
                  sync_group=label, alt=f"{label} filter",
                  container={"border": [{"properties": {"show": lit(False)}}],
                             "background": [{"properties": {"show": lit(False)}}]})


def header(page: Page, title: str, question: str, year=True):
    page.add(textbox(PAD, 10, 900, 64, [[(title, H1)], [(question, SUB)]], z=1))
    out = {}
    if year:
        out["year"] = page.add(slicer(W - PAD - 180, 14, 180, 60, C("dim_fiscal_year", "fiscal_year"),
                                      "Fiscal year", [2026], z=2))
    page.add(textbox(PAD, H - 26, W - 2 * PAD, 22, [[(FOOTER, NOTE)]], z=99))
    return out


def millions():
    return {"labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}},
            "labelPrecision": {"expr": {"Literal": {"Value": "1L"}}}}


def card(x, y, w, h, measure, label, *, z=0, size=21):
    props = {"color": color(NAVY), "fontSize": lit(float(size))}
    if measure_format(measure) == MONEY:
        props |= millions()
    objects = {"labels": [{"properties": props}], "categoryLabels": [{"properties": {"show": lit(False)}}]}
    return visual("card", x, y, w, h, roles={"Values": [M(MS, measure)]}, objects=objects, z=z,
                  title=label, alt=f"{label} KPI card")


def kpi_row(page: Page, y: int, tiles):
    n = len(tiles)
    w = (W - 2 * PAD - (n - 1) * GAP) // n
    return [page.add(card(PAD + i * (w + GAP), y, w, 100, m, lab, z=10 + i)) for i, (m, lab) in enumerate(tiles)]


def labels(money=False):
    props = {"show": lit(True)}
    if money:
        props |= millions()
    return {"labels": [{"properties": props}]}


def no_interaction(page: Page, slicer_visual, visuals):
    page.interactions += [(slicer_visual["name"], v["name"]) for v in visuals]


# ----------------------------------------------------------------------------- pages
def build_report() -> Report:
    rep = Report(NAME, HERE / "theme.json", HERE / "_pbip_assets" / "Fluent2-CY26SU12.json")

    # 1 ---------------------------------------------------------------- Executive overview
    p = Page("Executive Overview")
    s = header(p, "General Fund: Budget vs Actual",
               "Did the City spend and collect what it budgeted? (Variance = actual − adopted budget)")
    kpi_row(p, 84, [("Spending Actual", "Spending, actual"), ("Spending Variance %", "Spending vs budget"),
                    ("Revenue Actual", "Revenue, actual"), ("Revenue Variance %", "Revenue vs budget"),
                    ("Overtime Variance %", "Overtime vs budget"), ("Operating Result Actual", "Operating result")])
    c1 = p.add(visual("clusteredColumnChart", PAD, 196, 610, 250, z=40,
                      roles={"Category": [C("dim_fiscal_year", "fiscal_year")],
                             "Y": [M(MS, "Spending Budget"), M(MS, "Spending Actual")]},
                      sort=(C("dim_fiscal_year", "fiscal_year"), "Ascending"),
                      title="Spending: budget vs actual, FY2019–FY2026 (all years)",
                      alt="Columns comparing budgeted and actual spending by fiscal year"))
    c2 = p.add(visual("clusteredColumnChart", 646, 196, 610, 250, z=41,
                      roles={"Category": [C("dim_fiscal_year", "fiscal_year")],
                             "Y": [M(MS, "Revenue Budget"), M(MS, "Revenue Actual")]},
                      sort=(C("dim_fiscal_year", "fiscal_year"), "Ascending"),
                      title="Revenue: budget vs actual, FY2019–FY2026 (all years)",
                      alt="Columns comparing budgeted and actual revenue by fiscal year"))
    c3 = p.add(visual("clusteredColumnChart", PAD, 458, 610, 230, z=42,
                      roles={"Category": [C("dim_fiscal_year", "fiscal_year")],
                             "Y": [M(MS, "Spending Variance %"), M(MS, "Revenue Variance %")]},
                      sort=(C("dim_fiscal_year", "fiscal_year"), "Ascending"), objects=labels(),
                      title="Variance % by year: spending ran over in 7 of 8 years",
                      alt="Spending and revenue variance percentage by fiscal year"))
    p.add(textbox(646, 458, 610, 230, [
        [("Key findings (validated against SQL)", BOLD)],
        [("1. Operating spending exceeded the adopted budget in 7 of 8 years (+1.5% to +3.9%); "
          "FY2023 was the only year under (−0.4%).", BODY)],
        [("2. Overtime ran over budget every year: $501.7M in total, 89% of it in Police, Sheriff and Fire, "
          "while permanent salaries ran under budget every year.", BODY)],
        [("3. Property tax, the largest revenue source, beat its budget in all 8 years (average +8.9%): "
          "a conservative forecast that understates available resources.", BODY)],
        [("The cards follow the Fiscal year slicer; the three charts always show all years.", NOTE)],
    ], z=43, bg="#FFFFFF"))
    no_interaction(p, s["year"], [c1, c2, c3])
    rep.pages.append(p)

    # 2 ---------------------------------------------------------------- Department variance
    p = Page("Department Variance", filters=[page_filter("fact_gf_operating", "side", ["Spending"])])
    s = header(p, "Department Variance", "Which departments overspent their adopted budget, and by how much?")
    kpi_row(p, 84, [("Departments Over Budget", "Over budget (>5% and >$1M)"),
                    ("Departments Under Budget", "Under budget"),
                    ("Departments Within Tolerance", "Within tolerance"),
                    ("Spending Variance", "Net spending variance")])
    p.add(visual("clusteredBarChart", PAD, 196, 610, 470, z=40,
                 roles={"Category": [C("dim_department", "department")], "Y": [M(MS, "Spending Variance")]},
                 sort=(M(MS, "Spending Variance"), "Descending"), objects=labels(money=True),
                 title="Spending variance by department, largest overspend first",
                 alt="Bar chart of spending variance by department"))
    p.add(visual("tableEx", 646, 196, 610, 470, z=41,
                 roles={"Values": [C("dim_department", "department"), M(MS, "Spending Budget"),
                                   M(MS, "Spending Variance"),
                                   M(MS, "Spending Variance %"), M(MS, "Variance Flag")]},
                 sort=(M(MS, "Spending Variance"), "Descending"),
                 title="Department detail (flag: |variance| > 5% of budget and > $1M)",
                 alt="Table of departments with budget, actual, variance and flag"))
    rep.pages.append(p)

    # 3 ---------------------------------------------------------------- Persistent patterns
    p = Page("Persistent Patterns", filters=[page_filter("fact_gf_operating", "side", ["Spending"])])
    header(p, "Persistent Patterns", "Is a department's variance a one-off, or does it repeat every year?", year=False)
    kpi_row(p, 84, [("Spending Variance", "8-year spending variance"), ("Overtime Variance", "8-year overtime variance"),
                    ("Permanent Salaries Variance", "8-year permanent salaries variance")])
    p.add(visual("pivotTable", PAD, 196, W - 2 * PAD, 470, z=40,
                 roles={"Rows": [C("dim_department", "department")],
                        "Columns": [C("dim_fiscal_year", "fiscal_year")],
                        "Values": [M(MS, "Spending Variance")]},
                 title="Spending variance by department and fiscal year (row total = 8-year variance)",
                 alt="Matrix of spending variance by department and fiscal year"))
    rep.pages.append(p)

    # 4 ---------------------------------------------------------------- Overtime & personnel
    p = Page("Overtime & Personnel", filters=[page_filter("fact_gf_operating", "side", ["Spending"])])
    s = header(p, "Overtime & Personnel", "Is overtime funded by vacancies? Overtime over budget vs salaries under budget")
    kpi_row(p, 84, [("Overtime Budget", "Overtime budget"), ("Overtime Actual", "Overtime actual"),
                    ("Overtime Variance %", "Overtime vs budget"),
                    ("Permanent Salaries Variance", "Permanent salaries variance"),
                    ("Personnel Share %", "Personnel share")])
    o1 = p.add(visual("clusteredColumnChart", PAD, 196, 610, 470, z=40,
                      roles={"Category": [C("dim_fiscal_year", "fiscal_year")],
                             "Y": [M(MS, "Overtime Variance"), M(MS, "Permanent Salaries Variance")]},
                      sort=(C("dim_fiscal_year", "fiscal_year"), "Ascending"), objects=labels(money=True),
                      title="Overtime overrun vs permanent-salary underspend, by year (all years)",
                      alt="Columns of overtime variance and permanent salaries variance by year"))
    o2 = p.add(visual("clusteredBarChart", 646, 196, 610, 470, z=41,
                      roles={"Category": [C("dim_department", "department")],
                             "Y": [M(MS, "Overtime Variance")]},
                      sort=(M(MS, "Overtime Variance"), "Descending"), objects=labels(money=True),
                      filters=[{"name": uid("top10ot"), "type": "TopN",
                                "field": {"Column": {"Expression": {"SourceRef": {"Entity": "dim_department"}},
                                                     "Property": "department"}},
                                "filter": _topn("dim_department", "department", "Overtime Variance", 10)}],
                      title="Overtime variance, top 10 departments (follows the year slicer)",
                      alt="Bar chart of overtime variance by department"))
    no_interaction(p, s["year"], [o1])
    rep.pages.append(p)

    # 5 ---------------------------------------------------------------- Revenue forecasting
    p = Page("Revenue Forecasting", filters=[page_filter("fact_gf_operating", "side", ["Revenue"])])
    header(p, "Revenue Forecasting", "How accurate are the City's revenue budgets, and are they biased?", year=False)
    p.add(visual("pivotTable", PAD, 84, 790, 570, z=40,
                 roles={"Rows": [C("dim_account", "character")], "Columns": [C("dim_fiscal_year", "fiscal_year")],
                        "Values": [M(MS, "Revenue Variance %")]},
                 title="Forecast error by source and year (actual ÷ budget − 1; + = budget too low)",
                 alt="Matrix of revenue forecast error by source and year"))
    p.add(visual("tableEx", 826, 84, W - PAD - 826, 570, z=41,
                 roles={"Values": [C("dim_account", "character"), M(MS, "Revenue MAPE"), M(MS, "Revenue Bias"),
                                   M(MS, "Revenue Variance")]},
                 sort=(M(MS, "Revenue Variance"), "Descending"),
                 title="Accuracy by source, FY2019–FY2026",
                 alt="Table of revenue MAPE, bias and cumulative variance by source"))
    p.add(textbox(PAD, 664, W - 2 * PAD, 26, [[(
        "MAPE = mean absolute forecast error across years (over- and under-forecasts don't cancel). "
        "Bias = mean signed error. Small sources show large % errors on small budgets.", NOTE)]], z=70))
    rep.pages.append(p)

    # 6 ---------------------------------------------------------------- QA (hidden)
    p = Page("QA - Reconciliation", hidden=True)
    header(p, "QA – Reconciliation", "Compare with powerbi/KPI_RECONCILIATION_CHECKLIST.md (hidden page).", year=False)
    p.add(visual("tableEx", PAD, 84, W - 2 * PAD, 560, z=40,
                 roles={"Values": [C("dim_fiscal_year", "fiscal_year"), M(MS, "Spending Budget"),
                                   M(MS, "Spending Actual"), M(MS, "Spending Variance %"), M(MS, "Revenue Budget"),
                                   M(MS, "Revenue Actual"), M(MS, "Revenue Variance %"),
                                   M(MS, "Overtime Variance"), M(MS, "Departments Over Budget")]},
                 sort=(C("dim_fiscal_year", "fiscal_year"), "Ascending"),
                 title="Yearly KPIs (compare with outputs/tables/a01 and a05)", alt="Yearly KPI table"))
    rep.pages.append(p)
    return rep


def _topn(entity, prop, measure, n):
    return {"Version": 2, "From": [
        {"Name": "subquery", "Expression": {"Subquery": {"Query": {
            "Version": 2,
            "From": [{"Name": "d", "Entity": entity, "Type": 0}, {"Name": "m", "Entity": MS, "Type": 0}],
            "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": prop}, "Name": "field"}],
            "OrderBy": [{"Direction": 2, "Expression": {"Measure": {
                "Expression": {"SourceRef": {"Source": "m"}}, "Property": measure}}}],
            "Top": n}}}, "Type": 2},
        {"Name": "d", "Entity": entity, "Type": 0}],
        "Where": [{"Condition": {"In": {
            "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": prop}}],
            "Table": {"SourceRef": {"Source": "subquery"}}}}}]}


def main():
    write_project(OUT, NAME)
    build_model().write(OUT)
    build_report().write(OUT)
    print(f"Wrote {OUT / (NAME + '.pbip')}")


if __name__ == "__main__":
    main()

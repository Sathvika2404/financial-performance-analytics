"""Automated validation for the financial performance pipeline.

1. The SQL validation suite (sql/04_validation.sql) must report zero errors.
2. Independent recomputation: the headline numbers are recomputed in pandas directly from the
   RAW CSV extracts, with the scope rules re-implemented from the documentation (not from the
   SQL), and compared with the SQL results.

Run:  python -m pytest -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import run_pipeline  # noqa: E402

RAW = ROOT / "data" / "raw"
NON_REVENUE = {"Unappropriated Fund Balance", "Unappropriated Rev Retained",
               "Unappropriated Rev-Designated", "Prior Year Designated Reserve"}


def core_scope(df: pd.DataFrame) -> pd.DataFrame:
    """Core scope, re-implemented from docs/04: General Fund, Operating, no transfers or internal
    allocations, no non-revenue balancing sources, no expenditure recoveries."""
    ch = df["character"].fillna("")
    is_transfer = (ch.str.contains("transfer", case=False) | ch.str.contains("xfer", case=False)
                   | ch.str.upper().str.startswith("GFSUP") | (ch == "Carry-Forward Budgets Only"))
    keep = ((df.fund_type == "General Fund") & (df.fund_category == "Operating") & ~is_transfer
            & ~ch.isin(NON_REVENUE) & (ch != "Expenditure Recovery"))
    return df[keep]


@pytest.fixture(scope="session")
def con(tmp_path_factory):
    c = run_pipeline.build(tmp_path_factory.mktemp("db") / "test.duckdb")
    yield c
    c.close()


@pytest.fixture(scope="session")
def raw():
    b = pd.read_csv(RAW / "sf_budget.csv", dtype=str)
    a = pd.read_csv(RAW / "sf_actuals.csv", dtype=str)
    b["amt"] = b.budget.astype(float)
    a["amt"] = a.amount.astype(float)
    a = a[a.related_govt_units.str.upper() != "YES"]
    for d in (a, b):
        d["fy"] = d.fiscal_year.astype(int)
    return core_scope(b), core_scope(a)


def sql_df(con, q):
    return con.execute(q).df()


def test_sql_validation_has_no_errors(con):
    v = sql_df(con, "SELECT * FROM validation_results")
    errors = v[(v.severity == "error") & (v.failures != 0)]
    assert errors.empty, errors.to_string()


def test_core_spending_and_revenue_by_year(con, raw):
    b, a = raw
    sql = sql_df(con, "SELECT * FROM a01_core_summary_by_year").set_index("fiscal_year")
    for side, col in (("Spending", "spending"), ("Revenue", "revenue")):
        pb = b[b.revenue_or_spending == side].groupby("fy").amt.sum()
        pa = a[a.revenue_or_spending == side].groupby("fy").amt.sum()
        for fy in range(2019, 2027):
            assert float(sql.loc[fy, f"{col}_budget"]) == pytest.approx(pb[fy], abs=0.01), (side, fy)
            assert float(sql.loc[fy, f"{col}_actual"]) == pytest.approx(pa[fy], abs=0.01), (side, fy)


def test_overtime_overrun_every_year(con, raw):
    b, a = raw
    ob = b[(b.revenue_or_spending == "Spending") & (b.object == "Overtime")].groupby("fy").amt.sum()
    oa = a[(a.revenue_or_spending == "Spending") & (a.object == "Overtime")].groupby("fy").amt.sum()
    sql = sql_df(con, "SELECT * FROM a05_overtime_vs_budget").set_index("fiscal_year")
    for fy in range(2019, 2027):
        assert float(sql.loc[fy, "ot_variance"]) == pytest.approx(oa[fy] - ob[fy], abs=0.01)
    assert (oa > ob).all(), "the finding 'overtime over budget in every year' must hold"


def test_police_sheriff_fire_share_of_overtime_overrun(con, raw):
    b, a = raw
    sel = lambda d: d[(d.revenue_or_spending == "Spending") & (d.object == "Overtime")]
    over = sel(a).groupby("department_code").amt.sum().sub(sel(b).groupby("department_code").amt.sum(), fill_value=0)
    share = over[["POL", "SHF", "FIR"]].sum() / over.sum()
    sql = sql_df(con, "SELECT SUM(share_of_total_overrun) FROM a06_overtime_by_department "
                      "WHERE department_code IN ('POL','SHF','FIR')").iloc[0, 0]
    assert float(sql) == pytest.approx(share, abs=1e-6)


def test_property_tax_forecast_bias(con, raw):
    b, a = raw
    sel = lambda d: d[(d.revenue_or_spending == "Revenue") & (d.character == "Property Taxes")].groupby("fy").amt.sum()
    err = sel(a) / sel(b) - 1
    sql = sql_df(con, "SELECT mean_bias, worst_under FROM a04_revenue_forecast_accuracy WHERE revenue_source = 'Property Taxes'")
    assert float(sql.mean_bias[0]) == pytest.approx(err.mean(), abs=1e-6)
    assert float(sql.worst_under[0]) == pytest.approx(err.min(), abs=1e-6)


def test_fy2026_department_variances(con, raw):
    b, a = raw
    sel = lambda d: d[(d.revenue_or_spending == "Spending") & (d.fy == 2026)].groupby("department_code").amt.sum()
    var = sel(a).sub(sel(b), fill_value=0)
    sql = sql_df(con, "SELECT department_code, variance FROM a02_department_variance WHERE fiscal_year = 2026").set_index("department_code")
    for d in ("DPH", "HSA", "POL", "FIR"):
        assert float(sql.loc[d, "variance"]) == pytest.approx(var[d], abs=0.01)


def test_documented_findings_from_raw(raw):
    """Figures quoted in README and docs/07, recomputed from the raw CSVs (independent of SQL)."""
    b, a = raw
    sp = lambda d: d[d.revenue_or_spending == "Spending"]
    rv = lambda d: d[d.revenue_or_spending == "Revenue"]
    # Spending over budget in 7 of 8 years; cumulative overrun $652.2M
    var = sp(a).groupby("fy").amt.sum() - sp(b).groupby("fy").amt.sum()
    assert (var > 0).sum() == 7 and var.idxmin() == 2023
    assert var.sum() / 1e6 == pytest.approx(652.2, abs=0.05)
    # Revenue above budget in 5 of 8 years; FY2026 +$863.3M
    rvar = rv(a).groupby("fy").amt.sum() - rv(b).groupby("fy").amt.sum()
    assert (rvar > 0).sum() == 5
    assert rvar[2026] / 1e6 == pytest.approx(863.3, abs=0.05)
    # Property tax above budget in all 8 years, cumulative +$1.40B
    pt = lambda d: rv(d)[rv(d).character == "Property Taxes"].groupby("fy").amt.sum()
    assert (pt(a) > pt(b)).all()
    assert (pt(a) - pt(b)).sum() / 1e9 == pytest.approx(1.40, abs=0.005)
    # Permanent salaries under budget every year; 8-year total -$844.1M
    ps = lambda d: sp(d)[sp(d).object == "Permanent Salaries - Misc"].groupby("fy").amt.sum()
    psv = ps(a) - ps(b)
    assert (psv < 0).all() and psv.sum() / 1e6 == pytest.approx(-844.1, abs=0.05)
    # FY2026 Non-Personnel Services $141.3M (19.1%) over budget
    nps = lambda d: sp(d)[(sp(d).fy == 2026) & (sp(d).character == "Non-Personnel Services")].amt.sum()
    assert (nps(a) - nps(b)) / 1e6 == pytest.approx(141.3, abs=0.05)
    assert nps(a) / nps(b) - 1 == pytest.approx(0.191, abs=0.0005)

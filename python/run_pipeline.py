"""Run the financial performance analytics pipeline end to end.

Steps
  1. data/raw/*.csv            (etl/download_data.py, SHA-256 recorded in MANIFEST.json)
  2. sql/01_staging.sql        typed staging tables
  3. sql/02_model.sql          budget-vs-actual star schema
  4. sql/03_analysis/*.sql     one result table per business question
  5. sql/04_validation.sql     data-quality + reconciliation checks (fails the run on errors)
  6. exports
       data/processed/*.parquet   star schema for Power BI and the Excel workbook
       outputs/tables/*.csv       every analysis result
       outputs/results.json       headline metrics used by docs, website and the
                                  Power BI KPI reconciliation checklist

Usage:  python python/run_pipeline.py
"""
from __future__ import annotations

import json
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
DB_PATH = ROOT / "build" / "finance.duckdb"
MODEL_TABLES = ["dim_fiscal_year", "dim_department", "dim_account", "fact_budget_actual"]


def run_sql_file(con: duckdb.DuckDBPyConnection, path: Path) -> None:
    sql = path.read_text(encoding="utf-8").replace("{raw}", RAW.as_posix())
    con.execute(sql)


def to_jsonable(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return v


def table_records(con, name: str) -> list[dict]:
    rel = con.execute(f"SELECT * FROM {name}")
    cols = [d[0] for d in rel.description]
    return [{c: to_jsonable(v) for c, v in zip(cols, row)} for row in rel.fetchall()]


def build(db_path: Path = DB_PATH) -> duckdb.DuckDBPyConnection:
    missing = [f for f in ("sf_budget.csv", "sf_actuals.csv") if not (RAW / f).exists()]
    if missing:
        sys.exit(f"Raw data missing ({missing}). Run: python etl/download_data.py")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))
    run_sql_file(con, ROOT / "sql" / "01_staging.sql")
    run_sql_file(con, ROOT / "sql" / "02_model.sql")
    for f in sorted((ROOT / "sql" / "03_analysis").glob("a*.sql")):
        body = f.read_text(encoding="utf-8").strip().rstrip(";")
        con.execute(f"CREATE OR REPLACE TABLE {f.stem} AS {body}")
    run_sql_file(con, ROOT / "sql" / "04_validation.sql")
    return con


def export(con: duckdb.DuckDBPyConnection) -> dict:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    (OUTPUTS / "tables").mkdir(parents=True, exist_ok=True)
    for t in MODEL_TABLES:
        con.execute(f"COPY {t} TO '{(PROCESSED / (t + '.parquet')).as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    analysis = sorted(p.stem for p in (ROOT / "sql" / "03_analysis").glob("a*.sql")) + ["validation_results"]
    for t in analysis:
        con.execute(f"COPY {t} TO '{(OUTPUTS / 'tables' / (t + '.csv')).as_posix()}' (HEADER, DELIMITER ',')")

    # Compact General Fund extract for the Excel workbook (loaded there by Power Query).
    xl_dir = ROOT / "excel" / "data"
    xl_dir.mkdir(parents=True, exist_ok=True)
    con.execute(f"""COPY (
        SELECT f.fiscal_year AS "Fiscal Year", f.side AS "Side", dd.department AS "Department",
               dd.org_group AS "Organization Group", acc.character AS "Category", acc.object AS "Account",
               acc.account_group AS "Account Group",
               ROUND(SUM(f.budget_amount), 2) AS "Budget", ROUND(SUM(f.actual_amount), 2) AS "Actual"
        FROM fact_budget_actual f
        JOIN dim_department dd USING (department_code)
        JOIN dim_account acc USING (side, character_code, object_code)
        WHERE f.in_core_scope
        GROUP BY ALL
        ORDER BY 1, 2, 3, 5, 6
    ) TO '{(xl_dir / "gf_core_budget_actual.csv").as_posix()}' (HEADER, DELIMITER ',')""")

    one = lambda q: to_jsonable(con.execute(q).fetchone()[0])
    manifest = json.loads((RAW / "MANIFEST.json").read_text(encoding="utf-8"))
    results = {
        "generated_by": "python/run_pipeline.py",
        "source": "City and County of San Francisco, DataSF: Budget (xdgd-c79v) and Spending and Revenue (bpnb-jwfb), ODC-PDDL",
        "snapshot_downloaded_at": manifest["downloaded_at"],
        "data_profile": {
            "budget_rows": one("SELECT COUNT(*) FROM stg_budget"),
            "actual_rows": one("SELECT COUNT(*) FROM stg_actuals"),
            "fact_lines": one("SELECT COUNT(*) FROM fact_budget_actual"),
            "core_scope_lines": one("SELECT COUNT(*) FROM fact_budget_actual WHERE in_core_scope"),
            "departments": one("SELECT COUNT(*) FROM dim_department"),
            "fiscal_years": [2019, 2026],
        },
        "core_by_year": table_records(con, "a01_core_summary_by_year"),
        "department_fy2026": table_records(con, "(SELECT * FROM a02_department_variance WHERE fiscal_year = 2026 ORDER BY ABS(variance) DESC LIMIT 15)"),
        "flag_counts_fy2026": table_records(con, "(SELECT variance_flag, COUNT(*) AS departments FROM a02_department_variance WHERE fiscal_year = 2026 GROUP BY 1 ORDER BY 1)"),
        "cost_categories": table_records(con, "a03_cost_category_trend"),
        "revenue_accuracy": table_records(con, "a04_revenue_forecast_accuracy"),
        "overtime_by_year": table_records(con, "a05_overtime_vs_budget"),
        "overtime_by_department": table_records(con, "(SELECT * FROM a06_overtime_by_department LIMIT 10)"),
        "persistent_variance": table_records(con, "a07_persistent_variance"),
        "all_funds_fy2026": table_records(con, "a08_all_funds_by_fund_type"),
        "bridge_fy2026": table_records(con, "a09_variance_bridge_fy2026"),
        "personnel_mix": table_records(con, "a10_personnel_mix"),
        "validation": table_records(con, "validation_results"),
    }
    (OUTPUTS / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def main() -> int:
    con = build()
    results = export(con)
    errors = [v for v in results["validation"] if v["severity"] == "error" and v["failures"] != 0]
    warns = [v for v in results["validation"] if v["severity"] == "warn" and v["failures"] != 0]
    for v in results["validation"]:
        mark = "PASS" if v["failures"] == 0 else ("WARN" if v["severity"] == "warn" else "FAIL")
        print(f"  [{mark}] {v['check_name']}: {v['failures']}")
    print(f"Validation: {len(results['validation']) - len(errors) - len(warns)} passed, "
          f"{len(warns)} warnings (documented), {len(errors)} errors")
    con.close()
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

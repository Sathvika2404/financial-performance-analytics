"""Download San Francisco's Budget and Spending & Revenue datasets (public domain, ODC-PDDL).

Source portal: DataSF (https://data.sf.gov). Datasets:
  - Budget                 xdgd-c79v   (adopted budget by fiscal year)
  - Spending and Revenue   bpnb-jwfb   (actuals by fiscal year)

Only complete fiscal years FY2019–FY2026 are downloaded (SF's fiscal year runs July–June, so
FY2026 = July 2025–June 2026). FY2027 is still in progress and is excluded so a partial year is
never compared against a full-year budget.

The SODA API is paged in 50,000-row chunks with a stable ORDER BY, so the result is
deterministic for a given snapshot. Each file's row count and SHA-256 are written to
data/raw/MANIFEST.json; the data is republished weekly by the City, so a later download
can legitimately differ (the manifest records the snapshot used).

Usage:  python etl/download_data.py
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
BASE = "https://data.sf.gov/resource/{id}.csv"
FIRST_FY, LAST_FY = 2019, 2026
PAGE = 50_000
DATASETS = {
    "budget": ("xdgd-c79v", "budget"),
    "actuals": ("bpnb-jwfb", "amount"),
}
KEY_ORDER = ("fiscal_year, revenue_or_spending, department_code, program_code, character_code, "
             "object_code, sub_object_code, fund_code, fund_category_code, :id")


def fetch(url: str, tries: int = 4) -> str:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "portfolio-analytics-etl/1.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read().decode("utf-8")
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))
    raise RuntimeError("unreachable")


def download(name: str, dataset_id: str) -> dict:
    out = RAW / f"sf_{name}.csv"
    where = f"fiscal_year >= '{FIRST_FY}' AND fiscal_year <= '{LAST_FY}'"
    header, rows, offset = None, 0, 0
    with out.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        while True:
            q = urllib.parse.urlencode({"$where": where, "$order": KEY_ORDER, "$limit": PAGE, "$offset": offset})
            text = fetch(BASE.format(id=dataset_id) + "?" + q)
            reader = csv.reader(io.StringIO(text))
            page_header = next(reader)
            if header is None:
                header = page_header
                writer.writerow(header)
            page = list(reader)
            writer.writerows(page)
            rows += len(page)
            print(f"  {name}: {rows:,} rows")
            if len(page) < PAGE:
                break
            offset += PAGE
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    return {"file": out.name, "dataset_id": dataset_id, "rows": rows, "sha256": sha,
            "source": f"https://data.sf.gov/d/{dataset_id}", "license": "ODC-PDDL-1.0"}


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    manifest = {"downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "fiscal_years": [FIRST_FY, LAST_FY], "files": []}
    for name, (dataset_id, _) in DATASETS.items():
        print(f"Downloading {name} ({dataset_id}) ...")
        manifest["files"].append(download(name, dataset_id))
    (RAW / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Wrote", RAW / "MANIFEST.json")


if __name__ == "__main__":
    main()

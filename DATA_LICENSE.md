# Data license and attribution

**Source:** City and County of San Francisco, published on DataSF (data.sf.gov):

| Dataset | ID | Link |
|---|---|---|
| Budget | `xdgd-c79v` | https://data.sf.gov/d/xdgd-c79v |
| Spending and Revenue (actuals) | `bpnb-jwfb` | https://data.sf.gov/d/bpnb-jwfb |

**License:** Open Data Commons Public Domain Dedication and License (ODC-PDDL 1.0),
https://opendatacommons.org/licenses/pddl/1-0/. DataSF publishes these datasets in the public domain,
so they can be copied, modified and redistributed without restriction. Attribution is given here as good practice.

**This is real government data,** not a synthetic dataset. Figures describe the City's published budget and
accounting records as downloaded on 2026-12-24 (UTC); the City can revise them later.

**What this repository redistributes:** the derived model tables in `data/processed/` (Parquet), the Excel
extract in `excel/data/`, and the analysis outputs in `outputs/`. The raw CSVs (about 150 MB) aren't committed;
`etl/download_data.py` re-downloads them and `data/raw/MANIFEST.json` records the row counts and SHA-256 of the
snapshot used. A later download can differ if the City revises its data.

No personal data is involved: both datasets are aggregated to department and account level.

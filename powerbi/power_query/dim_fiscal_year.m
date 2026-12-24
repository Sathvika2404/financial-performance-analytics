// dim_fiscal_year: FY2019–FY2026. San Francisco's fiscal year runs July–June (FY2026 = Jul 2025–Jun 2026).
let
    Source = Parquet.Document(File.Contents(DataFolder & "dim_fiscal_year.parquet")),
    Typed  = Table.TransformColumnTypes(Source, {{"fiscal_year", Int64.Type}, {"start_date", type date}, {"end_date", type date}})
in
    Typed

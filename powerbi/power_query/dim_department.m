// dim_department: latest name and organization group per department code.
// The department name already starts with its code (e.g. "POL Police").
let
    Source = Parquet.Document(File.Contents(DataFolder & "dim_department.parquet")),
    Typed  = Table.TransformColumnTypes(Source, {{"first_fiscal_year", Int64.Type}, {"last_fiscal_year", Int64.Type}})
in
    Typed

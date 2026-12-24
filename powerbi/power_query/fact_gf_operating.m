// fact_gf_operating: General Fund operating lines only (in_core_scope = true), the same
// scope as every SQL query in sql/03_analysis. Source: data\processed\fact_budget_actual.parquet
// Grain: fiscal year × side × department × character × object × fund type × fund category.
let
    Source   = Parquet.Document(File.Contents(DataFolder & "fact_budget_actual.parquet")),
    Core     = Table.SelectRows(Source, each [in_core_scope] = true),
    Kept     = Table.SelectColumns(Core, {"line_key", "fiscal_year", "side", "department_code",
                 "character_code", "object_code", "budget_amount", "actual_amount", "variance_amount"}),
    // Money as Decimal Number; amounts are whole cents so there is no rounding loss.
    Typed    = Table.TransformColumnTypes(Kept, {{"line_key", Int64.Type}, {"fiscal_year", Int64.Type},
                 {"side", type text}, {"department_code", type text}, {"character_code", type text},
                 {"object_code", type text}, {"budget_amount", type number}, {"actual_amount", type number},
                 {"variance_amount", type number}}),
    // dim_account has a three-part key; one text key keeps the relationship single-column.
    WithKey  = Table.AddColumn(Typed, "account_key",
                 each [side] & "|" & [character_code] & "|" & [object_code], type text)
in
    WithKey

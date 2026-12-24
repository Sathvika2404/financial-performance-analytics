// dim_account: one row per side × character × object. Source: data\processed\dim_account.parquet
let
    Source  = Parquet.Document(File.Contents(DataFolder & "dim_account.parquet")),
    WithKey = Table.AddColumn(Source, "account_key",
                each [side] & "|" & [character_code] & "|" & [object_code], type text)
in
    WithKey

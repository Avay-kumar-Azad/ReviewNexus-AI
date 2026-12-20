let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false, HierarchicalNavigation=false]),
    Source = Table.SelectColumns(Database{[Schema="public", Item="brands"]}[Data], {"brand_id", "brand_name"}),
    Labeled = Table.AddColumn(Source, "brand_label", each [brand_name] & " [" & Number.ToText([brand_id], "0", "en-US") & "]", type text),
    Rows = Table.RenameColumns(Labeled, {{"brand_id", "brand_key"}}),
    Selected = Table.SelectColumns(Rows,{"brand_key", "brand_label"}),
    Typed = Table.TransformColumnTypes(Selected,{{"brand_key", Int64.Type}, {"brand_label", type text}})
in
    Typed

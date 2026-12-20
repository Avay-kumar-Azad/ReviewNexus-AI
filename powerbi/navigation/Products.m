let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false, HierarchicalNavigation=false]),
    Pairs = Table.Distinct(Table.SelectColumns(Database{[Schema="public", Item="rn_sample"]}[Data], {"platform", "product"})),
    Keys = Table.AddColumn(Pairs,"product_key",each [platform] & ":" & Text.Lower(Binary.ToText(Text.ToBinary([product], TextEncoding.Utf8), BinaryEncoding.Hex), "en-US"), type text),
    Rows = Table.AddColumn(Keys,"product_label",each [platform] & " / " & [product] & " [" & Text.AfterDelimiter([product_key],":") & "]", type text),
    Selected = Table.SelectColumns(Rows,{"product_key", "product_label"}),
    Typed = Table.TransformColumnTypes(Selected,{{"product_key", type text}, {"product_label", type text}})
in
    Typed

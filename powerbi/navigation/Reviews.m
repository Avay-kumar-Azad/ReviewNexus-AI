let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false, HierarchicalNavigation=false]),
    Sample = Table.SelectColumns(Database{[Schema="public", Item="rn_sample"]}[Data], {"review_id", "platform", "product", "category", "brand", "review_date", "rating", "sentiment"}),
    Keys = Table.AddColumn(Sample,"product_key",each [platform] & ":" & Text.Lower(Binary.ToText(Text.ToBinary([product], TextEncoding.Utf8), BinaryEncoding.Hex), "en-US"), type text),
    BrandMap = Table.SelectColumns(Database{[Schema="public", Item="brands"]}[Data], {"brand_name", "brand_id"}),
    BrandJoin = Table.NestedJoin(Keys,{"brand"},BrandMap,{"brand_name"},"mapped",JoinKind.LeftOuter),
    Mapped = Table.ExpandTableColumn(BrandJoin,"mapped",{"brand_id"},{"brand_key"}),
    Scores = Table.SelectColumns(Database{[Schema="public", Item="sentiment_results"]}[Data], {"review_id", "predicted_sentiment", "model_version", "predicted_at", "result_id"}),
    Current = Table.SelectRows(Scores,each [model_version]="PUBLICATION_MODEL_UNSET"),
    Sorted = Table.Buffer(Table.Sort(Current,{{"predicted_at",Order.Descending},{"result_id",Order.Descending}})),
    Latest = Table.Distinct(Sorted,{"review_id"}),
    Joined = Table.NestedJoin(Mapped,{"review_id"},Latest,{"review_id"},"scores",JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Joined,"scores",{"predicted_sentiment"},{"prediction"}),
    Rows = Table.RenameColumns(Expanded, {{"review_id", "review_key"}, {"review_date", "observed"}, {"sentiment", "proxy"}}),
    Selected = Table.SelectColumns(Rows,{"review_key", "product_key", "platform", "category", "brand_key", "observed", "rating", "proxy", "prediction"}),
    Typed = Table.TransformColumnTypes(Selected,{{"review_key", type text}, {"product_key", type text}, {"platform", type text}, {"category", type text}, {"brand_key", Int64.Type}, {"observed", type date}, {"rating", Int64.Type}, {"proxy", type text}, {"prediction", type text}})
in
    Table.TransformColumns(Typed, {{"rating", each if List.Contains({1,2,3,4,5}, _) then _ else error "Invalid rating", Int64.Type}})

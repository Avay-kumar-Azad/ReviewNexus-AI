let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false, HierarchicalNavigation=false]),
    Rows = Table.RenameColumns(Table.SelectColumns(Database{[Schema="public", Item="rn_complaints"]}[Data], {"review_id", "issue"}), {{"review_id", "review_key"}}),
    Selected = Table.SelectColumns(Rows,{"review_key", "issue"}),
    Typed = Table.TransformColumnTypes(Selected,{{"review_key", type text}, {"issue", type text}})
in
    Typed

let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false, HierarchicalNavigation=false]),
    Rows = Table.RenameColumns(Table.SelectColumns(Database{[Schema="public", Item="complaint_categories"]}[Data], {"complaint_name"}), {{"complaint_name", "issue"}}),
    Selected = Table.SelectColumns(Rows,{"issue"}),
    Typed = Table.TransformColumnTypes(Selected,{{"issue", type text}})
in
    Typed

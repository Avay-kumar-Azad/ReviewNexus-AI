let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false, HierarchicalNavigation=false]),
    Rows = Table.RenameColumns(Table.SelectColumns(Database{[Schema="public", Item="platforms"]}[Data], {"platform_name"}), {{"platform_name", "platform"}}),
    Selected = Table.SelectColumns(Rows,{"platform"}),
    Typed = Table.TransformColumnTypes(Selected,{{"platform", type text}})
in
    Typed

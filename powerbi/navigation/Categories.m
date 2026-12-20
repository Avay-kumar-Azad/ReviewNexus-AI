let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false, HierarchicalNavigation=false]),
    Rows = Table.RenameColumns(Table.SelectColumns(Database{[Schema="public", Item="categories"]}[Data], {"category_name"}), {{"category_name", "category"}}),
    Selected = Table.SelectColumns(Rows,{"category"}),
    Typed = Table.TransformColumnTypes(Selected,{{"category", type text}})
in
    Typed

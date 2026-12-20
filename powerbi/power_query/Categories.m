let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false]),
    Rows = Value.NativeQuery(Database, "select category_name category from public.categories", null, [EnableFolding=true]),
    Typed = Table.TransformColumnTypes(Rows, {{"category", type text}})
in
    Typed

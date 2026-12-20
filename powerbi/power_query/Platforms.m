let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false]),
    Rows = Value.NativeQuery(Database, "select platform_name platform from public.platforms", null, [EnableFolding=true]),
    Typed = Table.TransformColumnTypes(Rows, {{"platform", type text}})
in
    Typed

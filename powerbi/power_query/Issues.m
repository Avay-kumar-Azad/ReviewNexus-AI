let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false]),
    Rows = Value.NativeQuery(Database, "select complaint_name issue from public.complaint_categories", null, [EnableFolding=true]),
    Typed = Table.TransformColumnTypes(Rows, {{"issue", type text}})
in
    Typed

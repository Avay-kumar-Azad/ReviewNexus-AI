let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false]),
    Rows = Value.NativeQuery(Database, "select review_id as review_key,issue from public.rn_complaints", null, [EnableFolding=true]),
    Typed = Table.TransformColumnTypes(Rows, {{"review_key", type text}, {"issue", type text}})
in
    Typed

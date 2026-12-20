let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false]),
    Rows = Value.NativeQuery(Database, "select brand_id brand_key, brand_name||' ['||brand_id||']' brand_label from public.brands", null, [EnableFolding=true]),
    Typed = Table.TransformColumnTypes(Rows, {{"brand_key", Int64.Type}, {"brand_label", type text}})
in
    Typed

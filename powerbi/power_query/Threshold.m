let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false]),
    Rows = Value.NativeQuery(Database, "select unnest(array[10,20,30,50,100,200]) as minimum", null, [EnableFolding=true]),
    Typed = Table.TransformColumnTypes(Rows, {{"minimum", Int64.Type}})
in
    Typed

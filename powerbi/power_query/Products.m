let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false]),
    Rows = Value.NativeQuery(Database, "select platform||':'||encode(convert_to(product,'UTF8'),'hex') product_key, platform||' / '||product||' ['||encode(convert_to(product,'UTF8'),'hex')||']' product_label from (select distinct platform,product from public.rn_sample) p", null, [EnableFolding=true]),
    Typed = Table.TransformColumnTypes(Rows, {{"product_key", type text}, {"product_label", type text}})
in
    Typed

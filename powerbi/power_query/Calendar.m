let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false]),
    Rows = Value.NativeQuery(Database, "select dt::date as day,to_char(dt,'YYYY-MM') as period,extract(year from dt)::int as yr from generate_series((select date_trunc('year',min(review_date)) from public.reviews), (select date_trunc('year',max(review_date))+interval '1 year - 1 day' from public.reviews),interval '1 day') dt", null, [EnableFolding=true]),
    Typed = Table.TransformColumnTypes(Rows, {{"day", type date}, {"period", type text}, {"yr", Int64.Type}})
in
    Typed

let
    Database = PostgreSQL.Database(ServerName, DatabaseName, [CreateNavigationProperties=false]),
    Rows = Value.NativeQuery(Database, "select s.review_id as review_key, platform||':'||encode(convert_to(product,'UTF8'),'hex') as product_key, platform,category,b.brand_id as brand_key, review_date as observed,rating,sentiment as proxy,predicted_sentiment as prediction from public.rn_sample s left join public.brands b on b.brand_name=s.brand left join (select distinct on (review_id) review_id,predicted_sentiment from public.sentiment_results where model_version='PUBLICATION_MODEL_UNSET' order by review_id,predicted_at desc,result_id desc) m using(review_id)", null, [EnableFolding=true]),
    Typed = Table.TransformColumnTypes(Rows, {{"review_key", type text}, {"product_key", type text}, {"platform", type text}, {"category", type text}, {"brand_key", Int64.Type}, {"observed", type date}, {"rating", Int64.Type}, {"proxy", type text}, {"prediction", type text}})
in
    Table.TransformColumns(Typed, {{"rating", each if List.Contains({1,2,3,4,5}, _) then _ else error "Invalid rating", Int64.Type}})

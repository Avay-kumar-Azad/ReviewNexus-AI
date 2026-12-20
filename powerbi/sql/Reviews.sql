select s.review_id as review_key, platform||':'||encode(convert_to(product,'UTF8'),'hex') as product_key, platform,category,b.brand_id as brand_key,
review_date as observed,rating,sentiment as proxy,predicted_sentiment as prediction
from public.rn_sample s left join public.brands b on b.brand_name=s.brand
left join (select distinct on (review_id) review_id,predicted_sentiment
from public.sentiment_results where model_version='PUBLICATION_MODEL_UNSET'
order by review_id,predicted_at desc,result_id desc) m using(review_id)

-- New analytical views only. Run via the guarded installer.
CREATE VIEW public.rn_sample WITH (security_invoker=true) AS
SELECT r.review_id, f.platform_name AS platform, p.source_product_id AS product,
       c.category_name AS category, b.brand_name AS brand, r.rating, r.sentiment,
       r.review_date, r.helpful_votes, r.verified_purchase, char_length(r.review_text) AS chars,
       r.source_customer_id IS NOT NULL AS known_customer,
       coalesce(h.hits,0) AS hits
FROM public.reviews r JOIN public.products p USING(platform_id,source_product_id)
JOIN public.platforms f USING(platform_id) JOIN public.categories c USING(category_id)
LEFT JOIN public.brands b USING(brand_id)
LEFT JOIN (SELECT review_id,count(*) AS hits FROM public.review_complaints GROUP BY review_id) h USING(review_id);

CREATE VIEW public.rn_complaints WITH (security_invoker=true) AS
SELECT s.*, t.complaint_name AS issue
FROM public.rn_sample s JOIN public.review_complaints x USING(review_id)
JOIN public.complaint_categories t USING(complaint_category_id);

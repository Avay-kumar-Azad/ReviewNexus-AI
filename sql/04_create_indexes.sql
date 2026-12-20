-- Run once. Name collisions fail the entire transaction.
BEGIN;
SET LOCAL search_path = pg_catalog, public;
SET LOCAL lock_timeout = '5s';
DO $guard$
BEGIN
    IF current_database() <> 'reviewnexus_db' OR current_setting('server_encoding') <> 'UTF8' THEN
        RAISE EXCEPTION 'Expected reviewnexus_db with UTF8 encoding';
    END IF;
END;
$guard$;
DO $tables$
BEGIN
    IF (SELECT array_agg(tablename::text ORDER BY tablename::text COLLATE "C")
        FROM pg_tables WHERE schemaname='public') IS DISTINCT FROM
        ARRAY['ai_insights','analysis_history','brands','categories','complaint_categories','customers','platforms','products','review_complaints','reviews','sentiment_results','users'] THEN
        RAISE EXCEPTION 'Unexpected public tables. Stop and inspect schema drift.';
    END IF;
END;
$tables$;

CREATE INDEX ix_products_category ON public.products(category_id);
CREATE INDEX ix_products_brand ON public.products(brand_id) WHERE brand_id IS NOT NULL;
CREATE INDEX ix_reviews_product ON public.reviews(platform_id, source_product_id);
CREATE INDEX ix_reviews_customer ON public.reviews(platform_id, source_customer_id) WHERE source_customer_id IS NOT NULL;
CREATE INDEX ix_reviews_date ON public.reviews(review_date) WHERE review_date IS NOT NULL;
CREATE INDEX ix_reviews_rating ON public.reviews(rating);
CREATE INDEX ix_reviews_sentiment_platform ON public.reviews(sentiment, platform_id);
CREATE INDEX ix_complaints_category ON public.review_complaints(complaint_category_id);
CREATE INDEX ix_insights_user_time ON public.ai_insights(user_id, generated_at DESC);
CREATE INDEX ix_history_user_time ON public.analysis_history(user_id, occurred_at DESC);
COMMIT;

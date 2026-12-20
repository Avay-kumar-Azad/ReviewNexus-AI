-- Repeating the seed leaves matching rows untouched. Reject extra values.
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

INSERT INTO public.platforms (platform_name) VALUES
    ('Amazon'),
    ('Flipkart')
ON CONFLICT (platform_name) DO NOTHING;

INSERT INTO public.categories (category_name) VALUES
    ('Smartphones'),
    ('Laptops'),
    ('Headphones'),
    ('Smartwatches'),
    ('Smart TVs'),
    ('Speakers'),
    ('Electronic Accessories'),
    ('Other Electronics'),
    ('Unclassified')
ON CONFLICT (category_name) DO NOTHING;

INSERT INTO public.complaint_categories (complaint_name) VALUES
    ('Product quality'),
    ('Battery'),
    ('Display'),
    ('Camera'),
    ('Delivery delays'),
    ('Packaging damage'),
    ('Pricing'),
    ('Product defects'),
    ('Customer service'),
    ('Refund and replacement')
ON CONFLICT (complaint_name) DO NOTHING;

DO $verify$
BEGIN
    IF (SELECT count(*) FROM public.platforms) <> 2
       OR (SELECT count(*) FROM public.categories) <> 9
       OR (SELECT count(*) FROM public.complaint_categories) <> 10 THEN
        RAISE EXCEPTION 'Unexpected taxonomy rows. No seed changes committed.';
    END IF;
END;
$verify$;
COMMIT;

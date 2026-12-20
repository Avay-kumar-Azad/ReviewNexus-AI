-- Expect twelve true results. No private data returned.
WITH inventory(table_name, expected_rows, actual_rows) AS (
    SELECT 'users', 0, count(*) FROM public.users
    UNION ALL
    SELECT 'platforms', 2, count(*) FROM public.platforms
    UNION ALL
    SELECT 'categories', 9, count(*) FROM public.categories
    UNION ALL
    SELECT 'brands', 0, count(*) FROM public.brands
    UNION ALL
    SELECT 'products', 0, count(*) FROM public.products
    UNION ALL
    SELECT 'customers', 0, count(*) FROM public.customers
    UNION ALL
    SELECT 'reviews', 0, count(*) FROM public.reviews
    UNION ALL
    SELECT 'sentiment_results', 0, count(*) FROM public.sentiment_results
    UNION ALL
    SELECT 'complaint_categories', 10, count(*) FROM public.complaint_categories
    UNION ALL
    SELECT 'review_complaints', 0, count(*) FROM public.review_complaints
    UNION ALL
    SELECT 'ai_insights', 0, count(*) FROM public.ai_insights
    UNION ALL
    SELECT 'analysis_history', 0, count(*) FROM public.analysis_history
)
SELECT *, expected_rows=actual_rows AS passed FROM inventory ORDER BY table_name;

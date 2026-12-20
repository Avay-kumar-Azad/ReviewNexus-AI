-- Q11 Products | Which products have the strongest ratings on each platform?
-- Rank qualifying products with ROW_NUMBER and deterministic ties.
-- Shortlist consistently high-rated product keys.
-- Collected reviews only. No marketplace or causal inference.
WITH g AS (SELECT platform,product,count(*) n,avg(rating) score FROM public.rn_sample GROUP BY 1,2 HAVING count(*)>=20), ranked AS (SELECT *,row_number() over(partition by platform order by score DESC,n DESC,product) pos FROM g) SELECT platform,product,n,round(score,3) mean_rating,pos FROM ranked WHERE pos<=10 ORDER BY platform,pos;

-- Q12 Products | Which products have the weakest mean ratings?
-- Use HAVING to require 20 reviews per product.
-- Prioritize investigation of low means with adequate volume.
-- Collected reviews only. No marketplace or causal inference.
SELECT platform,product,count(*) reviews,round(avg(rating),3) score FROM public.rn_sample GROUP BY 1,2 HAVING count(*)>=20 ORDER BY score,1,2 LIMIT 20;

-- Q13 Products | How concentrated is feedback across products?
-- Bucket product-level counts in a grouped subquery.
-- Singleton products limit ranking coverage.
-- Collected reviews only. No marketplace or causal inference.
SELECT CASE WHEN n=1 THEN 'single' WHEN n<20 THEN '2-19' ELSE '20+' END volume,count(*) products,sum(n) reviews FROM (SELECT platform,product,count(*) n FROM public.rn_sample GROUP BY 1,2) g GROUP BY 1 ORDER BY 1;

-- Q14 Products | Which high-volume products show polarized ratings?
-- Require extremes at both ends and calculate standard deviation.
-- High dispersion merits segment review.
-- Collected reviews only. No marketplace or causal inference.
SELECT platform,product,count(*) reviews,round(stddev_samp(rating),3) spread FROM public.rn_sample GROUP BY 1,2 HAVING count(*)>=20 AND min(rating)=1 AND max(rating)=5 ORDER BY spread DESC,1,2 LIMIT 20;

-- Q15 Brands | Which named brands lead by average rating?
-- RANK brands with at least 50 observations.
-- Tied scores share a rank.
-- Collected reviews only. Missing spellings excluded.
SELECT brand,count(*) reviews,round(avg(rating),3) score,rank() over(order by avg(rating) DESC) pos FROM public.rn_sample WHERE brand IS NOT NULL GROUP BY 1 HAVING count(*)>=50 ORDER BY pos,brand LIMIT 25;

-- Q16 Brands | Which brands carry the largest low-rating burden?
-- Rank by absolute negative volume among eligible names.
-- High volumes may reflect scale as well as risk.
-- Collected reviews only. Missing spellings excluded.
SELECT brand,count(*) reviews,count(*) FILTER(WHERE rating<=2) low_scores FROM public.rn_sample WHERE brand IS NOT NULL GROUP BY 1 HAVING count(*)>=50 ORDER BY low_scores DESC,brand LIMIT 20;

-- Q17 Brands | How many named brands appear on both platforms?
-- Require two observed platforms per exact spelling.
-- Overlap is a discovery aid, never product matching.
-- Collected reviews only. Missing spellings excluded.
SELECT count(*) shared_spellings FROM (SELECT brand FROM public.rn_sample WHERE brand IS NOT NULL GROUP BY brand HAVING count(distinct platform)=2) g;

-- Q18 Brands | Which brands cover the broadest category mix?
-- Count distinct mapped categories at minimum volume.
-- Broad coverage suggests more heterogeneous review mixes.
-- Collected reviews only. Missing spellings excluded.
SELECT brand,count(distinct category) categories,count(*) reviews FROM public.rn_sample WHERE brand IS NOT NULL GROUP BY brand HAVING count(*)>=50 ORDER BY categories DESC,reviews DESC,brand LIMIT 20;

-- Q19 Categories | Which categories dominate sample volume?
-- DENSE_RANK by group volume.
-- Ties keep contiguous ranks.
-- Collected reviews only. No marketplace or causal inference.
SELECT category,count(*) reviews,dense_rank() over(order by count(*) DESC) pos FROM public.rn_sample GROUP BY 1 ORDER BY pos,1;

-- Q20 Categories | How does category satisfaction vary?
-- Aggregate mean and top-two ratings by category.
-- Compare performance alongside review counts.
-- Collected reviews only. No marketplace or causal inference.
SELECT category,count(*) reviews,round(avg(rating),3) mean_rating,round(100*avg((rating>=4)::int),2) satisfied_pct FROM public.rn_sample GROUP BY 1 ORDER BY satisfied_pct DESC,1;

-- Q21 Categories | Which product groups trail their category benchmark?
-- Use a correlated category average against each qualifying product.
-- Explore negative gaps against category peers.
-- Collected reviews only. No marketplace or causal inference.
WITH g AS (SELECT platform,product,category,avg(rating) score FROM public.rn_sample GROUP BY 1,2,3 HAVING count(*)>=20), b AS MATERIALIZED (SELECT category,avg(rating) score FROM public.rn_sample GROUP BY 1) SELECT platform,product,category,round(score-(SELECT b.score FROM b WHERE b.category=g.category),3) gap FROM g ORDER BY gap,1,2 LIMIT 20;

-- Q22 Categories | Where are unclassified reviews concentrated?
-- Filter the explicit fallback group.
-- Target future taxonomy cleanup.
-- Collected reviews only. No marketplace or causal inference.
SELECT platform,count(*) unclassified,count(distinct product) products FROM public.rn_sample WHERE category='Unclassified' GROUP BY 1 ORDER BY 1;

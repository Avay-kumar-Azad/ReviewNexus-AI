-- Q23 Satisfaction | How many reviews fall into each proxy class?
-- Group accepted reviews by proxy and use the sample total.
-- Quantify class imbalance for model evaluation.
-- Collected reviews only. No marketplace or causal inference.
SELECT sentiment,count(*) reviews,round(100*count(*)/sum(count(*)) over(),4) share_pct FROM public.rn_sample GROUP BY 1 ORDER BY reviews DESC;

-- Q24 Satisfaction | How do one through five stars distribute?
-- Compute star frequencies and cumulative share.
-- Read cumulative low-score exposure at two stars.
-- Collected reviews only. No marketplace or causal inference.
SELECT rating,count(*) reviews,round(100*sum(count(*)) over(order by rating)/sum(count(*)) over(),2) cumulative_pct FROM public.rn_sample GROUP BY rating ORDER BY rating;

-- Q25 Satisfaction | How does rating mix differ by platform?
-- Window totals within each platform.
-- Compare each platform against its own denominator.
-- Collected reviews only. No marketplace or causal inference.
SELECT platform,rating,count(*) reviews,round(100*count(*)/sum(count(*)) over(partition by platform),2) share_pct FROM public.rn_sample GROUP BY 1,2 ORDER BY 1,2;

-- Q26 Satisfaction | How does proxy sentiment differ by platform?
-- Cross-tabulate platforms and proxies.
-- Use negative shares to size investigation queues.
-- Collected reviews only. No marketplace or causal inference.
SELECT platform,sentiment,count(*) reviews,round(100*count(*)/sum(count(*)) over(partition by platform),2) pct FROM public.rn_sample GROUP BY 1,2 ORDER BY 1,2;

-- Q27 Satisfaction | How does top-box scoring differ from top-two satisfaction?
-- Compare five-star and four-or-five-star shares.
-- The difference measures reliance on four-star reviews.
-- Collected reviews only. No marketplace or causal inference.
SELECT platform,round(100*avg((rating=5)::int),2) top_pct,round(100*avg((rating>=4)::int),2) satisfied_pct FROM public.rn_sample GROUP BY 1 ORDER BY 1;

-- Q28 Satisfaction | Which categories have the largest neutral segments?
-- Filter counts for three-star ratings.
-- Explore ambiguous feedback where neutral samples are largest.
-- Collected reviews only. No marketplace or causal inference.
SELECT category,count(*) FILTER(WHERE rating=3) neutral,round(100*avg((rating=3)::int),2) neutral_pct FROM public.rn_sample GROUP BY 1 ORDER BY neutral DESC,1;

-- Q29 Time | How does dated feedback evolve monthly?
-- Truncate available dates to months.
-- Use observed months as sample history.
-- Collected reviews only. Flipkart dates unavailable. Gaps between observed months may vary.
SELECT date_trunc('month',review_date)::date month_start,count(*) reviews,round(avg(rating),3) mean_rating FROM public.rn_sample WHERE review_date IS NOT NULL GROUP BY 1 ORDER BY 1;

-- Q30 Time | Which observed months had the largest volume increases?
-- LAG the previous observed month.
-- Identify abrupt changes and check sampling coverage.
-- Collected reviews only. Flipkart dates unavailable. Gaps between observed months may vary.
WITH m AS (SELECT date_trunc('month',review_date)::date m,count(*) n FROM public.rn_sample WHERE review_date IS NOT NULL GROUP BY 1) SELECT m,n,n-lag(n) over(order by m) change FROM m ORDER BY change DESC NULLS LAST,m LIMIT 12;

-- Q31 Time | Which observed months precede falling satisfaction?
-- Compare current and next observed month with LEAD.
-- Locate early declines without forecasting.
-- Collected reviews only. Flipkart dates unavailable. Gaps between observed months may vary.
WITH m AS (SELECT date_trunc('month',review_date)::date m,100*avg((rating>=4)::int) pct FROM public.rn_sample WHERE review_date IS NOT NULL GROUP BY 1) SELECT m,round(pct,2) pct,round(lead(pct) over(order by m)-pct,2) next_change FROM m ORDER BY next_change NULLS LAST,m LIMIT 12;

-- Q32 Time | What is cumulative dated review coverage?
-- Compute a running monthly sum.
-- Quantify how much of the dated sample had accumulated.
-- Collected reviews only. Flipkart dates unavailable. Gaps between observed months may vary.
SELECT date_trunc('month',review_date)::date m,count(*) n,sum(count(*)) over(order by date_trunc('month',review_date)::date) cumulative FROM public.rn_sample WHERE review_date IS NOT NULL GROUP BY 1 ORDER BY 1;

-- Q33 Time | How does the three-observed-month rating trend move?
-- Average monthly means over the current and two preceding rows.
-- Smooth noisy months with equal month weights.
-- Collected reviews only. Flipkart dates unavailable. Gaps between observed months may vary.
WITH m AS (SELECT date_trunc('month',review_date)::date m,avg(rating) score FROM public.rn_sample WHERE review_date IS NOT NULL GROUP BY 1) SELECT m,round(avg(score) over(order by m rows between 2 preceding and current row),3) rolling_mean FROM m ORDER BY m;

-- Q34 Feedback | How long is feedback on each platform?
-- Compare mean and median Unicode character counts.
-- Length differences may affect text classifiers.
-- Collected reviews only. No marketplace or causal inference.
SELECT platform,round(avg(chars),1) mean_chars,percentile_disc(0.5) within group(order by chars) median_chars FROM public.rn_sample GROUP BY 1 ORDER BY 1;

-- Q35 Feedback | Do length bands have different ratings?
-- Partition by length with CASE.
-- Short feedback can have limited context.
-- Collected reviews only. No marketplace or causal inference.
SELECT CASE WHEN chars<20 THEN 'short' WHEN chars<150 THEN 'medium' ELSE 'long' END band,count(*) reviews,round(avg(rating),3) score FROM public.rn_sample GROUP BY 1 ORDER BY 1;

-- Q36 Feedback | How common are repeat identified reviewers?
-- Count reviews per known platform-scoped customer before summarizing.
-- Never infer identities for anonymous records.
-- Collected reviews only. No marketplace or causal inference.
WITH u AS (SELECT platform_id,source_customer_id,count(*) n FROM public.reviews WHERE source_customer_id IS NOT NULL GROUP BY 1,2) SELECT count(*) customers,count(*) FILTER(WHERE n>1) repeated,sum(n) identified_reviews FROM u;

-- Q37 Feedback | Which sentiments receive the most helpful votes per measured review?
-- Omit unavailable vote counts.
-- Compare engagement only where measured.
-- Collected reviews only. No marketplace or causal inference.
SELECT sentiment,count(*) measured,round(avg(helpful_votes),3) mean_votes FROM public.rn_sample WHERE helpful_votes IS NOT NULL GROUP BY 1 ORDER BY mean_votes DESC;

-- Q38 Feedback | How much product feedback has only a short text signal?
-- Count reviews under twenty characters by rating.
-- Assess limited-context exposure before modeling.
-- Collected reviews only. No marketplace or causal inference.
SELECT rating,count(*) FILTER(WHERE chars<20) short_reviews,round(100*avg((chars<20)::int),2) pct FROM public.rn_sample GROUP BY 1 ORDER BY 1;

-- Q39 Risk | Where is negative volume above the overall rate?
-- Compare eligible category rates to a scalar aggregate.
-- Flag higher-than-sample negative exposure.
-- Collected reviews only. No marketplace or causal inference.
SELECT category,count(*) reviews,round(100*avg((rating<=2)::int),2) negative_pct FROM public.rn_sample GROUP BY 1 HAVING count(*)>=30 AND avg((rating<=2)::int)>(SELECT avg((rating<=2)::int) FROM public.rn_sample) ORDER BY negative_pct DESC;

-- Q40 Risk | How does missing brand status relate to satisfaction?
-- Group by the null indicator.
-- Check coverage bias before brand ranking.
-- Collected reviews only. No marketplace or causal inference.
SELECT brand IS NULL missing_brand,count(*) reviews,round(100*avg((rating>=4)::int),2) satisfied_pct FROM public.rn_sample GROUP BY 1 ORDER BY 1;

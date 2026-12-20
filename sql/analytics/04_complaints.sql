-- Q41 Complaints | How common are detected complaints?
-- Count affected reviews separately from summed associations.
-- Estimate the size of the review queue.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
SELECT count(*) reviews,count(*) FILTER(WHERE hits>0) affected,sum(hits) associations,round(100*avg((hits>0)::int),3) complaint_pct FROM public.rn_sample;

-- Q42 Complaints | Which issues dominate associations?
-- Count unique review and issue pairs by taxonomy.
-- Prioritize investigation by frequency.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
SELECT issue,count(*) associations,round(100*count(*)/sum(count(*)) over(),2) share_pct FROM public.rn_complaints GROUP BY issue ORDER BY associations DESC,issue;

-- Q43 Complaints | What is the cumulative complaint burden?
-- Run a cumulative percentage over descending issue counts.
-- Locate the issues accounting for most associations.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
WITH g AS (SELECT issue,count(*) n FROM public.rn_complaints GROUP BY issue) SELECT issue,n,round(100*sum(n) over(order by n DESC,issue)/sum(n) over(),2) cumulative_pct FROM g ORDER BY n DESC,issue;

-- Q44 Complaints | How do complaint rates compare by platform?
-- Aggregate a binary indicator and total issue counts separately.
-- Assess detected burden against platform sample size.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
SELECT platform,count(*) reviews,count(*) FILTER(WHERE hits>0) affected,sum(hits) associations,round(100*avg((hits>0)::int),3) complaint_pct FROM public.rn_sample GROUP BY 1 ORDER BY 1;

-- Q45 Complaints | Which categories show high complaint rates?
-- Use unique affected reviews per category.
-- Compare within-category rates rather than raw totals alone.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
SELECT category,count(*) reviews,count(*) FILTER(WHERE hits>0) affected,sum(hits) associations,round(100*avg((hits>0)::int),3) complaint_pct FROM public.rn_sample GROUP BY 1 ORDER BY complaint_pct DESC,1;

-- Q46 Complaints | Which issue and product category pairs co-occur?
-- Count associations for a heatmap.
-- Use high-volume cells for targeted review.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
SELECT category,issue,count(*) associations FROM public.rn_complaints GROUP BY 1,2 ORDER BY associations DESC,1,2;

-- Q47 Complaints | Which products require attention?
-- Rank products with 20 or more reviews by affected fraction.
-- Screen product keys for follow-up.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
SELECT platform,product,count(*) reviews,count(*) FILTER(WHERE hits>0) affected,round(100*avg((hits>0)::int),2) complaint_pct FROM public.rn_sample GROUP BY 1,2 HAVING count(*)>=20 ORDER BY complaint_pct DESC,reviews DESC,1,2;

-- Q48 Time | How do detected complaint rates change over time?
-- Calculate monthly fractions over dated records only.
-- Look for shifts in dated sample composition.
-- Collected reviews only. Flipkart dates unavailable. Gaps between observed months may vary.
SELECT date_trunc('month',review_date)::date month_start,count(*) reviews,count(*) FILTER(WHERE hits>0) affected,round(100*avg((hits>0)::int),2) complaint_pct FROM public.rn_sample WHERE review_date IS NOT NULL GROUP BY 1 ORDER BY 1;

-- Q49 Complaints | How frequently do issues overlap?
-- Bucket reviews by distinct detected labels.
-- Measure multi-issue complexity.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
SELECT hits,count(*) reviews FROM public.rn_sample GROUP BY hits ORDER BY hits;

-- Q50 Complaints | Which issue pairs recur together?
-- Self-join through the review ID with ordered label pairs.
-- Identify issues that may merit joint investigation.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
SELECT a.issue first_issue,b.issue second_issue,count(*) shared_reviews FROM public.rn_complaints a JOIN public.rn_complaints b ON a.review_id=b.review_id AND a.issue<b.issue GROUP BY 1,2 ORDER BY shared_reviews DESC,1,2;

-- Q51 Opportunity | Which issue should each category investigate first?
-- Rank association volumes within product categories.
-- Select one leading issue per group with deterministic ties.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
WITH t AS (SELECT category,issue,count(*) n,row_number() over(partition by category order by count(*) DESC,issue) pos FROM public.rn_complaints GROUP BY 1,2) SELECT category,issue,n FROM t WHERE pos=1 ORDER BY n DESC,category;

-- Q52 Risk | How often do high ratings still mention problems?
-- Group complaint flags by proxy sentiment.
-- Inspect exceptions to rating-based triage.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
SELECT sentiment,count(*) reviews,count(*) FILTER(WHERE hits>0) affected,round(100*avg((hits>0)::int),3) complaint_pct FROM public.rn_sample GROUP BY 1 ORDER BY 1;

-- Q53 Risk | Which brands have elevated detection rates?
-- Require 50 named reviews and rank by complaint share.
-- Investigate the highest rates alongside sample sizes.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
SELECT brand,count(*) reviews,round(100*avg((hits>0)::int),2) complaint_pct FROM public.rn_sample WHERE brand IS NOT NULL GROUP BY 1 HAVING count(*)>=50 ORDER BY complaint_pct DESC,brand LIMIT 20;

-- Q54 Opportunity | Which well-reviewed products combine volume and few complaints?
-- Require at least 20 reviews and a mean of four or higher.
-- Find potential benchmarks for product feedback.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
SELECT platform,product,count(*) reviews,round(avg(rating),2) score,round(100*avg((hits>0)::int),2) complaint_pct FROM public.rn_sample GROUP BY 1,2 HAVING count(*)>=20 AND avg(rating)>=4 ORDER BY complaint_pct,reviews DESC,1,2 LIMIT 20;

-- Q55 Feedback | How does model agreement vary by proxy class?
-- Join predicted results to the original rating proxy by review.
-- Inspect class discrepancies across the full scored sample, never infer held-out performance here.
-- Collected reviews only. Automated labels are heuristic or proxy-based.
SELECT model_version,r.sentiment,p.predicted_sentiment,count(*) reviews FROM public.reviews r INNER JOIN public.sentiment_results p USING(review_id) GROUP BY 1,2,3 ORDER BY 1,2,3;

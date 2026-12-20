-- Q01 Executive | How many accepted reviews, products and named brands are represented?
-- Count platform-scoped product pairs and distinct non-null spellings.
-- Use the counts as denominators for coverage, not inventory estimates.
-- Collected reviews only. No marketplace or causal inference.
SELECT count(*) reviews,count(distinct (platform,product)) products,count(distinct brand) brands,round(avg(rating),4) mean_rating,round(100*avg((rating>=4)::int),4) satisfied_pct FROM public.rn_sample;

-- Q02 Executive | How complete are the optional fields?
-- Count non-null values and available pseudo-identities.
-- Gaps limit segmentation by brand, time and customer.
-- Collected reviews only. No marketplace or causal inference.
SELECT platform,count(*) reviews,count(brand) branded,count(review_date) dated,count(*) FILTER(WHERE known_customer) identified,count(verified_purchase) verification_known FROM public.rn_sample GROUP BY platform ORDER BY platform;

-- Q03 Executive | How large is each platform sample?
-- Divide group counts by a window total.
-- Weight pooled measures by observed review volumes.
-- Collected reviews only. No marketplace or causal inference.
SELECT platform,count(*) reviews,round(100*count(*)/sum(count(*)) over(),2) share_pct FROM public.rn_sample GROUP BY platform ORDER BY reviews DESC;

-- Q04 Amazon | How do verified and other Amazon purchases differ?
-- Separate nullable purchase flags before aggregation.
-- Compare rating patterns without attributing causation to verification.
-- Collected reviews only. No marketplace or causal inference.
SELECT verified_purchase,count(*) reviews,round(avg(rating),3) mean_rating FROM public.rn_sample WHERE platform='Amazon' GROUP BY 1 ORDER BY 1;

-- Q05 Amazon | Which Amazon categories attract helpful votes?
-- Group by category and average available votes.
-- Identify feedback attracting reader engagement.
-- Collected reviews only. No marketplace or causal inference.
SELECT category,count(helpful_votes) measured,sum(helpful_votes) votes,round(avg(helpful_votes),3) mean_votes FROM public.rn_sample WHERE platform='Amazon' GROUP BY category ORDER BY votes DESC NULLS LAST;

-- Q06 Flipkart | Which categories lead Flipkart satisfaction?
-- Apply a minimum of 30 observations per category.
-- Use higher-volume categories to prioritize follow-up.
-- Collected reviews only. No marketplace or causal inference.
SELECT category,count(*) reviews,round(100*avg((rating>=4)::int),2) satisfied_pct FROM public.rn_sample WHERE platform='Flipkart' GROUP BY category HAVING count(*)>=30 ORDER BY satisfied_pct DESC,category;

-- Q07 Flipkart | Which Flipkart categories have the most low ratings?
-- Filter scores before counting.
-- Prioritize high-volume low-score segments.
-- Collected reviews only. No marketplace or causal inference.
SELECT category,count(*) low_scores FROM public.rn_sample WHERE platform='Flipkart' AND rating<=2 GROUP BY category ORDER BY low_scores DESC,category;

-- Q08 Comparison | How do volume, rating and satisfaction compare?
-- Aggregate review-weighted platform KPIs.
-- Compare within the collected sample only.
-- Collected reviews only. No marketplace or causal inference.
SELECT platform,count(*) reviews,count(distinct product) products,count(distinct brand) brands,round(avg(rating),4) mean_rating,round(100*avg((rating>=4)::int),4) satisfied_pct FROM public.rn_sample GROUP BY 1 ORDER BY 1;

-- Q09 Comparison | How does satisfaction differ within shared categories?
-- Pivot platforms with filtered averages and require 30 per side.
-- Large differences suggest inspecting category mix.
-- Collected reviews only. No marketplace or causal inference.
SELECT category,round(100*avg((rating>=4)::int) FILTER(WHERE platform='Amazon'),2) amazon_pct,round(100*avg((rating>=4)::int) FILTER(WHERE platform='Flipkart'),2) flipkart_pct FROM public.rn_sample GROUP BY 1 HAVING min(platform)<>max(platform) AND count(*) FILTER(WHERE platform='Amazon')>=30 AND count(*) FILTER(WHERE platform='Flipkart')>=30 ORDER BY 1;

-- Q10 Comparison | What share of each platform lacks brand metadata?
-- Use conditional sums divided by platform volume.
-- Brand analysis has uneven coverage.
-- Collected reviews only. No marketplace or causal inference.
SELECT platform,sum(CASE WHEN brand IS NULL THEN 1 ELSE 0 END) missing,round(100*avg((brand IS NULL)::int),2) missing_pct FROM public.rn_sample GROUP BY 1 ORDER BY 1;

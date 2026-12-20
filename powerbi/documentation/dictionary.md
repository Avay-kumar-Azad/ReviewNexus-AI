# Import data dictionary

> **Research reference only.** These procedures describe the separate research environment. Private inputs, live services and historical validation outputs are absent. Use the [standalone demo](../../README.md) in this release. Do not run setup, loading, account or publishing workflows against an existing installation.
The SQL files support read-only reconciliation. Desktop imports use connector navigation. Null dates and missing brands are retained.

## Reviews
One accepted review with its latest Phase 1 prediction.

review_key (string), product_key (string), platform (string), category (string), brand_key (int64), observed (dateTime), rating (int64), proxy (string), prediction (string)

## Products
Platform-specific product, including a case-safe code.

product_key (string), product_label (string)

## Platforms
One marketplace.

platform (string)

## Categories
Normalized product category.

category (string)

## Brands
Known brand, keyed by database identity.

brand_key (int64), brand_label (string)

## Calendar
Continuous daily calendar covering whole observed years.

day (dateTime), period (string), yr (int64)

## Issues
One heuristic topic.

issue (string)

## Associations
One review and issue pair.

review_key (string), issue (string)

## Threshold
Disconnected product volume choice.

minimum (int64)

## Evaluation
Disconnected held-out metrics frozen from the local model report.

accuracy (double), macro_f1 (double), neutral_f1 (double), baseline (double)

## Briefs
Six approved aggregate snapshots are embedded locally. Without the approved artifact the partition remains empty. Account history is excluded.

approved (dateTime), topic (string), summary (string), findings (string), risks (string), opportunities (string), recommendations (string), evidence (string), scope (string), generator (string)

## Active filters
One side to many only. No issue filter flows back into reviews. The rate denominator is eligible reviews in the product, date and marketplace context. Unknown dates have no monthly allocation.

- Platforms.platform → Reviews.platform
- Categories.category → Reviews.category
- Brands.brand_key → Reviews.brand_key
- Calendar.day → Reviews.observed
- Products.product_key → Reviews.product_key
- Reviews.review_key → Associations.review_key
- Issues.issue → Associations.issue

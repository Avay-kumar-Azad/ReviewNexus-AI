# Day 5 accepted review dictionary

For verified Day 6 types, keys and constraints see the [database dictionary](database/dictionary.md)
and [source mapping](database/dictionary.md). PostgreSQL uses exact numeric
columns with explicit scale and range checks to prevent implicit rounding.

Ordered UTF-8 CSV with BOM. The only missing token is literal `\N`. Preserve leading zeros and literal NA or NULL strings.

| Field | Proposed PostgreSQL type | Nullable | Meaning |
|---|---|---|---|
| review_id | VARCHAR(64) | False | Unique review key |
| platform | VARCHAR(16) | False | Amazon or Flipkart |
| product_id | VARCHAR(64) | False | Amazon parent ASIN or Flipkart FKP_ plus 24 uppercase hex digits from normalized name |
| product_asin | VARCHAR(10) | True | Amazon item ASIN, required on Amazon only |
| product_name | TEXT | False | Cleaned product title |
| brand | VARCHAR(256) | True | Normalized brand when available |
| category | VARCHAR(128) | False | Mapped category including Unclassified |
| source_category | VARCHAR(256) | True | Source taxonomy |
| customer_id | VARCHAR(128) | True | Private source identifier |
| review_title | TEXT | True | Private review headline |
| review_text | TEXT | False | Private cleaned feedback |
| rating | SMALLINT | False | Integer from 1 through 5 |
| review_date | DATE | True | ISO calendar date |
| review_timestamp | BIGINT | True | UTC Unix milliseconds |
| helpful_votes | INTEGER | True | Nonnegative helpful vote count |
| verified_purchase | BOOLEAN | True | Purchase verification flag |
| product_price | NUMERIC(30,18) | True | Nonnegative source amount, currency unverified |
| store | VARCHAR(256) | True | Store name |
| product_average_rating | NUMERIC(30,18) | True | Source product average from 1 through 5 |
| product_rating_count | BIGINT | True | Nonnegative source product rating count |
| product_categories | TEXT | True | Product taxonomy |
| metadata_matched | BOOLEAN | True | Source metadata match flag |
| sentiment | VARCHAR(16) | False | Positive for 4 and 5, Neutral for 3, Negative for 1 and 2 |
| sentiment_label_source | VARCHAR(32) | False | rating_based |

Use platform and product_id together. Name-derived IDs may conflate products. Unknown brands do not count as conflicting names. Missing fields include structural Flipkart gaps. Missing booleans differ from false.

Rating proxies lack independent ground-truth annotation. Preserve original Flipkart labels in their sidecar and comparison audit. Keep future predictions separate.

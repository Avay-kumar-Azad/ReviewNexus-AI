# PostgreSQL 18 data dictionary

Day 6 public schema. All timestamps with time zone represent instants. A dash means no default. Identity columns use GENERATED ALWAYS. Constraint expressions below use PostgreSQL catalog notation.

## ai_insights

| Column | Type | Nullable | Default | Meaning |
|---|---|---|---|---|
| `insight_id` | bigint | No | Identity | Generated insight key |
| `user_id` | bigint | Yes | - | Application account, distinct from a source customer |
| `insight_type` | text | No | - | Future summary classification |
| `summary` | text | No | - | Generated aggregate narrative, private |
| `filter_scope` | jsonb | No | '{}'::jsonb | Allowlisted aggregate filter object |
| `model_name` | text | No | - | Model identifier |
| `model_version` | text | Yes | - | Model release identifier |
| `generated_at` | timestamp with time zone | No | CURRENT_TIMESTAMP | Time of generation |

- `CHECK ((btrim(insight_type) <> ''::text))`
- `CHECK ((btrim(model_name) <> ''::text))`
- `CHECK ((btrim(summary) <> ''::text))`
- `CHECK ((jsonb_typeof(filter_scope) = 'object'::text))`
- `FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL`
- `PRIMARY KEY (insight_id)`

## analysis_history

| Column | Type | Nullable | Default | Meaning |
|---|---|---|---|---|
| `activity_id` | bigint | No | Identity | Generated event key |
| `user_id` | bigint | No | - | Application account, distinct from a source customer |
| `activity_type` | text | No | - | Action classification |
| `page_scope` | text | No | - | Application page or analysis scope |
| `activity_metadata` | jsonb | No | '{}'::jsonb | Allowlisted contextual attributes |
| `occurred_at` | timestamp with time zone | No | CURRENT_TIMESTAMP | Activity time |

- `CHECK ((btrim(activity_type) <> ''::text))`
- `CHECK ((btrim(page_scope) <> ''::text))`
- `CHECK ((jsonb_typeof(activity_metadata) = 'object'::text))`
- `FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE RESTRICT`
- `PRIMARY KEY (activity_id)`

## brands

| Column | Type | Nullable | Default | Meaning |
|---|---|---|---|---|
| `brand_id` | bigint | No | Identity | Canonical brand key |
| `brand_name` | character varying(256) | No | - | Exact spelling under C collation |

- `CHECK ((btrim((brand_name)::text) <> ''::text))`
- `PRIMARY KEY (brand_id)`
- `UNIQUE (brand_name)`

## categories

| Column | Type | Nullable | Default | Meaning |
|---|---|---|---|---|
| `category_id` | smallint | No | Identity | Category key |
| `category_name` | character varying(128) | No | - | One of the nine normalized categories |

- `CHECK ((btrim((category_name)::text) <> ''::text))`
- `PRIMARY KEY (category_id)`
- `UNIQUE (category_name)`

## complaint_categories

| Column | Type | Nullable | Default | Meaning |
|---|---|---|---|---|
| `complaint_category_id` | smallint | No | Identity | Complaint taxonomy key |
| `complaint_name` | character varying(128) | No | - | Unique complaint classification |

- `CHECK ((btrim((complaint_name)::text) <> ''::text))`
- `PRIMARY KEY (complaint_category_id)`
- `UNIQUE (complaint_name)`

## customers

| Column | Type | Nullable | Default | Meaning |
|---|---|---|---|---|
| `platform_id` | smallint | No | - | Platform key, also scopes product and customer IDs |
| `source_customer_id` | character varying(128) | No | - | Pseudonymous source identity when supplied |

- `CHECK ((btrim((source_customer_id)::text) <> ''::text))`
- `FOREIGN KEY (platform_id) REFERENCES platforms(platform_id) ON DELETE RESTRICT`
- `PRIMARY KEY (platform_id, source_customer_id)`

## platforms

| Column | Type | Nullable | Default | Meaning |
|---|---|---|---|---|
| `platform_id` | smallint | No | Identity | Platform key, also scopes product and customer IDs |
| `platform_name` | character varying(16) | No | - | Amazon or Flipkart |

- `CHECK (((platform_name)::text = ANY ((ARRAY['Amazon'::character varying, 'Flipkart'::character varying])::text[])))`
- `PRIMARY KEY (platform_id)`
- `UNIQUE (platform_name)`

## products

| Column | Type | Nullable | Default | Meaning |
|---|---|---|---|---|
| `platform_id` | smallint | No | - | Platform key, also scopes product and customer IDs |
| `source_product_id` | character varying(64) | No | - | Parent ASIN or derived Flipkart product key |
| `product_name` | text | No | - | Source product title |
| `category_id` | smallint | No | - | Category key |
| `brand_id` | bigint | Yes | - | Canonical brand key |
| `source_category` | character varying(256) | Yes | - | Source taxonomy label |
| `store` | character varying(256) | Yes | - | Source merchant or store |
| `product_average_rating` | numeric | Yes | - | Product snapshot average from 1 through 5 |
| `product_rating_count` | bigint | Yes | - | Nonnegative rating count at collection |
| `product_categories` | text | Yes | - | Opaque taxonomy snapshot |
| `metadata_matched` | boolean | Yes | - | Whether source metadata matched |

- `CHECK ((((product_average_rating >= (1)::numeric) AND (product_average_rating <= (5)::numeric)) AND (scale(product_average_rating) <= 18)))`
- `CHECK ((btrim((source_product_id)::text) <> ''::text))`
- `CHECK ((btrim(product_name) <> ''::text))`
- `CHECK ((product_rating_count >= 0))`
- `FOREIGN KEY (brand_id) REFERENCES brands(brand_id) ON DELETE RESTRICT`
- `FOREIGN KEY (category_id) REFERENCES categories(category_id) ON DELETE RESTRICT`
- `FOREIGN KEY (platform_id) REFERENCES platforms(platform_id) ON DELETE RESTRICT`
- `PRIMARY KEY (platform_id, source_product_id)`

## review_complaints

| Column | Type | Nullable | Default | Meaning |
|---|---|---|---|---|
| `review_id` | character varying(64) | No | - | Stable original review identifier |
| `complaint_category_id` | smallint | No | - | Complaint taxonomy key |
| `detection_method` | text | No | - | Future complaint detection technique |
| `confidence` | numeric | Yes | - | Optional score from 0 through 1 |
| `detected_at` | timestamp with time zone | No | CURRENT_TIMESTAMP | Detection time |

- `CHECK (((confidence >= (0)::numeric) AND (confidence <= (1)::numeric)))`
- `CHECK ((btrim(detection_method) <> ''::text))`
- `FOREIGN KEY (complaint_category_id) REFERENCES complaint_categories(complaint_category_id) ON DELETE RESTRICT`
- `FOREIGN KEY (review_id) REFERENCES reviews(review_id) ON DELETE RESTRICT`
- `PRIMARY KEY (review_id, complaint_category_id)`

## reviews

| Column | Type | Nullable | Default | Meaning |
|---|---|---|---|---|
| `review_id` | character varying(64) | No | - | Stable original review identifier |
| `platform_id` | smallint | No | - | Platform key, also scopes product and customer IDs |
| `source_product_id` | character varying(64) | No | - | Parent ASIN or derived Flipkart product key |
| `source_customer_id` | character varying(128) | Yes | - | Pseudonymous source identity when supplied |
| `product_asin` | character varying(10) | Yes | - | Amazon item ASIN for this observation |
| `review_title` | text | Yes | - | Private headline |
| `review_text` | text | No | - | Private cleaned review body |
| `rating` | smallint | No | - | Integer score from 1 through 5 |
| `review_date` | date | Yes | - | Optional source calendar day |
| `review_timestamp` | bigint | Yes | - | Optional UTC Unix milliseconds |
| `helpful_votes` | integer | Yes | - | Nonnegative count, missing differs from zero |
| `verified_purchase` | boolean | Yes | - | Optional source verification flag |
| `observed_price` | numeric | Yes | - | Nonnegative observed amount, currency unverified |
| `sentiment` | character varying(16) | No | - | Rating proxy constrained to the corresponding score |
| `sentiment_label_source` | character varying(32) | No | 'rating_based'::character varying | Only rating_based |

- `CHECK (((observed_price >= (0)::numeric) AND (observed_price < ('1000000000000'::bigint)::numeric) AND (scale(observed_price) <= 18)))`
- `CHECK (((product_asin)::text ~ '^[A-Z0-9]{10}$'::text))`
- `CHECK (((rating >= 1) AND (rating <= 5)))`
- `CHECK (((sentiment)::text = CASE WHEN (rating >= 4) THEN 'Positive'::text WHEN (rating = 3) THEN 'Neutral'::text ELSE 'Negative'::text END))`
- `CHECK (((sentiment)::text = ANY ((ARRAY['Positive'::character varying, 'Neutral'::character varying, 'Negative'::character varying])::text[])))`
- `CHECK (((sentiment_label_source)::text = 'rating_based'::text))`
- `CHECK ((btrim((review_id)::text) <> ''::text))`
- `CHECK ((btrim(review_text) <> ''::text))`
- `CHECK ((helpful_votes >= 0))`
- `CHECK ((review_timestamp >= 0))`
- `CHECK (isfinite(review_date))`
- `FOREIGN KEY (platform_id, source_customer_id) REFERENCES customers(platform_id, source_customer_id) ON DELETE RESTRICT`
- `FOREIGN KEY (platform_id, source_product_id) REFERENCES products(platform_id, source_product_id) ON DELETE RESTRICT`
- `PRIMARY KEY (review_id)`

## sentiment_results

| Column | Type | Nullable | Default | Meaning |
|---|---|---|---|---|
| `result_id` | bigint | No | Identity | Generated prediction key |
| `review_id` | character varying(64) | No | - | Stable original review identifier |
| `model_name` | text | No | - | Model identifier |
| `model_version` | text | No | - | Model release identifier |
| `predicted_sentiment` | character varying(16) | No | - | Future model label independent of rating proxy |
| `confidence` | numeric | Yes | - | Optional score from 0 through 1 |
| `predicted_at` | timestamp with time zone | No | CURRENT_TIMESTAMP | Prediction run time |

- `CHECK (((confidence >= (0)::numeric) AND (confidence <= (1)::numeric)))`
- `CHECK (((predicted_sentiment)::text = ANY ((ARRAY['Positive'::character varying, 'Neutral'::character varying, 'Negative'::character varying])::text[])))`
- `CHECK ((btrim(model_name) <> ''::text))`
- `CHECK ((btrim(model_version) <> ''::text))`
- `FOREIGN KEY (review_id) REFERENCES reviews(review_id) ON DELETE RESTRICT`
- `PRIMARY KEY (result_id)`
- `UNIQUE (review_id, model_name, model_version, predicted_at)`

## users

| Column | Type | Nullable | Default | Meaning |
|---|---|---|---|---|
| `user_id` | bigint | No | Identity | Application account, distinct from a source customer |
| `email` | text | No | - | Lowercase trimmed unique login address |
| `password_hash` | text | No | - | Private Argon2id hash envelope, never plaintext |
| `display_name` | text | Yes | - | Optional profile display label |
| `account_status` | text | No | 'pending'::text | Pending, active, disabled or locked |
| `account_role` | text | No | 'viewer'::text | Viewer, analyst or admin |
| `created_at` | timestamp with time zone | No | CURRENT_TIMESTAMP | Account creation time |
| `updated_at` | timestamp with time zone | No | CURRENT_TIMESTAMP | Account update time maintained by the application |

- `CHECK (((email = lower(btrim(email))) AND (email ~ '^[^[:space:]@]+@[^[:space:]@]+$'::text)))`
- `CHECK (((password_hash ~~ '$argon2id$%'::text) AND (length(password_hash) >= 60)))`
- `CHECK ((account_role = ANY (ARRAY['viewer'::text, 'analyst'::text, 'admin'::text])))`
- `CHECK ((account_status = ANY (ARRAY['pending'::text, 'active'::text, 'disabled'::text, 'locked'::text])))`
- `CHECK ((updated_at >= created_at))`
- `PRIMARY KEY (user_id)`
- `UNIQUE (email)`

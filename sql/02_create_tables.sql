-- Fresh target only. Stop on any collision and inspect before proceeding.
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
DO $preflight$
BEGIN
    IF EXISTS (SELECT FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
               WHERE n.nspname !~ '^pg_' AND n.nspname <> 'information_schema')
       OR EXISTS (SELECT FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
                  WHERE n.nspname !~ '^pg_' AND n.nspname <> 'information_schema') THEN
        RAISE EXCEPTION 'User objects already exist. Inspect with 05 and 06. No automatic migration.';
    END IF;
END;
$preflight$;

CREATE TABLE public.users (
    user_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email text NOT NULL UNIQUE CHECK (email = lower(btrim(email)) AND email ~ '^[^[:space:]@]+@[^[:space:]@]+$'),
    password_hash text NOT NULL CHECK (password_hash LIKE '$argon2id$%' AND length(password_hash) >= 60),
    display_name text,
    account_status text NOT NULL DEFAULT 'pending' CHECK (account_status IN ('pending','active','disabled','locked')),
    account_role text NOT NULL DEFAULT 'viewer' CHECK (account_role IN ('viewer','analyst','admin')),
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP CHECK (updated_at >= created_at)
);

CREATE TABLE public.platforms (
    platform_id smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    platform_name varchar(16) NOT NULL UNIQUE CHECK (platform_name IN ('Amazon','Flipkart'))
);

CREATE TABLE public.categories (
    category_id smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    category_name varchar(128) NOT NULL UNIQUE CHECK (btrim(category_name) <> '')
);

CREATE TABLE public.brands (
    brand_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    brand_name varchar(256) COLLATE "C" NOT NULL UNIQUE CHECK (btrim(brand_name) <> '')
);

CREATE TABLE public.products (
    platform_id smallint NOT NULL REFERENCES public.platforms(platform_id) ON DELETE RESTRICT,
    source_product_id varchar(64) NOT NULL CHECK (btrim(source_product_id) <> ''),
    product_name text NOT NULL CHECK (btrim(product_name) <> ''),
    category_id smallint NOT NULL REFERENCES public.categories(category_id) ON DELETE RESTRICT,
    brand_id bigint REFERENCES public.brands(brand_id) ON DELETE RESTRICT,
    source_category varchar(256),
    store varchar(256),
    product_average_rating numeric CHECK (product_average_rating BETWEEN 1 AND 5 AND scale(product_average_rating) <= 18),
    product_rating_count bigint CHECK (product_rating_count >= 0),
    product_categories text,
    metadata_matched boolean,
    PRIMARY KEY (platform_id, source_product_id)
);

CREATE TABLE public.customers (
    platform_id smallint NOT NULL REFERENCES public.platforms(platform_id) ON DELETE RESTRICT,
    source_customer_id varchar(128) NOT NULL CHECK (btrim(source_customer_id) <> ''),
    PRIMARY KEY (platform_id, source_customer_id)
);

-- Exact numeric checks reject excess scale before any typmod rounding.
CREATE TABLE public.reviews (
    review_id varchar(64) PRIMARY KEY CHECK (btrim(review_id) <> ''),
    platform_id smallint NOT NULL,
    source_product_id varchar(64) NOT NULL,
    source_customer_id varchar(128),
    product_asin varchar(10) CHECK (product_asin ~ '^[A-Z0-9]{10}$'),
    review_title text,
    review_text text NOT NULL CHECK (btrim(review_text) <> ''),
    rating smallint NOT NULL CHECK (rating BETWEEN 1 AND 5),
    review_date date CHECK (isfinite(review_date)),
    review_timestamp bigint CHECK (review_timestamp >= 0),
    helpful_votes integer CHECK (helpful_votes >= 0),
    verified_purchase boolean,
    observed_price numeric CHECK (observed_price >= 0 AND observed_price < 1000000000000 AND scale(observed_price) <= 18),
    sentiment varchar(16) NOT NULL CHECK (sentiment IN ('Positive','Neutral','Negative')),
    sentiment_label_source varchar(32) NOT NULL DEFAULT 'rating_based' CHECK (sentiment_label_source = 'rating_based'),
    CONSTRAINT reviews_rating_label CHECK (sentiment = CASE WHEN rating >= 4 THEN 'Positive'
        WHEN rating = 3 THEN 'Neutral' ELSE 'Negative' END),
    FOREIGN KEY (platform_id, source_product_id) REFERENCES public.products(platform_id, source_product_id) ON DELETE RESTRICT,
    FOREIGN KEY (platform_id, source_customer_id) REFERENCES public.customers(platform_id, source_customer_id) ON DELETE RESTRICT
);

CREATE TABLE public.sentiment_results (
    result_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    review_id varchar(64) NOT NULL REFERENCES public.reviews(review_id) ON DELETE RESTRICT,
    model_name text NOT NULL CHECK (btrim(model_name) <> ''),
    model_version text NOT NULL CHECK (btrim(model_version) <> ''),
    predicted_sentiment varchar(16) NOT NULL CHECK (predicted_sentiment IN ('Positive','Neutral','Negative')),
    confidence numeric CHECK (confidence BETWEEN 0 AND 1),
    predicted_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (review_id, model_name, model_version, predicted_at)
);

CREATE TABLE public.complaint_categories (
    complaint_category_id smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    complaint_name varchar(128) NOT NULL UNIQUE CHECK (btrim(complaint_name) <> '')
);

CREATE TABLE public.review_complaints (
    review_id varchar(64) NOT NULL REFERENCES public.reviews(review_id) ON DELETE RESTRICT,
    complaint_category_id smallint NOT NULL REFERENCES public.complaint_categories(complaint_category_id) ON DELETE RESTRICT,
    detection_method text NOT NULL CHECK (btrim(detection_method) <> ''),
    confidence numeric CHECK (confidence BETWEEN 0 AND 1),
    detected_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (review_id, complaint_category_id)
);

CREATE TABLE public.ai_insights (
    insight_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id bigint REFERENCES public.users(user_id) ON DELETE SET NULL,
    insight_type text NOT NULL CHECK (btrim(insight_type) <> ''),
    summary text NOT NULL CHECK (btrim(summary) <> ''),
    filter_scope jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(filter_scope) = 'object'),
    model_name text NOT NULL CHECK (btrim(model_name) <> ''),
    model_version text,
    generated_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE public.analysis_history (
    activity_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES public.users(user_id) ON DELETE RESTRICT,
    activity_type text NOT NULL CHECK (btrim(activity_type) <> ''),
    page_scope text NOT NULL CHECK (btrim(page_scope) <> ''),
    activity_metadata jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(activity_metadata) = 'object'),
    occurred_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMIT;

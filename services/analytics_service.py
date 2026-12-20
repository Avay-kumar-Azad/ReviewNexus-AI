
"""
ReviewNexus AI
Reusable Analytical Metrics Service

Day 3 - Step 3.7.3
"""

import numpy as np
import pandas as pd

from services.exceptions import ValidationError


# ==========================================
# REQUIRED ANALYTICAL COLUMNS
# ==========================================

ANALYTICS_COLUMNS = [
    "platform",
    "category",
    "brand",
    "product_name",
    "review_date",
    "rating",
    "sentiment"
]

SENTIMENT_CLASSES = [
    "Positive",
    "Negative",
    "Neutral"
]


# ==========================================
# VALIDATE ANALYTICAL DATA
# ==========================================

def validate_analytics_data(data):

    if not isinstance(data, pd.DataFrame):

        raise ValidationError(
            "Analytics requires a Pandas DataFrame."
        )

    missing_columns = [
        column
        for column in ANALYTICS_COLUMNS
        if column not in data.columns
    ]

    if missing_columns:

        raise ValidationError(
            "Required analytical columns are missing."
        )

    return True


# ==========================================
# PREPARE ANALYTICAL DATA
# ==========================================

def prepare_analytics_data(data):

    validate_analytics_data(data)

    prepared = data.copy()

    prepared["rating"] = pd.to_numeric(
        prepared["rating"],
        errors="coerce"
    )

    invalid_ratings = (
        prepared["rating"].isna()
        | ~prepared["rating"].between(1, 5)
        | prepared["rating"].mod(1).ne(0)
    )

    if invalid_ratings.any():

        raise ValidationError(
            "Analytics requires valid ratings from 1 to 5."
        )

    prepared["review_date"] = pd.to_datetime(
        prepared["review_date"],
        errors="coerce",
        format="mixed",
        utc=True
    ).dt.tz_convert(None)

    if prepared["review_date"].isna().any():

        raise ValidationError(
            "Analytics requires valid review dates."
        )

    prepared["sentiment"] = (
        prepared["sentiment"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    if not prepared["sentiment"].isin(
        SENTIMENT_CLASSES
    ).all():

        raise ValidationError(
            "Unsupported sentiment values detected."
        )

    return prepared


# ==========================================
# SAFE PERCENTAGE CALCULATION
# ==========================================

def calculate_percentage(part, total):

    if total == 0:

        return 0.0

    return round(
        float(part / total * 100),
        2
    )


# ==========================================
# SAFE AVERAGE CALCULATION
# ==========================================

def calculate_average(values):

    numeric_values = pd.to_numeric(
        pd.Series(values),
        errors="coerce"
    ).dropna()

    if numeric_values.empty:

        return 0.0

    return round(
        float(np.mean(numeric_values)),
        2
    )


# ==========================================
# BUSINESS KPI METRICS
# ==========================================

def calculate_business_metrics(data):

    data = prepare_analytics_data(data)

    total_reviews = len(data)

    positive_reviews = int(
        data["sentiment"].eq("Positive").sum()
    )

    negative_reviews = int(
        data["sentiment"].eq("Negative").sum()
    )

    neutral_reviews = int(
        data["sentiment"].eq("Neutral").sum()
    )

    satisfied_reviews = int(
        data["rating"].ge(4).sum()
    )

    return {

        "total_reviews": total_reviews,

        "average_rating": calculate_average(
            data["rating"]
        ),

        "total_products": int(
            data["product_name"].nunique()
        ),

        "total_brands": int(
            data["brand"].nunique()
        ),

        "total_categories": int(
            data["category"].nunique()
        ),

        "positive_reviews": positive_reviews,

        "negative_reviews": negative_reviews,

        "neutral_reviews": neutral_reviews,

        "positive_percentage": calculate_percentage(
            positive_reviews,
            total_reviews
        ),

        "negative_percentage": calculate_percentage(
            negative_reviews,
            total_reviews
        ),

        "neutral_percentage": calculate_percentage(
            neutral_reviews,
            total_reviews
        ),

        "satisfied_reviews": satisfied_reviews,

        "customer_satisfaction": calculate_percentage(
            satisfied_reviews,
            total_reviews
        )
    }


# ==========================================
# SENTIMENT DISTRIBUTION
# ==========================================

def get_sentiment_distribution(data):

    data = prepare_analytics_data(data)

    distribution = (
        data["sentiment"]
        .value_counts()
        .reindex(
            SENTIMENT_CLASSES,
            fill_value=0
        )
        .rename_axis("Sentiment")
        .reset_index(name="Reviews")
    )

    distribution["Percentage"] = (
        distribution["Reviews"].apply(
            lambda value: calculate_percentage(
                value,
                len(data)
            )
        )
    )

    return distribution


# ==========================================
# RATING DISTRIBUTION
# ==========================================

def get_rating_distribution(data):

    data = prepare_analytics_data(data)

    distribution = (
        data["rating"]
        .value_counts()
        .reindex(
            [1, 2, 3, 4, 5],
            fill_value=0
        )
        .rename_axis("Rating")
        .reset_index(name="Reviews")
    )

    distribution["Percentage"] = (
        distribution["Reviews"].apply(
            lambda value: calculate_percentage(
                value,
                len(data)
            )
        )
    )

    return distribution


# ==========================================
# REUSABLE GROUP PERFORMANCE
# ==========================================

def get_group_performance(data, group_column):

    allowed_columns = [
        "platform",
        "category",
        "brand",
        "product_name"
    ]

    if group_column not in allowed_columns:

        raise ValidationError(
            "Unsupported analytical grouping."
        )

    data = prepare_analytics_data(data)

    data["is_positive"] = (
        data["sentiment"].eq("Positive")
    )

    data["is_negative"] = (
        data["sentiment"].eq("Negative")
    )

    data["is_neutral"] = (
        data["sentiment"].eq("Neutral")
    )

    data["is_satisfied"] = (
        data["rating"].ge(4)
    )

    performance = (

        data.groupby(
            group_column,
            dropna=False
        )

        .agg(
            total_reviews=("rating", "size"),
            average_rating=("rating", "mean"),
            positive_reviews=("is_positive", "sum"),
            negative_reviews=("is_negative", "sum"),
            neutral_reviews=("is_neutral", "sum"),
            satisfied_reviews=("is_satisfied", "sum")
        )

        .reset_index()
    )

    performance["average_rating"] = (
        performance["average_rating"].round(2)
    )

    performance["positive_percentage"] = (
        performance["positive_reviews"]
        .div(performance["total_reviews"])
        .mul(100)
        .round(2)
    )

    performance["negative_percentage"] = (
        performance["negative_reviews"]
        .div(performance["total_reviews"])
        .mul(100)
        .round(2)
    )

    performance["customer_satisfaction"] = (
        performance["satisfied_reviews"]
        .div(performance["total_reviews"])
        .mul(100)
        .round(2)
    )

    return (

        performance.sort_values(
            "total_reviews",
            ascending=False
        )

        .reset_index(drop=True)
    )


# ==========================================
# PLATFORM PERFORMANCE
# ==========================================

def get_platform_performance(data):

    return get_group_performance(
        data,
        "platform"
    )


# ==========================================
# CATEGORY PERFORMANCE
# ==========================================

def get_category_performance(data):

    return get_group_performance(
        data,
        "category"
    )


# ==========================================
# BRAND PERFORMANCE
# ==========================================

def get_brand_performance(data):

    return get_group_performance(
        data,
        "brand"
    )


# ==========================================
# PRODUCT PERFORMANCE
# ==========================================

def get_product_performance(data):

    return get_group_performance(
        data,
        "product_name"
    )


# ==========================================
# MONTHLY REVIEW TRENDS
# ==========================================

def get_monthly_trends(data):

    data = prepare_analytics_data(data)

    data["month"] = (
        data["review_date"]
        .dt.to_period("M")
        .astype(str)
    )

    data["is_positive"] = (
        data["sentiment"].eq("Positive")
    )

    data["is_negative"] = (
        data["sentiment"].eq("Negative")
    )

    monthly = (

        data.groupby("month")

        .agg(
            total_reviews=("rating", "size"),
            average_rating=("rating", "mean"),
            positive_reviews=("is_positive", "sum"),
            negative_reviews=("is_negative", "sum")
        )

        .reset_index()

        .sort_values("month")
    )

    monthly["average_rating"] = (
        monthly["average_rating"].round(2)
    )

    monthly["positive_percentage"] = (
        monthly["positive_reviews"]
        .div(monthly["total_reviews"])
        .mul(100)
        .round(2)
    )

    return monthly.reset_index(drop=True)


# ==========================================
# TOP RATED PRODUCTS
# ==========================================

def get_top_rated_products(
    data,
    limit=10,
    minimum_reviews=5
):

    if type(limit) is not int or limit < 1:

        raise ValidationError(
            "Product limit must be a positive integer."
        )

    if (
        type(minimum_reviews) is not int
        or minimum_reviews < 1
    ):

        raise ValidationError(
            "Minimum reviews must be a positive integer."
        )

    products = get_product_performance(data)

    products = products[
        products["total_reviews"] >= minimum_reviews
    ]

    return (

        products.sort_values(
            [
                "average_rating",
                "total_reviews",
                "product_name"
            ],
            ascending=[False, False, True]
        )

        .head(limit)

        .reset_index(drop=True)
    )


# ==========================================
# COMPLETE ANALYTICAL SUMMARY
# ==========================================

def generate_analytics_summary(data):

    return {

        "business_metrics":
            calculate_business_metrics(data),

        "sentiment_distribution":
            get_sentiment_distribution(data),

        "rating_distribution":
            get_rating_distribution(data),

        "platform_performance":
            get_platform_performance(data),

        "category_performance":
            get_category_performance(data),

        "brand_performance":
            get_brand_performance(data),

        "product_performance":
            get_product_performance(data),

        "monthly_trends":
            get_monthly_trends(data),

        "top_rated_products":
            get_top_rated_products(data)
    }

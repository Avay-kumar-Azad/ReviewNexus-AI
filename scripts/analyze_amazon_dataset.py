
"""
ReviewNexus AI
Day 4 - Amazon Dataset Quality Inspection
and Business Analysis

Source: Amazon Reviews 2023
McAuley Lab, UC San Diego
"""

import json
import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt

from pathlib import Path


# ==========================================================
# 1. PROJECT CONFIGURATION
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "amazon"
    / "amazon_reviews.csv"
)

REPORT_DIRECTORY = (
    PROJECT_ROOT / "reports" / "amazon"
)

CHART_DIRECTORY = REPORT_DIRECTORY / "charts"

REPORT_DIRECTORY.mkdir(
    parents=True,
    exist_ok=True
)

CHART_DIRECTORY.mkdir(
    parents=True,
    exist_ok=True
)

COLORS = {
    "amazon": "#FF9900",
    "primary": "#7C3AED",
    "secondary": "#38BDF8",
    "positive": "#22C55E",
    "negative": "#EF4444",
    "neutral": "#EAB308",
    "navy": "#0F172A"
}

REQUIRED_COLUMNS = [
    "review_id",
    "platform",
    "product_id",
    "product_name",
    "brand",
    "category",
    "source_category",
    "customer_id",
    "review_text",
    "rating",
    "review_date",
    "verified_purchase",
    "product_price",
    "metadata_matched"
]


# ==========================================================
# 2. LOAD DATASET
# ==========================================================

def load_dataset():

    if not DATA_FILE.is_file():

        raise FileNotFoundError(
            f"Dataset not found: {DATA_FILE}"
        )

    data = pd.read_csv(
        DATA_FILE,
        low_memory=False,
        dtype={
            "review_id": "string",
            "product_id": "string",
            "product_asin": "string",
            "customer_id": "string"
        }
    )

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in data.columns
    ]

    if missing_columns:

        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    if data.empty:

        raise ValueError("Dataset is empty.")

    print("Dataset loaded successfully.")
    print("Total Rows:", f"{len(data):,}")
    print("Total Columns:", len(data.columns))

    return data


# ==========================================================
# 3. SAVE CSV REPORT
# ==========================================================

def save_report(data, filename):

    path = REPORT_DIRECTORY / filename

    data.to_csv(
        path,
        index=False,
        encoding="utf-8-sig"
    )

    print("Report Generated:", filename)


# ==========================================================
# 4. MISSING VALUE DETECTION
# ==========================================================

def missing_mask(series):

    mask = series.isna()

    if (
        pd.api.types.is_object_dtype(series)
        or pd.api.types.is_string_dtype(series)
    ):

        blank = (
            series.astype("string")
            .str.strip()
            .eq("")
            .fillna(False)
        )

        mask = mask | blank

    return mask


# ==========================================================
# 5. DATASET PROFILE
# ==========================================================

def generate_dataset_profile(data):

    rows = []

    for column in data.columns:

        missing = int(
            missing_mask(data[column]).sum()
        )

        rows.append({
            "column_name": column,
            "data_type": str(data[column].dtype),
            "total_records": len(data),
            "non_missing_records": len(data) - missing,
            "missing_records": missing,
            "unique_values": int(
                data[column].nunique()
            )
        })

    profile = pd.DataFrame(rows)

    save_report(
        profile,
        "dataset_profile.csv"
    )

    return profile


# ==========================================================
# 6. MISSING VALUES REPORT
# ==========================================================

def analyze_missing_values(data):

    report = pd.DataFrame({
        "column_name": data.columns,
        "missing_count": [
            int(missing_mask(data[column]).sum())
            for column in data.columns
        ]
    })

    report["missing_percentage"] = (
        report["missing_count"]
        / len(data)
        * 100
    ).round(2)

    report = report.sort_values(
        "missing_count",
        ascending=False
    )

    save_report(
        report,
        "missing_values.csv"
    )

    return report


# ==========================================================
# 7. BOOLEAN NORMALIZATION
# ==========================================================

def normalize_boolean(series):

    values = (
        series.astype("string")
        .str.strip()
        .str.lower()
    )

    return values.map({
        "true": True,
        "false": False,
        "1": True,
        "0": False,
        "1.0": True,
        "0.0": False
    }).astype("boolean")


# ==========================================================
# 8. DATA QUALITY CHECKS
# ==========================================================

def analyze_data_quality(data):

    rating = pd.to_numeric(
        data["rating"],
        errors="coerce"
    )

    valid_rating = (
        rating.between(1, 5)
        & rating.mod(1).eq(0)
    ).fillna(False)

    dates = pd.to_datetime(
        data["review_date"],
        errors="coerce",
        utc=True
    )

    today = pd.Timestamp.now(
        tz="UTC"
    ).normalize()

    valid_date = (
        dates.notna()
        & dates.le(today)
    )

    price = pd.to_numeric(
        data["product_price"],
        errors="coerce"
    )

    price_present = ~missing_mask(
        data["product_price"]
    )

    invalid_price = (
        price_present
        & (
            price.isna()
            | price.lt(0)
            | ~np.isfinite(price)
        )
    )

    metadata = normalize_boolean(
        data["metadata_matched"]
    )

    verified = normalize_boolean(
        data["verified_purchase"]
    )

    duplicate_columns = [
        "product_id",
        "product_asin",
        "customer_id",
        "review_timestamp",
        "review_title",
        "review_text",
        "rating"
    ]

    duplicate_columns = [
        column
        for column in duplicate_columns
        if column in data.columns
    ]

    checks = {
        "Missing Review IDs": int(
            missing_mask(data["review_id"]).sum()
        ),
        "Duplicate Review IDs": int(
            data["review_id"].duplicated().sum()
        ),
        "Potential Duplicate Reviews": int(
            data.duplicated(
                subset=duplicate_columns
            ).sum()
        ),
        "Missing Product IDs": int(
            missing_mask(data["product_id"]).sum()
        ),
        "Missing Product Names": int(
            missing_mask(data["product_name"]).sum()
        ),
        "Missing Brands": int(
            missing_mask(data["brand"]).sum()
        ),
        "Missing Categories": int(
            missing_mask(data["category"]).sum()
        ),
        "Empty Review Text": int(
            missing_mask(data["review_text"]).sum()
        ),
        "Invalid or Missing Ratings": int(
            (~valid_rating).sum()
        ),
        "Invalid or Missing Dates": int(
            (~valid_date).sum()
        ),
        "Missing Prices": int(
            (~price_present).sum()
        ),
        "Invalid Non-Missing Prices": int(
            invalid_price.sum()
        ),
        "Invalid Platform Values": int(
            (
                data["platform"]
                .astype("string")
                .str.strip()
                .ne("Amazon")
                .fillna(True)
            ).sum()
        ),
        "Unmatched or Unknown Metadata": int(
            (~metadata.fillna(False)).sum()
        ),
        "Unknown Verified Purchase Status": int(
            verified.isna().sum()
        )
    }

    report = pd.DataFrame([
        {
            "quality_check": name,
            "affected_records": count,
            "affected_percentage": round(
                count / len(data) * 100,
                2
            ),
            "status": (
                "PASS" if count == 0 else "REVIEW"
            )
        }
        for name, count in checks.items()
    ])

    save_report(
        report,
        "data_quality_checks.csv"
    )

    return report


# ==========================================================
# 9. PREPARE ANALYSIS COPY
# ==========================================================

def prepare_analysis_data(data):

    analysis = data.copy()

    analysis["rating"] = pd.to_numeric(
        analysis["rating"],
        errors="coerce"
    )

    valid_rating = (
        analysis["rating"].between(1, 5)
        & analysis["rating"].mod(1).eq(0)
    )

    analysis["rating"] = (
        analysis["rating"].where(valid_rating)
    )

    analysis["review_date"] = pd.to_datetime(
        analysis["review_date"],
        errors="coerce",
        utc=True
    )

    today = pd.Timestamp.now(
        tz="UTC"
    ).normalize()

    analysis["review_date"] = (
        analysis["review_date"].where(
            analysis["review_date"].le(today)
        )
    )

    analysis["product_price"] = pd.to_numeric(
        analysis["product_price"],
        errors="coerce"
    )

    analysis["product_price"] = (
        analysis["product_price"].where(
            analysis["product_price"].ge(0)
            & np.isfinite(analysis["product_price"])
        )
    )

    analysis["metadata_matched"] = (
        normalize_boolean(
            analysis["metadata_matched"]
        )
    )

    analysis["verified_purchase"] = (
        normalize_boolean(
            analysis["verified_purchase"]
        )
    )

    for column in [
        "brand",
        "category",
        "product_name"
    ]:

        analysis[column] = (
            analysis[column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    # Rating-based labels, not ML predictions
    analysis["sentiment"] = (
        analysis["rating"].map({
            1: "Negative",
            2: "Negative",
            3: "Neutral",
            4: "Positive",
            5: "Positive"
        })
    )

    review_text = (
        analysis["review_text"]
        .fillna("")
        .astype(str)
    )

    analysis["review_characters"] = (
        review_text.str.len()
    )

    analysis["review_words"] = (
        review_text.str.split().str.len()
    )

    return analysis


# ==========================================================
# 10. RATING DISTRIBUTION
# ==========================================================

def analyze_ratings(data):

    counts = (
        data["rating"]
        .value_counts()
        .reindex([1, 2, 3, 4, 5], fill_value=0)
    )

    report = pd.DataFrame({
        "rating": counts.index.astype(int),
        "reviews": counts.values
    })

    valid_total = int(
        report["reviews"].sum()
    )

    report["percentage"] = (
        report["reviews"] / valid_total * 100
    ).round(2) if valid_total else 0.0

    save_report(
        report,
        "rating_distribution.csv"
    )

    return report


# ==========================================================
# 11. SENTIMENT DISTRIBUTION
# ==========================================================

def analyze_sentiment(data):

    counts = (
        data["sentiment"]
        .value_counts()
        .reindex(
            ["Positive", "Negative", "Neutral"],
            fill_value=0
        )
    )

    report = pd.DataFrame({
        "sentiment": counts.index,
        "reviews": counts.values
    })

    valid_total = int(
        report["reviews"].sum()
    )

    report["percentage"] = (
        report["reviews"] / valid_total * 100
    ).round(2) if valid_total else 0.0

    save_report(
        report,
        "sentiment_distribution.csv"
    )

    return report


# ==========================================================
# 12. BUSINESS PERFORMANCE
# ==========================================================

def group_performance(data, group_columns):

    working = data.copy()

    working["positive_flag"] = (
        working["sentiment"]
        .eq("Positive")
        .astype(int)
    )

    working["negative_flag"] = (
        working["sentiment"]
        .eq("Negative")
        .astype(int)
    )

    report = (
        working.groupby(
            group_columns,
            dropna=False
        )
        .agg(
            total_reviews=("review_id", "size"),
            valid_ratings=("rating", "count"),
            average_rating=("rating", "mean"),
            positive_reviews=("positive_flag", "sum"),
            negative_reviews=("negative_flag", "sum")
        )
        .reset_index()
    )

    report["average_rating"] = (
        report["average_rating"].round(2)
    )

    denominator = (
        report["valid_ratings"]
        .replace(0, np.nan)
    )

    report["positive_percentage"] = (
        report["positive_reviews"]
        / denominator
        * 100
    ).round(2)

    report["negative_percentage"] = (
        report["negative_reviews"]
        / denominator
        * 100
    ).round(2)

    return report.sort_values(
        "total_reviews",
        ascending=False
    )


# ==========================================================
# 13. MONTHLY REVIEW TRENDS
# ==========================================================

def analyze_monthly_trends(data):

    monthly = data[
        data["review_date"].notna()
    ].copy()

    monthly["month"] = (
        monthly["review_date"]
        .dt.strftime("%Y-%m")
    )

    report = group_performance(
        monthly,
        ["month"]
    )

    report = report.sort_values("month")

    save_report(
        report,
        "monthly_trends.csv"
    )

    return report


# ==========================================================
# 14. VERIFIED PURCHASE ANALYSIS
# ==========================================================

def analyze_verified_purchases(data):

    labels = (
        data["verified_purchase"]
        .astype("string")
        .fillna("Unknown")
    )

    counts = labels.value_counts()

    report = pd.DataFrame({
        "verified_purchase": counts.index,
        "reviews": counts.values
    })

    report["percentage"] = (
        report["reviews"]
        / len(data)
        * 100
    ).round(2)

    save_report(
        report,
        "verified_purchase_analysis.csv"
    )

    return report


# ==========================================================
# 15. REVIEW LENGTH ANALYSIS
# ==========================================================

def analyze_review_length(data):

    report = pd.DataFrame({
        "metric": [
            "Average Characters",
            "Average Words",
            "Median Words",
            "Minimum Words",
            "Maximum Words",
            "Reviews Below 5 Words",
            "Reviews Above 100 Words"
        ],
        "value": [
            round(data["review_characters"].mean(), 2),
            round(data["review_words"].mean(), 2),
            float(data["review_words"].median()),
            int(data["review_words"].min()),
            int(data["review_words"].max()),
            int(data["review_words"].lt(5).sum()),
            int(data["review_words"].gt(100).sum())
        ]
    })

    save_report(
        report,
        "review_length_analysis.csv"
    )

    return report


# ==========================================================
# 16. PRICE ANALYSIS
# ==========================================================

def analyze_prices(data):

    # One available source price per product.
    products = data[
        data["product_id"].notna()
    ][
        ["product_id", "product_price"]
    ].copy()

    prices = (
        products.groupby("product_id")
        ["product_price"]
        .first()
    )

    valid_prices = prices.dropna()

    report = pd.DataFrame({
        "metric": [
            "Unique Products",
            "Products With Valid Price",
            "Products Without Valid Price",
            "Average Product Price",
            "Median Product Price",
            "Minimum Product Price",
            "Maximum Product Price"
        ],
        "value": [
            len(prices),
            len(valid_prices),
            int(prices.isna().sum()),
            valid_prices.mean(),
            valid_prices.median(),
            valid_prices.min(),
            valid_prices.max()
        ]
    })

    report["value"] = (
        report["value"].round(2)
    )

    save_report(
        report,
        "price_analysis.csv"
    )

    return report


# ==========================================================
# 17. CHART CONFIGURATION
# ==========================================================

def save_chart(filename):

    plt.tight_layout()

    plt.savefig(
        CHART_DIRECTORY / filename,
        dpi=150,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close()

    print("Chart Generated:", filename)


# ==========================================================
# 18. GENERATE SIX CHARTS
# ==========================================================

def generate_charts(
    ratings,
    sentiment,
    monthly,
    brands,
    products,
    missing
):

    # Chart 1: Rating distribution
    plt.figure(figsize=(10, 5))

    plt.bar(
        ratings["rating"],
        ratings["reviews"],
        color=COLORS["amazon"]
    )

    plt.title("Amazon Customer Rating Distribution")
    plt.xlabel("Rating")
    plt.ylabel("Review Count")
    plt.xticks([1, 2, 3, 4, 5])

    save_chart("rating_distribution.png")

    # Chart 2: Rating-based sentiment
    plt.figure(figsize=(9, 6))

    if sentiment["reviews"].sum() > 0:

        plt.pie(
            sentiment["reviews"],
            labels=sentiment["sentiment"],
            autopct="%1.1f%%",
            colors=[
                COLORS["positive"],
                COLORS["negative"],
                COLORS["neutral"]
            ],
            wedgeprops={"width": 0.45}
        )

    else:

        plt.text(
            0.5, 0.5,
            "No valid ratings available",
            ha="center"
        )

    plt.title("Rating-Based Sentiment Distribution")

    save_chart("sentiment_distribution.png")

    # Chart 3: Monthly review trends
    plt.figure(figsize=(12, 5))

    plt.plot(
        monthly["month"],
        monthly["total_reviews"],
        color=COLORS["primary"],
        linewidth=2
    )

    plt.title("Historical Monthly Review Trends")
    plt.xlabel("Month")
    plt.ylabel("Reviews")

    step = max(len(monthly) // 12, 1)

    plt.xticks(
        ticks=range(0, len(monthly), step),
        rotation=45
    )

    plt.grid(alpha=0.2)

    save_chart("monthly_review_trends.png")

    # Chart 4: Top known brands
    top_brands = (
        brands.dropna(subset=["brand"])
        .head(10)
        .sort_values("total_reviews")
    )

    plt.figure(figsize=(10, 6))

    plt.barh(
        top_brands["brand"],
        top_brands["total_reviews"],
        color=COLORS["secondary"]
    )

    plt.title("Top 10 Known Brands by Review Count")
    plt.xlabel("Reviews")

    save_chart("top_brands.png")

    # Chart 5: Top products
    top_products = (
        products.dropna(subset=["product_id"])
        .head(10)
        .sort_values("total_reviews")
    )

    names = (
        top_products["product_name"]
        .fillna("Unknown Product")
        .astype(str)
        .str.slice(0, 45)
        + " ["
        + top_products["product_id"].astype(str)
        + "]"
    )

    plt.figure(figsize=(13, 7))

    plt.barh(
        names,
        top_products["total_reviews"],
        color=COLORS["primary"]
    )

    plt.title("Top 10 Products by Review Count")
    plt.xlabel("Reviews")

    save_chart("top_products.png")

    # Chart 6: Missing values
    missing_data = (
        missing[missing["missing_count"] > 0]
        .head(15)
        .sort_values("missing_percentage")
    )

    plt.figure(figsize=(10, 6))

    if not missing_data.empty:

        plt.barh(
            missing_data["column_name"],
            missing_data["missing_percentage"],
            color=COLORS["negative"]
        )

    else:

        plt.text(
            0.5, 0.5,
            "No missing values detected",
            ha="center"
        )

    plt.title("Dataset Missing Values")
    plt.xlabel("Missing Percentage")

    save_chart("missing_values.png")


# ==========================================================
# 19. QUALITY SUMMARY
# ==========================================================

def generate_summary(
    raw_data,
    analysis,
    quality,
    missing
):

    total = len(raw_data)

    total_cells = (
        raw_data.shape[0] * raw_data.shape[1]
    )

    missing_cells = int(
        missing["missing_count"].sum()
    )

    completeness = (
        1 - missing_cells / total_cells
    ) * 100

    valid_ratings = int(
        analysis["rating"].notna().sum()
    )

    positive = int(
        analysis["sentiment"].eq("Positive").sum()
    )

    negative = int(
        analysis["sentiment"].eq("Negative").sum()
    )

    neutral = int(
        analysis["sentiment"].eq("Neutral").sum()
    )

    matched = int(
        analysis["metadata_matched"]
        .fillna(False)
        .sum()
    )

    average_rating = (
        float(round(analysis["rating"].mean(), 2))
        if valid_ratings else None
    )

    summary = {
        "dataset": "Amazon Reviews 2023",
        "platform": "Amazon",
        "total_reviews": total,
        "total_columns": len(raw_data.columns),
        "unique_products": int(
            raw_data["product_id"].nunique()
        ),
        "unique_customers": int(
            raw_data["customer_id"].nunique()
        ),
        "unique_known_brands": int(
            analysis["brand"].nunique()
        ),
        "total_missing_cells": missing_cells,
        "data_completeness_percentage": round(
            completeness, 2
        ),
        "metadata_coverage_percentage": round(
            matched / total * 100, 2
        ),
        "valid_ratings": valid_ratings,
        "average_rating": average_rating,
        "positive_reviews": positive,
        "negative_reviews": negative,
        "neutral_reviews": neutral,
        "unclassified_reviews": (
            total - positive - negative - neutral
        ),
        "customer_satisfaction_percentage": (
            round(positive / valid_ratings * 100, 2)
            if valid_ratings else None
        ),
        "quality_checks_passed": int(
            quality["status"].eq("PASS").sum()
        ),
        "quality_checks_requiring_review": int(
            quality["status"].eq("REVIEW").sum()
        ),
        "quality_issues": {
            row["quality_check"]: int(
                row["affected_records"]
            )
            for _, row in quality.iterrows()
        },
        "sentiment_method": (
            "Rating-based preliminary labels; "
            "not ML predictions"
        ),
        "price_note": (
            "Historical source prices; "
            "currency not assumed"
        ),
        "sample_note": (
            "Sequential non-random sample; "
            "not representative of all Amazon reviews"
        )
    }

    path = (
        REPORT_DIRECTORY
        / "amazon_quality_summary.json"
    )

    with path.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        )

    return summary


# ==========================================================
# 20. MAIN WORKFLOW
# ==========================================================

def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("AMAZON DATASET QUALITY AND BUSINESS ANALYSIS")
    print("=" * 65)

    raw_data = load_dataset()

    print("\nSTEP 1: Dataset Profiling")

    generate_dataset_profile(raw_data)

    missing = analyze_missing_values(raw_data)

    quality = analyze_data_quality(raw_data)

    print("\nSTEP 2: Preparing Analysis Data")

    analysis = prepare_analysis_data(raw_data)

    print("\nSTEP 3: Business Analysis")

    ratings = analyze_ratings(analysis)

    sentiment = analyze_sentiment(analysis)

    categories = group_performance(
        analysis,
        ["category"]
    )

    save_report(
        categories,
        "category_performance.csv"
    )

    brands = group_performance(
        analysis,
        ["brand"]
    )

    save_report(
        brands,
        "brand_performance.csv"
    )

    # Use product ID as the grouping key.
    products = group_performance(
        analysis,
        ["product_id"]
    )

    product_names = (
        analysis.dropna(subset=["product_id"])
        .groupby("product_id")["product_name"]
        .first()
        .reset_index()
    )

    products = products.merge(
        product_names,
        on="product_id",
        how="left",
        validate="one_to_one"
    )

    save_report(
        products,
        "product_performance.csv"
    )

    monthly = analyze_monthly_trends(analysis)

    analyze_verified_purchases(analysis)

    analyze_review_length(analysis)

    analyze_prices(analysis)

    print("\nSTEP 4: Generating Visualizations")

    generate_charts(
        ratings,
        sentiment,
        monthly,
        brands,
        products,
        missing
    )

    print("\nSTEP 5: Generating Quality Summary")

    summary = generate_summary(
        raw_data,
        analysis,
        quality,
        missing
    )

    print("\n" + "=" * 65)
    print("FINAL AMAZON QUALITY SUMMARY")
    print("=" * 65)

    for key, value in summary.items():

        if key != "quality_issues":

            label = (
                key.replace("_", " ").title()
            )

            print(f"{label}: {value}")

    print("\nDATA QUALITY CHECKS")

    print(quality.to_string(index=False))

    print("\nMISSING VALUES")

    print(missing.to_string(index=False))

    print("\nRATING DISTRIBUTION")

    print(ratings.to_string(index=False))

    print("\nSENTIMENT DISTRIBUTION")

    print(sentiment.to_string(index=False))

    print("\nTOP FIVE KNOWN BRANDS")

    print(
        brands.dropna(subset=["brand"])
        .head(5)
        .to_string(index=False)
    )

    print("\n" + "=" * 65)
    print("AMAZON DATASET ANALYSIS COMPLETED")
    print("=" * 65)

    print("Reports:", REPORT_DIRECTORY)
    print("Charts:", CHART_DIRECTORY)
    print("Original dataset unchanged.")


if __name__ == "__main__":
    main()

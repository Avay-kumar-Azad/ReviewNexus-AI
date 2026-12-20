
"""
ReviewNexus AI
Day 4 - Flipkart Dataset Quality
and Business Analysis

Generate automated EDA reports, data quality
checks, business metrics and visualizations.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIRECTORY = (
    PROJECT_ROOT / "data" / "raw" / "flipkart"
)

INPUT_FILE = (
    DATA_DIRECTORY / "flipkart_reviews.csv"
)

SENTIMENT_FILE = (
    DATA_DIRECTORY / "flipkart_source_sentiment.csv"
)

REPORT_DIRECTORY = (
    PROJECT_ROOT / "reports" / "flipkart"
)

CHART_DIRECTORY = (
    REPORT_DIRECTORY / "charts"
)

SUMMARY_FILE = (
    REPORT_DIRECTORY / "flipkart_quality_summary.json"
)

EXPECTED_COLUMNS = [
    "review_id",
    "platform",
    "product_id",
    "product_asin",
    "product_name",
    "brand",
    "category",
    "source_category",
    "customer_id",
    "review_title",
    "review_text",
    "rating",
    "review_date",
    "review_timestamp",
    "helpful_votes",
    "verified_purchase",
    "product_price",
    "store",
    "product_average_rating",
    "product_rating_count",
    "product_categories",
    "metadata_matched"
]

UNAVAILABLE_COLUMNS = [
    "product_asin",
    "source_category",
    "customer_id",
    "review_date",
    "review_timestamp",
    "helpful_votes",
    "verified_purchase",
    "store",
    "product_average_rating",
    "product_rating_count",
    "product_categories",
    "metadata_matched"
]

REQUIRED_FIELDS = [
    "review_id",
    "platform",
    "product_id",
    "product_name",
    "category",
    "review_text",
    "rating"
]

SUPPORTED_CATEGORIES = [
    "Smartphones",
    "Laptops",
    "Headphones",
    "Smartwatches",
    "Smart TVs",
    "Speakers",
    "Electronic Accessories"
]

SENTIMENT_CLASSES = [
    "Positive",
    "Neutral",
    "Negative",
    "Unclassified"
]

COLORS = {
    "primary": "#7C3AED",
    "secondary": "#38BDF8",
    "flipkart": "#2874F0",
    "positive": "#22C55E",
    "negative": "#EF4444",
    "neutral": "#EAB308",
    "unknown": "#94A3B8",
    "text": "#0F172A"
}


# ==================================================
# 2. COMMON HELPER FUNCTIONS
# ==================================================

def percentage(part, total):

    if total == 0:

        return 0.0

    return round(part / total * 100, 2)


def missing_mask(series):

    return (
        series.isna()
        | series.astype("string")
        .str.strip()
        .eq("")
        .fillna(False)
    )


def export_report(data, filename):

    path = REPORT_DIRECTORY / filename

    data.to_csv(
        path,
        index=False,
        encoding="utf-8-sig"
    )

    print("Generated:", filename)


# ==================================================
# 3. LOAD DATASETS
# ==================================================

def load_dataset():

    if not INPUT_FILE.is_file():

        raise FileNotFoundError(
            f"Dataset not found: {INPUT_FILE}"
        )

    data = pd.read_csv(
        INPUT_FILE,
        low_memory=False,
        dtype={
            "review_id": "string",
            "product_id": "string"
        }
    )

    if data.empty:

        raise ValueError("Dataset is empty.")

    if data.columns.tolist() != EXPECTED_COLUMNS:

        raise ValueError(
            "Unexpected dataset schema."
        )

    print("Dataset loaded successfully.")
    print("Rows:", f"{len(data):,}")
    print("Columns:", len(data.columns))

    return data


def load_source_sentiment():

    if not SENTIMENT_FILE.is_file():

        raise FileNotFoundError(
            f"Sentiment file not found: {SENTIMENT_FILE}"
        )

    labels = pd.read_csv(
        SENTIMENT_FILE,
        dtype={"review_id": "string"}
    )

    required = {
        "review_id",
        "source_row_number",
        "source_sentiment"
    }

    if not required.issubset(labels.columns):

        raise ValueError(
            "Invalid source sentiment schema."
        )

    if not labels["review_id"].is_unique:

        raise ValueError(
            "Duplicate sentiment review IDs."
        )

    if missing_mask(labels["review_id"]).any():

        raise ValueError(
            "Missing sentiment review IDs."
        )

    return labels


# ==================================================
# 4. DATASET PROFILING
# ==================================================

def generate_dataset_profile(data):

    records = []

    for column in data.columns:

        missing = int(
            missing_mask(data[column]).sum()
        )

        records.append({
            "column_name": column,
            "data_type": str(data[column].dtype),
            "total_records": len(data),
            "non_missing_values": len(data) - missing,
            "missing_values": missing,
            "missing_percentage": percentage(
                missing, len(data)
            ),
            "unique_values": int(
                data[column].nunique()
            ),
            "source_availability": (
                "Unavailable"
                if column in UNAVAILABLE_COLUMNS
                else "Available or inferred"
            )
        })

    profile = pd.DataFrame(records)

    export_report(
        profile,
        "dataset_profile.csv"
    )

    return profile


# ==================================================
# 5. MISSING VALUE ANALYSIS
# ==================================================

def analyze_missing_values(data):

    records = []

    for column in data.columns:

        count = int(
            missing_mask(data[column]).sum()
        )

        if column in UNAVAILABLE_COLUMNS:

            status = "Expected source limitation"

        elif count == 0:

            status = "Complete"

        elif column in REQUIRED_FIELDS:

            status = "Required field issue"

        else:

            status = "Optional field missing"

        records.append({
            "column_name": column,
            "missing_count": count,
            "missing_percentage": percentage(
                count, len(data)
            ),
            "status": status
        })

    report = pd.DataFrame(records)

    report = report.sort_values(
        "missing_count",
        ascending=False
    )

    export_report(
        report,
        "missing_values.csv"
    )

    return report


# ==================================================
# 6. DATA QUALITY VALIDATION
# ==================================================

def analyze_data_quality(data, labels):

    ratings = pd.to_numeric(
        data["rating"],
        errors="coerce"
    )

    prices = pd.to_numeric(
        data["product_price"],
        errors="coerce"
    )

    valid_ratings = (
        ratings.between(1, 5)
        & ratings.mod(1).eq(0)
    ).fillna(False)

    invalid_prices = (
        ~missing_mask(data["product_price"])
        & (
            prices.isna()
            | ~np.isfinite(prices)
            | prices.lt(0)
        )
    ).fillna(False)

    review_ids = set(
        data["review_id"].dropna()
    )

    sentiment_ids = set(
        labels["review_id"].dropna()
    )

    checks = []

    def add_check(name, count, severity):

        checks.append({
            "quality_check": name,
            "issue_count": int(count),
            "severity": severity,
            "status": (
                "PASS" if count == 0
                else "REVIEW"
            )
        })

    add_check(
        "Missing review IDs",
        missing_mask(data["review_id"]).sum(),
        "Critical"
    )

    add_check(
        "Duplicate review IDs",
        data["review_id"].duplicated().sum(),
        "Critical"
    )

    add_check(
        "Missing product IDs",
        missing_mask(data["product_id"]).sum(),
        "Critical"
    )

    add_check(
        "Missing product names",
        missing_mask(data["product_name"]).sum(),
        "Critical"
    )

    add_check(
        "Missing categories",
        missing_mask(data["category"]).sum(),
        "Critical"
    )

    add_check(
        "Empty review text",
        missing_mask(data["review_text"]).sum(),
        "Critical"
    )

    add_check(
        "Invalid or missing ratings",
        (~valid_ratings).sum(),
        "Critical"
    )

    add_check(
        "Invalid platform values",
        (
            ~data["platform"]
            .eq("Flipkart")
            .fillna(False)
        ).sum(),
        "Critical"
    )

    add_check(
        "Unsupported categories",
        (
            ~data["category"]
            .isin(SUPPORTED_CATEGORIES)
        ).sum(),
        "Critical"
    )

    add_check(
        "Invalid product prices",
        invalid_prices.sum(),
        "Warning"
    )

    add_check(
        "Missing brands",
        missing_mask(data["brand"]).sum(),
        "Warning"
    )

    add_check(
        "Missing product prices",
        missing_mask(data["product_price"]).sum(),
        "Warning"
    )

    duplicate_fields = [
        "product_id",
        "review_title",
        "review_text",
        "rating"
    ]

    add_check(
        "Potential duplicate feedback",
        data.duplicated(
            subset=duplicate_fields
        ).sum(),
        "Warning"
    )

    add_check(
        "Reviews without source sentiment rows",
        len(review_ids - sentiment_ids),
        "Critical"
    )

    add_check(
        "Unmatched source sentiment rows",
        len(sentiment_ids - review_ids),
        "Critical"
    )

    for column in UNAVAILABLE_COLUMNS:

        add_check(
            f"Unexpected populated field: {column}",
            (~missing_mask(data[column])).sum(),
            "Warning"
        )

    report = pd.DataFrame(checks)

    export_report(
        report,
        "data_quality_checks.csv"
    )

    return report


# ==================================================
# 7. PREPARE ANALYSIS DATA
# ==================================================

def prepare_analysis_data(data, labels):

    working = data.copy()

    working["rating"] = pd.to_numeric(
        working["rating"],
        errors="coerce"
    )

    valid_ratings = (
        working["rating"].between(1, 5)
        & working["rating"].mod(1).eq(0)
    ).fillna(False)

    working.loc[
        ~valid_ratings, "rating"
    ] = np.nan

    working["product_price"] = pd.to_numeric(
        working["product_price"],
        errors="coerce"
    )

    valid_prices = (
        np.isfinite(working["product_price"])
        & working["product_price"].ge(0)
    ).fillna(False)

    working.loc[
        ~valid_prices, "product_price"
    ] = np.nan

    # Preliminary rating-based sentiment.
    # This is not an ML prediction.

    working["rating_sentiment"] = np.select(
        [
            working["rating"].ge(4).fillna(False),
            working["rating"].eq(3).fillna(False),
            working["rating"].le(2).fillna(False)
        ],
        [
            "Positive",
            "Neutral",
            "Negative"
        ],
        default="Unclassified"
    )

    working["brand"] = (
        working["brand"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
        .fillna("Unknown")
    )

    review_text = (
        working["review_text"]
        .fillna("")
        .astype(str)
    )

    working["review_word_count"] = (
        review_text.str.split().str.len()
    )

    working["review_character_count"] = (
        review_text.str.len()
    )

    working = working.merge(
        labels[
            ["review_id", "source_sentiment"]
        ],
        on="review_id",
        how="left",
        validate="one_to_one"
    )

    working["source_sentiment_normalized"] = (
        working["source_sentiment"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    valid_labels = [
        "Positive",
        "Neutral",
        "Negative"
    ]

    working["source_sentiment_normalized"] = (
        working["source_sentiment_normalized"]
        .where(
            working["source_sentiment_normalized"]
            .isin(valid_labels),
            "Unclassified"
        )
    )

    return working


# ==================================================
# 8. RATING DISTRIBUTION
# ==================================================

def analyze_ratings(data):

    counts = (
        data["rating"]
        .value_counts()
        .reindex([1, 2, 3, 4, 5], fill_value=0)
    )

    report = pd.DataFrame({
        "rating": counts.index.astype(int),
        "review_count": counts.values
    })

    valid_count = int(
        data["rating"].notna().sum()
    )

    report["percentage"] = (
        report["review_count"]
        .apply(
            lambda value: percentage(
                value, valid_count
            )
        )
    )

    export_report(
        report,
        "rating_distribution.csv"
    )

    return report


# ==================================================
# 9. RATING-BASED SENTIMENT ANALYSIS
# ==================================================

def analyze_sentiment(data):

    counts = (
        data["rating_sentiment"]
        .value_counts()
        .reindex(
            SENTIMENT_CLASSES,
            fill_value=0
        )
    )

    report = pd.DataFrame({
        "sentiment": counts.index,
        "review_count": counts.values
    })

    report["percentage"] = (
        report["review_count"]
        .apply(
            lambda value: percentage(
                value, len(data)
            )
        )
    )

    export_report(
        report,
        "sentiment_distribution.csv"
    )

    return report


# ==================================================
# 10. BUSINESS PERFORMANCE ENGINE
# ==================================================

def group_performance(data, group_columns):

    working = data.copy()

    working["positive_flag"] = (
        working["rating_sentiment"]
        .eq("Positive")
        .astype(int)
    )

    working["negative_flag"] = (
        working["rating_sentiment"]
        .eq("Negative")
        .astype(int)
    )

    working["neutral_flag"] = (
        working["rating_sentiment"]
        .eq("Neutral")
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
            negative_reviews=("negative_flag", "sum"),
            neutral_reviews=("neutral_flag", "sum")
        )
        .reset_index()
    )

    denominator = report[
        "valid_ratings"
    ].replace(0, np.nan)

    report["average_rating"] = (
        report["average_rating"].round(2)
    )

    report["positive_percentage"] = (
        report["positive_reviews"]
        / denominator * 100
    ).round(2)

    report["negative_percentage"] = (
        report["negative_reviews"]
        / denominator * 100
    ).round(2)

    report["customer_satisfaction"] = (
        report["positive_percentage"]
    )

    return report.sort_values(
        "total_reviews",
        ascending=False
    )


def analyze_categories(data):

    report = group_performance(
        data,
        ["category"]
    )

    export_report(
        report,
        "category_performance.csv"
    )

    return report


def analyze_brands(data):

    report = group_performance(
        data,
        ["brand"]
    )

    export_report(
        report,
        "brand_performance.csv"
    )

    return report


def analyze_products(data):

    report = group_performance(
        data,
        ["product_id"]
    )

    product_names = (
        data.groupby("product_id")["product_name"]
        .first()
    )

    report["product_name"] = (
        report["product_id"].map(product_names)
    )

    report = report[
        ["product_id", "product_name"]
        + [
            column
            for column in report.columns
            if column not in [
                "product_id",
                "product_name"
            ]
        ]
    ]

    export_report(
        report,
        "product_performance.csv"
    )

    return report


# ==================================================
# 11. REVIEW LENGTH ANALYSIS
# ==================================================

def analyze_review_length(data):

    report = (
        data.groupby("rating_sentiment")
        .agg(
            total_reviews=("review_id", "size"),
            average_words=("review_word_count", "mean"),
            median_words=("review_word_count", "median"),
            minimum_words=("review_word_count", "min"),
            maximum_words=("review_word_count", "max"),
            average_characters=(
                "review_character_count", "mean"
            )
        )
        .round(2)
        .reset_index()
    )

    export_report(
        report,
        "review_length_analysis.csv"
    )

    return report


# ==================================================
# 12. PRODUCT PRICE ANALYSIS
# ==================================================

def analyze_prices(data):

    # Use one median observed price per product
    # to avoid review-count weighting.

    product_prices = (
        data.groupby("product_id")["product_price"]
        .median()
        .dropna()
    )

    report = pd.DataFrame({
        "metric": [
            "Total unique products",
            "Products with available price",
            "Minimum observed price",
            "Maximum observed price",
            "Average product price",
            "Median product price",
            "Price standard deviation"
        ],
        "value": [
            data["product_id"].nunique(),
            len(product_prices),
            product_prices.min(),
            product_prices.max(),
            product_prices.mean(),
            product_prices.median(),
            product_prices.std()
        ]
    })

    report["value"] = (
        pd.to_numeric(
            report["value"],
            errors="coerce"
        ).round(2)
    )

    export_report(
        report,
        "price_analysis.csv"
    )

    return report


# ==================================================
# 13. ORIGINAL SOURCE SENTIMENT
# ==================================================

def analyze_source_sentiment(data):

    counts = (
        data["source_sentiment_normalized"]
        .value_counts()
        .reindex(
            SENTIMENT_CLASSES,
            fill_value=0
        )
    )

    report = pd.DataFrame({
        "source_sentiment": counts.index,
        "review_count": counts.values
    })

    report["percentage"] = (
        report["review_count"]
        .apply(
            lambda value: percentage(
                value, len(data)
            )
        )
    )

    export_report(
        report,
        "source_sentiment_distribution.csv"
    )

    return report


# ==================================================
# 14. SENTIMENT AGREEMENT ANALYSIS
# ==================================================

def analyze_sentiment_agreement(data):

    classes = [
        "Positive",
        "Neutral",
        "Negative"
    ]

    comparable = data[
        data["rating_sentiment"].isin(classes)
        & data["source_sentiment_normalized"]
        .isin(classes)
    ].copy()

    agreement_count = int(
        comparable["rating_sentiment"]
        .eq(
            comparable[
                "source_sentiment_normalized"
            ]
        )
        .sum()
    )

    agreement = (
        percentage(
            agreement_count,
            len(comparable)
        )
        if len(comparable) > 0
        else None
    )

    matrix = pd.crosstab(
        comparable["source_sentiment_normalized"],
        comparable["rating_sentiment"]
    )

    matrix = matrix.reindex(
        index=classes,
        columns=classes,
        fill_value=0
    )

    matrix.index.name = "source_sentiment"

    matrix.columns.name = None

    export_report(
        matrix.reset_index(),
        "sentiment_agreement.csv"
    )

    return {
        "comparable_reviews": len(comparable),
        "matching_labels": agreement_count,
        "agreement_percentage": agreement
    }


# ==================================================
# 15. VISUALIZATION HELPERS
# ==================================================

def save_chart(fig, filename):

    fig.tight_layout()

    fig.savefig(
        CHART_DIRECTORY / filename,
        dpi=160,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)

    print("Generated chart:", filename)


def create_horizontal_chart(
    data,
    label_column,
    value_column,
    title,
    filename,
    color,
    xlabel="Total Reviews"
):

    chart_data = (
        data.nlargest(10, value_column)
        .sort_values(value_column)
    )

    fig, ax = plt.subplots(
        figsize=(11, 6)
    )

    if chart_data.empty:

        ax.text(
            0.5, 0.5,
            "No available data",
            ha="center",
            va="center",
            transform=ax.transAxes
        )

    else:

        labels = (
            chart_data[label_column]
            .astype(str)
            .str.slice(0, 60)
        )

        ax.barh(
            labels,
            chart_data[value_column],
            color=color
        )

    ax.set_title(
        title,
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel(xlabel)

    ax.grid(
        axis="x",
        alpha=0.2
    )

    ax.set_axisbelow(True)

    save_chart(fig, filename)


# ==================================================
# 16. GENERATE SIX CHARTS
# ==================================================

def generate_charts(
    ratings,
    sentiment,
    categories,
    brands,
    products,
    missing
):

    # Chart 1: Rating distribution

    fig, ax = plt.subplots(figsize=(10, 5))

    bars = ax.bar(
        ratings["rating"].astype(str),
        ratings["review_count"],
        color=COLORS["flipkart"]
    )

    ax.bar_label(bars, padding=3)

    ax.set_title(
        "Flipkart Rating Distribution",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Rating")
    ax.set_ylabel("Total Reviews")

    ax.margins(y=0.15)

    save_chart(
        fig,
        "rating_distribution.png"
    )

    # Chart 2: Rating-based sentiment

    chart_data = sentiment[
        sentiment["review_count"] > 0
    ]

    sentiment_colors = {
        "Positive": COLORS["positive"],
        "Negative": COLORS["negative"],
        "Neutral": COLORS["neutral"],
        "Unclassified": COLORS["unknown"]
    }

    fig, ax = plt.subplots(figsize=(8, 6))

    ax.pie(
        chart_data["review_count"],
        labels=chart_data["sentiment"],
        autopct="%1.1f%%",
        startangle=90,
        colors=[
            sentiment_colors[label]
            for label in chart_data["sentiment"]
        ],
        wedgeprops={"width": 0.42}
    )

    ax.set_title(
        "Flipkart Rating-Based Sentiment",
        fontsize=16,
        fontweight="bold"
    )

    save_chart(
        fig,
        "sentiment_distribution.png"
    )

    # Chart 3: Category performance

    create_horizontal_chart(
        categories,
        "category",
        "total_reviews",
        "Flipkart Category Review Volume",
        "category_performance.png",
        COLORS["primary"]
    )

    # Chart 4: Top brands

    known_brands = brands[
        brands["brand"] != "Unknown"
    ]

    create_horizontal_chart(
        known_brands,
        "brand",
        "total_reviews",
        "Top 10 Inferred Brands by Review Volume",
        "top_brands.png",
        COLORS["secondary"]
    )

    # Chart 5: Top products

    create_horizontal_chart(
        products,
        "product_name",
        "total_reviews",
        "Top 10 Products by Review Volume",
        "top_products.png",
        COLORS["positive"]
    )

    # Chart 6: Missing values in available fields

    available_missing = missing[
        ~missing["column_name"]
        .isin(UNAVAILABLE_COLUMNS)
    ]

    available_missing = available_missing[
        available_missing["missing_count"] > 0
    ]

    create_horizontal_chart(
        available_missing,
        "column_name",
        "missing_percentage",
        "Missing Values in Available Fields",
        "missing_values.png",
        COLORS["negative"],
        xlabel="Missing Values (%)"
    )


# ==================================================
# 17. GENERATE QUALITY SUMMARY
# ==================================================

def generate_summary(
    original,
    data,
    quality,
    agreement
):

    total = len(data)

    valid_ratings = int(
        data["rating"].notna().sum()
    )

    positive = int(
        data["rating_sentiment"]
        .eq("Positive").sum()
    )

    negative = int(
        data["rating_sentiment"]
        .eq("Negative").sum()
    )

    neutral = int(
        data["rating_sentiment"]
        .eq("Neutral").sum()
    )

    available_columns = [
        column
        for column in original.columns
        if column not in UNAVAILABLE_COLUMNS
    ]

    missing_cells = sum(
        int(missing_mask(original[column]).sum())
        for column in available_columns
    )

    total_available_cells = (
        total * len(available_columns)
    )

    completeness = percentage(
        total_available_cells - missing_cells,
        total_available_cells
    )

    critical_failures = quality[
        quality["severity"].eq("Critical")
        & quality["issue_count"].gt(0)
    ]

    summary = {
        "platform": "Flipkart",
        "total_reviews": total,
        "total_columns": len(original.columns),

        "unique_review_ids": int(
            data["review_id"].nunique()
        ),

        "unique_product_ids": int(
            data["product_id"].nunique()
        ),

        "total_categories": int(
            data["category"].nunique()
        ),

        "known_brands": int(
            data.loc[
                data["brand"] != "Unknown",
                "brand"
            ].nunique()
        ),

        "brand_coverage_percentage": percentage(
            data["brand"].ne("Unknown").sum(),
            total
        ),

        "price_coverage_percentage": percentage(
            data["product_price"].notna().sum(),
            total
        ),

        "available_field_completeness_percentage": (
            completeness
        ),

        "valid_ratings": valid_ratings,

        "average_rating": (
            round(float(data["rating"].mean()), 2)
            if valid_ratings > 0
            else None
        ),

        "positive_reviews": positive,
        "negative_reviews": negative,
        "neutral_reviews": neutral,

        "unclassified_reviews": (
            total - positive - negative - neutral
        ),

        "customer_satisfaction_percentage": (
            percentage(positive, valid_ratings)
            if valid_ratings > 0
            else None
        ),

        "source_sentiment_agreement": agreement,

        "critical_checks_failed": len(
            critical_failures
        ),

        "quality_checks_passed": (
            len(critical_failures) == 0
        ),

        "unavailable_source_columns": (
            UNAVAILABLE_COLUMNS
        ),

        "limitations": [
            "Review dates are unavailable.",
            "Customer identifiers are unavailable.",
            "Verified purchase status is unavailable.",
            "Brands and categories are inferred.",
            "Product IDs are generated identifiers.",
            "Rating-based sentiment is not an ML prediction.",
            "Source sentiment labels are not verified "
            "human-annotated ground truth.",
            "Sentiment agreement is not model accuracy.",
            "Product prices are not sales revenue.",
            "Price currency requires verification.",
            "Sample statistics do not represent the "
            "entire Flipkart marketplace."
        ]
    }

    with SUMMARY_FILE.open(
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


# ==================================================
# 18. MAIN WORKFLOW
# ==================================================

def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("FLIPKART QUALITY AND BUSINESS ANALYSIS")
    print("=" * 65)

    REPORT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    CHART_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\nSTEP 1: Loading Datasets")

    original = load_dataset()

    labels = load_source_sentiment()

    print("\nSTEP 2: Dataset Profiling")

    generate_dataset_profile(original)

    missing = analyze_missing_values(
        original
    )

    print("\nSTEP 3: Data Quality Checks")

    quality = analyze_data_quality(
        original,
        labels
    )

    print(
        quality.to_string(index=False)
    )

    critical_failures = quality[
        quality["severity"].eq("Critical")
        & quality["issue_count"].gt(0)
    ]

    if not critical_failures.empty:

        raise ValueError(
            "Critical quality checks failed. "
            "Review data_quality_checks.csv."
        )

    print("\nSTEP 4: Preparing Analysis Data")

    data = prepare_analysis_data(
        original,
        labels
    )

    print("\nSTEP 5: Business Analysis")

    ratings = analyze_ratings(data)

    sentiment = analyze_sentiment(data)

    categories = analyze_categories(data)

    brands = analyze_brands(data)

    products = analyze_products(data)

    analyze_review_length(data)

    analyze_prices(data)

    analyze_source_sentiment(data)

    agreement = analyze_sentiment_agreement(
        data
    )

    print("\nSTEP 6: Generating Charts")

    generate_charts(
        ratings,
        sentiment,
        categories,
        brands,
        products,
        missing
    )

    print("\nSTEP 7: Generating Quality Summary")

    summary = generate_summary(
        original,
        data,
        quality,
        agreement
    )

    print("\n" + "=" * 65)
    print("FINAL FLIPKART ANALYSIS SUMMARY")
    print("=" * 65)

    for key, value in summary.items():

        if isinstance(value, (list, dict)):

            continue

        print(
            key.replace("_", " ").title(),
            ":",
            value
        )

    print("\nCATEGORY PERFORMANCE")

    print(
        categories.to_string(index=False)
    )

    print("\nTOP 10 BRANDS BY REVIEW VOLUME")

    print(
        brands.head(10).to_string(index=False)
    )

    print("\nSENTIMENT AGREEMENT")

    print(
        json.dumps(agreement, indent=4)
    )

    print("\n" + "=" * 65)
    print("FLIPKART ANALYSIS COMPLETED")
    print("=" * 65)

    print("Reports:", REPORT_DIRECTORY)
    print("Charts:", CHART_DIRECTORY)
    print("Summary:", SUMMARY_FILE)

    print("\nOriginal dataset unchanged.")


if __name__ == "__main__":
    main()

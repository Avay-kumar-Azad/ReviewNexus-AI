
"""
ReviewNexus AI
Day 4 - Combined Dataset Quality and EDA

Analyze Amazon and Flipkart staging datasets
without modifying the original source records.
"""

import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    ROOT / "data" / "raw" / "combined"
    / "reviewnexus_combined_reviews.csv"
)

INTEGRATION_REPORT = (
    ROOT / "reports" / "combined"
    / "combined_integration_report.json"
)

REPORTS = (
    ROOT / "reports" / "combined" / "eda"
)

CHARTS = REPORTS / "charts"

SUMMARY_FILE = (
    REPORTS / "combined_quality_summary.json"
)

PLATFORMS = ["Amazon", "Flipkart"]

SENTIMENT_CLASSES = [
    "Positive",
    "Neutral",
    "Negative",
    "Unclassified"
]

PLATFORM_COLORS = {
    "Amazon": "#FF9900",
    "Flipkart": "#2874F0"
}

SENTIMENT_COLORS = {
    "Positive": "#22C55E",
    "Negative": "#EF4444",
    "Neutral": "#EAB308",
    "Unclassified": "#94A3B8"
}

REQUIRED_FIELDS = [
    "review_id",
    "platform",
    "product_id",
    "product_name",
    "category",
    "review_text",
    "rating"
]

FLIPKART_UNAVAILABLE = [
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


# ==================================================
# 2. HELPER FUNCTIONS
# ==================================================

def percentage(part, total):

    return (
        round(float(part) / float(total) * 100, 2)
        if total else 0.0
    )


def missing_mask(series):

    return (
        series.isna()
        | series.astype("string")
        .str.strip()
        .eq("")
        .fillna(False)
    )


def checksum(path):

    sha256 = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            sha256.update(block)

    return sha256.hexdigest()


def export_report(data, filename):

    data.to_csv(
        REPORTS / filename,
        index=False,
        encoding="utf-8-sig"
    )

    print("Generated:", filename)


def save_chart(fig, filename):

    fig.tight_layout()

    fig.savefig(
        CHARTS / filename,
        dpi=160,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)

    print("Generated chart:", filename)


# ==================================================
# 3. LOAD AND VERIFY DATASET
# ==================================================

def load_dataset():

    if not INPUT_FILE.is_file():

        raise FileNotFoundError(INPUT_FILE)

    with INTEGRATION_REPORT.open(
        "r", encoding="utf-8"
    ) as file:

        integration = json.load(file)

    if checksum(INPUT_FILE) != integration["sha256"]:

        raise ValueError(
            "Combined dataset checksum mismatch."
        )

    data = pd.read_csv(
        INPUT_FILE,
        low_memory=False,
        keep_default_na=False,
        na_values=[""],
        dtype={
            "review_id": "string",
            "product_id": "string",
            "customer_id": "string",
            "product_asin": "string"
        }
    )

    if data.empty:

        raise ValueError("Dataset is empty.")

    if len(data.columns) != 22:

        raise ValueError("Expected 22 columns.")

    if len(data) != integration["combined_reviews"]:

        raise ValueError("Unexpected row count.")

    if not set(REQUIRED_FIELDS).issubset(
        data.columns
    ):

        raise ValueError(
            "Required columns are missing."
        )

    print("Combined dataset loaded.")
    print("Rows:", f"{len(data):,}")
    print("Columns:", len(data.columns))
    print("Checksum verification: PASS")

    return data


# ==================================================
# 4. DATASET PROFILE
# ==================================================

def generate_profile(data):

    records = []

    for column in data.columns:

        missing = int(
            missing_mask(data[column]).sum()
        )

        records.append({
            "column_name": column,
            "data_type": str(data[column].dtype),
            "total_records": len(data),
            "missing_values": missing,
            "available_values": len(data) - missing,
            "missing_percentage": percentage(
                missing, len(data)
            ),
            "unique_values": int(
                data[column].nunique()
            )
        })

    report = pd.DataFrame(records)

    export_report(
        report,
        "dataset_profile.csv"
    )

    return report


# ==================================================
# 5. PLATFORM-SPECIFIC MISSING VALUES
# ==================================================

def analyze_missing_values(data):

    records = []

    for platform in PLATFORMS:

        subset = data[
            data["platform"] == platform
        ]

        for column in data.columns:

            missing = int(
                missing_mask(subset[column]).sum()
            )

            expected = (
                platform == "Flipkart"
                and column in FLIPKART_UNAVAILABLE
            )

            if expected:

                status = "Expected source limitation"

            elif missing == 0:

                status = "Complete"

            elif column in REQUIRED_FIELDS:

                status = "Requires ETL review"

            else:

                status = "Optional field missing"

            records.append({
                "platform": platform,
                "column_name": column,
                "total_reviews": len(subset),
                "missing_values": missing,
                "missing_percentage": percentage(
                    missing, len(subset)
                ),
                "expected_unavailable": expected,
                "status": status
            })

    report = pd.DataFrame(records)

    export_report(
        report,
        "missing_values_by_platform.csv"
    )

    return report


# ==================================================
# 6. DATA QUALITY ANALYSIS
# ==================================================

def analyze_quality(data):

    records = []

    def add_check(platform, name, count, severity):

        records.append({
            "platform": platform,
            "quality_check": name,
            "issue_count": int(count),
            "severity": severity,
            "status": (
                "PASS" if count == 0
                else "REVIEW"
            )
        })

    add_check(
        "Combined",
        "Duplicate review IDs",
        data["review_id"].duplicated().sum(),
        "Critical"
    )

    add_check(
        "Combined",
        "Invalid platform values",
        (~data["platform"].isin(PLATFORMS)).sum(),
        "Critical"
    )

    for platform in PLATFORMS:

        subset = data[
            data["platform"] == platform
        ]

        for column in REQUIRED_FIELDS:

            add_check(
                platform,
                f"Missing {column}",
                missing_mask(subset[column]).sum(),
                "ETL Review"
            )

        ratings = pd.to_numeric(
            subset["rating"],
            errors="coerce"
        )

        valid_ratings = (
            ratings.between(1, 5)
            & ratings.mod(1).eq(0)
        ).fillna(False)

        add_check(
            platform,
            "Invalid or missing ratings",
            (~valid_ratings).sum(),
            "ETL Review"
        )

        prices = pd.to_numeric(
            subset["product_price"],
            errors="coerce"
        )

        invalid_prices = (
            ~missing_mask(subset["product_price"])
            & (
                prices.isna()
                | ~np.isfinite(prices)
                | prices.lt(0)
            )
        ).fillna(False)

        add_check(
            platform,
            "Invalid available prices",
            invalid_prices.sum(),
            "ETL Review"
        )

        add_check(
            platform,
            "Missing brand values",
            missing_mask(subset["brand"]).sum(),
            "Warning"
        )

        if platform == "Amazon":

            dates = pd.to_datetime(
                subset["review_date"],
                errors="coerce",
                format="mixed",
                utc=True
            )

            today = pd.Timestamp.now(
                tz="UTC"
            ).normalize()

            invalid_dates = (
                dates.isna()
                | dates.gt(today)
            )

            add_check(
                platform,
                "Invalid or missing review dates",
                invalid_dates.sum(),
                "ETL Review"
            )

        else:

            for column in FLIPKART_UNAVAILABLE:

                add_check(
                    platform,
                    f"Unexpected populated {column}",
                    (~missing_mask(
                        subset[column]
                    )).sum(),
                    "Warning"
                )

    report = pd.DataFrame(records)

    export_report(
        report,
        "data_quality_checks.csv"
    )

    return report


# ==================================================
# 7. DUPLICATE ANALYSIS
# ==================================================

def analyze_duplicates(data):

    records = []

    for platform in PLATFORMS:

        subset = data[
            data["platform"] == platform
        ]

        if platform == "Amazon":

            fields = [
                "product_id",
                "product_asin",
                "customer_id",
                "review_timestamp",
                "review_title",
                "review_text",
                "rating"
            ]

        else:

            fields = [
                "product_id",
                "review_title",
                "review_text",
                "rating"
            ]

        potential_duplicates = int(
            subset.duplicated(
                subset=fields
            ).sum()
        )

        records.append({
            "platform": platform,
            "total_reviews": len(subset),
            "duplicate_review_ids": int(
                subset["review_id"]
                .duplicated().sum()
            ),
            "potential_duplicate_feedback": (
                potential_duplicates
            ),
            "potential_duplicate_percentage": (
                percentage(
                    potential_duplicates,
                    len(subset)
                )
            ),
            "action": "Review before removal"
        })

    report = pd.DataFrame(records)

    export_report(
        report,
        "duplicate_analysis.csv"
    )

    return report


# ==================================================
# 8. PREPARE TEMPORARY ANALYSIS DATA
# ==================================================

def prepare_analysis_data(original):

    data = original.copy()

    data["rating"] = pd.to_numeric(
        data["rating"],
        errors="coerce"
    )

    valid_ratings = (
        data["rating"].between(1, 5)
        & data["rating"].mod(1).eq(0)
    ).fillna(False)

    data.loc[
        ~valid_ratings, "rating"
    ] = np.nan

    data["product_price"] = pd.to_numeric(
        data["product_price"],
        errors="coerce"
    )

    valid_prices = (
        np.isfinite(data["product_price"])
        & data["product_price"].ge(0)
    ).fillna(False)

    data.loc[
        ~valid_prices, "product_price"
    ] = np.nan

    data["review_date"] = pd.to_datetime(
        data["review_date"],
        errors="coerce",
        format="mixed",
        utc=True
    )

    today = pd.Timestamp.now(
        tz="UTC"
    ).normalize()

    data.loc[
        data["review_date"].gt(today),
        "review_date"
    ] = pd.NaT

    # Rating-based sentiment proxy.
    # This is not a machine learning prediction.

    data["sentiment"] = np.select(
        [
            data["rating"].ge(4).fillna(False),
            data["rating"].eq(3).fillna(False),
            data["rating"].le(2).fillna(False)
        ],
        [
            "Positive",
            "Neutral",
            "Negative"
        ],
        default="Unclassified"
    )

    for column in [
        "brand",
        "category",
        "product_name"
    ]:

        data[column] = (
            data[column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
            .fillna("Unknown")
        )

    text = (
        data["review_text"]
        .fillna("")
        .astype(str)
    )

    data["review_word_count"] = (
        text.str.split().str.len()
    )

    data["review_character_count"] = (
        text.str.len()
    )

    data["positive_flag"] = (
        data["sentiment"]
        .eq("Positive").astype(int)
    )

    data["negative_flag"] = (
        data["sentiment"]
        .eq("Negative").astype(int)
    )

    data["neutral_flag"] = (
        data["sentiment"]
        .eq("Neutral").astype(int)
    )

    return data


# ==================================================
# 9. COMMON BUSINESS METRICS ENGINE
# ==================================================

def group_performance(data, group_columns):

    report = (
        data.groupby(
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


# ==================================================
# 10. PLATFORM COMPARISON
# ==================================================

def analyze_platforms(data):

    report = group_performance(
        data, ["platform"]
    )

    product_counts = (
        data.groupby("platform")["product_id"]
        .nunique()
    )

    report["unique_products"] = (
        report["platform"].map(product_counts)
    )

    report["sample_share_percentage"] = (
        report["total_reviews"]
        / len(data) * 100
    ).round(2)

    export_report(
        report,
        "platform_comparison.csv"
    )

    return report


# ==================================================
# 11. RATING DISTRIBUTION
# ==================================================

def analyze_ratings(data):

    records = []

    for platform in PLATFORMS:

        subset = data[
            data["platform"] == platform
        ]

        counts = (
            subset["rating"]
            .value_counts()
            .reindex([1, 2, 3, 4, 5], fill_value=0)
        )

        valid = int(
            subset["rating"].notna().sum()
        )

        for rating, count in counts.items():

            records.append({
                "platform": platform,
                "rating": int(rating),
                "review_count": int(count),
                "percentage": percentage(
                    count, valid
                )
            })

    report = pd.DataFrame(records)

    export_report(
        report,
        "rating_distribution.csv"
    )

    return report


# ==================================================
# 12. SENTIMENT DISTRIBUTION
# ==================================================

def analyze_sentiment(data):

    records = []

    for platform in PLATFORMS:

        subset = data[
            data["platform"] == platform
        ]

        counts = (
            subset["sentiment"]
            .value_counts()
            .reindex(
                SENTIMENT_CLASSES,
                fill_value=0
            )
        )

        for sentiment, count in counts.items():

            records.append({
                "platform": platform,
                "sentiment": sentiment,
                "review_count": int(count),
                "percentage": percentage(
                    count, len(subset)
                )
            })

    report = pd.DataFrame(records)

    export_report(
        report,
        "sentiment_distribution.csv"
    )

    return report


# ==================================================
# 13. CATEGORY, BRAND AND PRODUCT ANALYSIS
# ==================================================

def analyze_business_groups(data):

    categories = group_performance(
        data,
        ["platform", "category"]
    )

    brands = group_performance(
        data,
        ["platform", "brand"]
    )

    products = group_performance(
        data,
        ["platform", "product_id"]
    )

    names = (
        data.groupby(
            ["platform", "product_id"],
            dropna=False
        )["product_name"]
        .first()
        .reset_index()
    )

    products = products.merge(
        names,
        on=["platform", "product_id"],
        how="left",
        validate="one_to_one"
    )

    export_report(
        categories,
        "category_performance.csv"
    )

    export_report(
        brands,
        "brand_performance.csv"
    )

    export_report(
        products,
        "product_performance.csv"
    )

    return categories, brands, products


# ==================================================
# 14. MONTHLY REVIEW TRENDS
# ==================================================

def analyze_monthly_trends(data):

    # Only Amazon has source review dates.

    dated = data[
        data["platform"].eq("Amazon")
        & data["review_date"].notna()
    ].copy()

    dated["month"] = (
        dated["review_date"]
        .dt.strftime("%Y-%m")
    )

    report = group_performance(
        dated,
        ["platform", "month"]
    )

    report = report.sort_values("month")

    export_report(
        report,
        "monthly_review_trends.csv"
    )

    return report


# ==================================================
# 15. REVIEW LENGTH ANALYSIS
# ==================================================

def analyze_review_length(data):

    report = (
        data.groupby(
            ["platform", "sentiment"]
        )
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
# 16. PLATFORM-SPECIFIC PRICE ANALYSIS
# ==================================================

def analyze_prices(data):

    records = []

    for platform in PLATFORMS:

        subset = data[
            data["platform"] == platform
        ]

        product_prices = (
            subset.groupby("product_id")[
                "product_price"
            ]
            .median()
            .dropna()
        )

        records.append({
            "platform": platform,
            "unique_products": int(
                subset["product_id"].nunique()
            ),
            "products_with_price": len(
                product_prices
            ),
            "minimum_price": product_prices.min(),
            "maximum_price": product_prices.max(),
            "average_price": product_prices.mean(),
            "median_price": product_prices.median(),
            "currency_status": "Not verified"
        })

    report = pd.DataFrame(records).round(2)

    export_report(
        report,
        "price_analysis.csv"
    )

    return report


# ==================================================
# 17. VERIFIED PURCHASE ANALYSIS
# ==================================================

def analyze_verified_purchase(data):

    amazon = data[
        data["platform"] == "Amazon"
    ].copy()

    status = (
        amazon["verified_purchase"]
        .astype("string")
        .str.strip()
        .str.lower()
        .map({
            "true": "Verified",
            "false": "Not Verified",
            "1": "Verified",
            "0": "Not Verified",
            "1.0": "Verified",
            "0.0": "Not Verified"
        })
        .fillna("Unknown")
    )

    amazon["purchase_status"] = status

    report = group_performance(
        amazon,
        ["platform", "purchase_status"]
    )

    export_report(
        report,
        "verified_purchase_analysis.csv"
    )

    return report


# ==================================================
# 18. ETL ISSUE REGISTER
# ==================================================

def generate_etl_issue_register(
    quality,
    duplicates
):

    records = []

    issues = quality[
        quality["issue_count"] > 0
    ]

    for _, row in issues.iterrows():

        records.append({
            "platform": row["platform"],
            "issue": row["quality_check"],
            "affected_count": int(
                row["issue_count"]
            ),
            "priority": row["severity"],
            "action": (
                "Investigate and define "
                "appropriate ETL rule"
            ),
            "status": "Pending"
        })

    for _, row in duplicates.iterrows():

        count = int(
            row["potential_duplicate_feedback"]
        )

        if count:

            records.append({
                "platform": row["platform"],
                "issue": "Potential duplicate feedback",
                "affected_count": count,
                "priority": "ETL Review",
                "action": (
                    "Inspect duplicates before removal"
                ),
                "status": "Pending"
            })

    planned_issues = [
        (
            "Combined",
            "Category harmonization",
            "Map source categories to common taxonomy"
        ),
        (
            "Combined",
            "Brand normalization",
            "Validate aliases and inferred brands"
        ),
        (
            "Combined",
            "Cross-platform product matching",
            "Match product models using reliable evidence"
        ),
        (
            "Combined",
            "Price currency verification",
            "Keep prices platform-specific until verified"
        ),
        (
            "Flipkart",
            "Unavailable source fields",
            "Preserve expected NULL values"
        ),
        (
            "Combined",
            "Sentiment label strategy",
            "Keep source labels separate from rating labels"
        ),
        (
            "Combined",
            "Dataset licensing",
            "Maintain local-use restrictions pending clearance"
        )
    ]

    for platform, issue, action in planned_issues:

        records.append({
            "platform": platform,
            "issue": issue,
            "affected_count": pd.NA,
            "priority": "Planned",
            "action": action,
            "status": "Pending"
        })

    report = pd.DataFrame(records)

    export_report(
        report,
        "etl_issue_register.csv"
    )

    return report


# ==================================================
# 19. GENERATE EDA CHARTS
# ==================================================

def generate_charts(
    platforms,
    ratings,
    sentiment,
    categories,
    brands,
    products,
    monthly,
    missing
):

    # Chart 1: Platform review distribution

    fig, ax = plt.subplots(figsize=(8, 5))

    bars = ax.bar(
        platforms["platform"],
        platforms["total_reviews"],
        color=[
            PLATFORM_COLORS[p]
            for p in platforms["platform"]
        ]
    )

    ax.bar_label(bars, padding=4)
    ax.margins(y=0.15)
    ax.set_title("Sample Review Volume by Platform")
    ax.set_ylabel("Reviews")

    save_chart(
        fig,
        "platform_distribution.png"
    )

    # Chart 2: Average rating comparison

    fig, ax = plt.subplots(figsize=(8, 5))

    bars = ax.bar(
        platforms["platform"],
        platforms["average_rating"],
        color=[
            PLATFORM_COLORS[p]
            for p in platforms["platform"]
        ]
    )

    ax.bar_label(bars, fmt="%.2f", padding=4)
    ax.set_ylim(0, 5.5)
    ax.set_ylabel("Average Rating")
    ax.set_title("Amazon vs Flipkart Sample Ratings")

    save_chart(
        fig,
        "average_rating_comparison.png"
    )

    # Chart 3: Rating distribution comparison

    pivot = ratings.pivot(
        index="rating",
        columns="platform",
        values="percentage"
    ).reindex(columns=PLATFORMS)

    fig, ax = plt.subplots(figsize=(10, 5))

    pivot.plot(
        kind="bar",
        ax=ax,
        color=[
            PLATFORM_COLORS[p]
            for p in PLATFORMS
        ]
    )

    ax.set_title("Rating Distribution by Platform")
    ax.set_ylabel("Valid Ratings (%)")
    ax.set_xlabel("Rating")
    ax.tick_params(axis="x", rotation=0)

    save_chart(
        fig,
        "rating_distribution.png"
    )

    # Chart 4: Sentiment comparison

    pivot = sentiment.pivot(
        index="platform",
        columns="sentiment",
        values="percentage"
    ).reindex(
        index=PLATFORMS,
        columns=SENTIMENT_CLASSES
    ).fillna(0)

    fig, ax = plt.subplots(figsize=(10, 5))

    pivot.plot(
        kind="barh",
        stacked=True,
        ax=ax,
        color=[
            SENTIMENT_COLORS[s]
            for s in SENTIMENT_CLASSES
        ]
    )

    ax.set_xlim(0, 100.1)
    ax.set_xlabel("Reviews (%)")
    ax.set_title("Rating-Based Sentiment Comparison")
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.15),
        ncol=4
    )

    save_chart(
        fig,
        "sentiment_comparison.png"
    )

    # Chart 5: Source category review volume

    chart_data = (
        categories.nlargest(10, "total_reviews")
        .sort_values("total_reviews")
        .copy()
    )

    labels = (
        chart_data["platform"]
        + " | "
        + chart_data["category"].astype(str)
    )

    fig, ax = plt.subplots(figsize=(11, 6))

    ax.barh(
        labels.str.slice(0, 65),
        chart_data["total_reviews"],
        color=[
            PLATFORM_COLORS[p]
            for p in chart_data["platform"]
        ]
    )

    ax.set_title("Top Source Categories by Review Volume")
    ax.set_xlabel("Reviews")

    save_chart(
        fig,
        "category_performance.png"
    )

    # Chart 6: Top brands

    chart_data = (
        brands[brands["brand"] != "Unknown"]
        .nlargest(10, "total_reviews")
        .sort_values("total_reviews")
    )

    fig, ax = plt.subplots(figsize=(11, 6))

    if chart_data.empty:

        ax.text(
            0.5, 0.5,
            "No available brand data",
            ha="center",
            transform=ax.transAxes
        )

    else:

        labels = (
            chart_data["platform"]
            + " | "
            + chart_data["brand"].astype(str)
        )

        ax.barh(
            labels.str.slice(0, 65),
            chart_data["total_reviews"],
            color=[
                PLATFORM_COLORS[p]
                for p in chart_data["platform"]
            ]
        )

    ax.set_title("Top Brands by Sample Review Volume")
    ax.set_xlabel("Reviews")

    save_chart(
        fig,
        "brand_performance.png"
    )

    # Chart 7: Amazon monthly review trends

    fig, ax = plt.subplots(figsize=(12, 5))

    if monthly.empty:

        ax.text(
            0.5, 0.5,
            "No valid review dates",
            ha="center",
            transform=ax.transAxes
        )

    else:

        dates = pd.to_datetime(
            monthly["month"],
            format="%Y-%m"
        )

        ax.plot(
            dates,
            monthly["total_reviews"],
            color="#FF9900",
            linewidth=2
        )

    ax.set_title("Amazon Historical Review Trends")
    ax.set_ylabel("Reviews")
    ax.grid(alpha=0.2)

    save_chart(
        fig,
        "monthly_review_trends.png"
    )

    # Chart 8: Missing values heatmap

    matrix = missing.pivot(
        index="column_name",
        columns="platform",
        values="missing_percentage"
    ).reindex(columns=PLATFORMS)

    fig, ax = plt.subplots(figsize=(8, 11))

    image = ax.imshow(
        matrix.to_numpy(dtype=float),
        cmap="YlOrRd",
        aspect="auto",
        vmin=0,
        vmax=100
    )

    ax.set_xticks(range(len(PLATFORMS)))
    ax.set_xticklabels(PLATFORMS)

    ax.set_yticks(range(len(matrix.index)))
    ax.set_yticklabels(matrix.index)

    fig.colorbar(
        image,
        ax=ax,
        label="Missing Values (%)"
    )

    ax.set_title("Field Availability by Platform")

    save_chart(
        fig,
        "missing_values_heatmap.png"
    )


# ==================================================
# 20. QUALITY SUMMARY
# ==================================================

def generate_summary(
    original,
    data,
    quality,
    duplicates,
    issues
):

    valid_ratings = int(
        data["rating"].notna().sum()
    )

    positive = int(
        data["positive_flag"].sum()
    )

    negative = int(
        data["negative_flag"].sum()
    )

    neutral = int(
        data["neutral_flag"].sum()
    )

    completeness = {}

    for platform in PLATFORMS:

        subset = original[
            original["platform"] == platform
        ]

        available_columns = [
            column
            for column in original.columns
            if not (
                platform == "Flipkart"
                and column in FLIPKART_UNAVAILABLE
            )
        ]

        total_cells = (
            len(subset) * len(available_columns)
        )

        missing_cells = sum(
            int(missing_mask(subset[c]).sum())
            for c in available_columns
        )

        completeness[platform] = percentage(
            total_cells - missing_cells,
            total_cells
        )

    critical = quality[
        quality["severity"].eq("Critical")
        & quality["issue_count"].gt(0)
    ]

    summary = {
        "project": "ReviewNexus AI",

        "generated_at_utc": (
            datetime.now(timezone.utc).isoformat()
        ),

        "total_reviews": len(original),

        "total_columns": len(original.columns),

        "platform_distribution": {
            str(platform): int(count)
            for platform, count
            in original["platform"]
            .value_counts().items()
        },

        "unique_review_ids": int(
            original["review_id"].nunique()
        ),

        "duplicate_review_ids": int(
            original["review_id"].duplicated().sum()
        ),

        "platform_product_pairs": int(
            original[["platform", "product_id"]]
            .dropna()
            .drop_duplicates()
            .shape[0]
        ),

        "valid_ratings": valid_ratings,

        "average_rating": (
            round(float(data["rating"].mean()), 2)
            if valid_ratings else None
        ),

        "positive_reviews": positive,

        "negative_reviews": negative,

        "neutral_reviews": neutral,

        "unclassified_reviews": (
            len(data) - positive - negative - neutral
        ),

        "customer_satisfaction_percentage": (
            percentage(positive, valid_ratings)
            if valid_ratings else None
        ),

        "available_field_completeness": (
            completeness
        ),

        "potential_duplicate_feedback": int(
            duplicates[
                "potential_duplicate_feedback"
            ].sum()
        ),

        "critical_checks_failed": len(critical),

        "etl_issue_register_entries": len(issues),

        "source_dataset_unchanged": True,

        "final_etl_completed": False,

        "limitations": [
            "Platform samples are not representative "
            "of entire marketplaces.",
            "Category and brand harmonization is pending.",
            "Sentiment is rating-based, not ML-predicted.",
            "Flipkart review dates are unavailable.",
            "Price currencies are not verified.",
            "Potential duplicates require investigation.",
            "Completeness does not establish accuracy.",
            "Licensing clearance remains pending."
        ]
    }

    with SUMMARY_FILE.open(
        "w", encoding="utf-8"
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
# 21. MAIN WORKFLOW
# ==================================================

def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("COMBINED DATASET QUALITY AND EDA")
    print("=" * 65)

    REPORTS.mkdir(
        parents=True,
        exist_ok=True
    )

    CHARTS.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\nSTEP 1: Loading Combined Dataset")

    original = load_dataset()

    original_checksum = checksum(INPUT_FILE)

    print("\nSTEP 2: Dataset Profiling")

    generate_profile(original)

    missing = analyze_missing_values(original)

    print("\nSTEP 3: Quality and Duplicate Analysis")

    quality = analyze_quality(original)

    duplicates = analyze_duplicates(original)

    print(quality.to_string(index=False))

    critical = quality[
        quality["severity"].eq("Critical")
        & quality["issue_count"].gt(0)
    ]

    if not critical.empty:

        raise ValueError(
            "Critical structural issues detected. "
            "Inspect data_quality_checks.csv."
        )

    print("\nSTEP 4: Preparing Analysis Data")

    data = prepare_analysis_data(original)

    print("\nSTEP 5: Business Analysis")

    platforms = analyze_platforms(data)

    ratings = analyze_ratings(data)

    sentiment = analyze_sentiment(data)

    categories, brands, products = (
        analyze_business_groups(data)
    )

    monthly = analyze_monthly_trends(data)

    analyze_review_length(data)

    analyze_prices(data)

    analyze_verified_purchase(data)

    print("\nSTEP 6: Generating ETL Issue Register")

    issues = generate_etl_issue_register(
        quality,
        duplicates
    )

    print("\nSTEP 7: Generating Charts")

    generate_charts(
        platforms,
        ratings,
        sentiment,
        categories,
        brands,
        products,
        monthly,
        missing
    )

    if checksum(INPUT_FILE) != original_checksum:

        raise RuntimeError(
            "Original dataset has changed."
        )

    print("\nSTEP 8: Generating Quality Summary")

    summary = generate_summary(
        original,
        data,
        quality,
        duplicates,
        issues
    )

    print("\n" + "=" * 65)
    print("FINAL COMBINED EDA SUMMARY")
    print("=" * 65)

    for key, value in summary.items():

        if isinstance(value, (list, dict)):

            continue

        print(
            key.replace("_", " ").title(),
            ":",
            value
        )

    print("\nPLATFORM COMPARISON")

    print(
        platforms.to_string(index=False)
    )

    print("\nAVAILABLE FIELD COMPLETENESS")

    print(
        json.dumps(
            summary["available_field_completeness"],
            indent=4
        )
    )

    print("\nPOTENTIAL DUPLICATE ANALYSIS")

    print(
        duplicates.to_string(index=False)
    )

    print("\nGENERATED OUTPUT")

    print(
        "CSV Reports:",
        len(list(REPORTS.glob("*.csv")))
    )

    print(
        "PNG Charts:",
        len(list(CHARTS.glob("*.png")))
    )

    print("JSON Summary:", SUMMARY_FILE)

    print("\n" + "=" * 65)
    print("COMBINED DATASET EDA COMPLETED")
    print("=" * 65)

    print("Original dataset unchanged.")
    print("Final ETL cleaning is pending.")


if __name__ == "__main__":
    main()

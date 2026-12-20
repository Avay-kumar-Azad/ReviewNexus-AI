
"""
ReviewNexus AI
Day 4 - Final Flipkart Dataset Verification
"""

import hashlib
import json
from pathlib import Path

import pandas as pd
import numpy as np


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

FLIPKART = ROOT / "data" / "raw" / "flipkart"
AMAZON = ROOT / "data" / "raw" / "amazon"
REPORTS = ROOT / "reports" / "flipkart"

TARGET_REVIEWS = 20000

EXPECTED_FILES = [
    "flipkart_reviews_original.csv",
    "flipkart_collection_report.json",
    "flipkart_electronics_reviews.csv",
    "flipkart_sampled_reviews.csv",
    "flipkart_sampling_report.json",
    "flipkart_category_distribution.csv",
    "flipkart_unclassified_products.csv",
    "flipkart_reviews.csv",
    "flipkart_standardization_report.json",
    "flipkart_source_sentiment.csv",
    "flipkart_brand_distribution.csv"
]

EXPECTED_REPORTS = [
    "dataset_profile.csv",
    "missing_values.csv",
    "data_quality_checks.csv",
    "rating_distribution.csv",
    "sentiment_distribution.csv",
    "category_performance.csv",
    "brand_performance.csv",
    "product_performance.csv",
    "review_length_analysis.csv",
    "price_analysis.csv",
    "source_sentiment_distribution.csv",
    "sentiment_agreement.csv"
]

EXPECTED_CHARTS = [
    "rating_distribution.png",
    "sentiment_distribution.png",
    "category_performance.png",
    "top_brands.png",
    "top_products.png",
    "missing_values.png"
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

REQUIRED_COLUMNS = [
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

RESULTS = []


# ==================================================
# 2. VERIFICATION HELPERS
# ==================================================

def check(name, condition):

    passed = bool(condition)

    RESULTS.append({
        "check": name,
        "passed": passed
    })

    status = "PASS" if passed else "FAIL"

    print(f"[{status}] {name}")

    return passed


def read_json(path):

    with path.open("r", encoding="utf-8") as file:

        return json.load(file)


def checksum(path):

    sha256 = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            sha256.update(block)

    return sha256.hexdigest()


def file_available(path):

    return path.is_file() and path.stat().st_size > 0


def missing_mask(series):

    return (
        series.isna()
        | series.astype("string")
        .str.strip()
        .eq("")
        .fillna(False)
    )


# ==================================================
# 3. VERIFY FILES AND REPORTS
# ==================================================

def verify_files():

    print("\nSECTION 1: FILE VERIFICATION")
    print("-" * 65)

    raw_files_ok = check(
        "All 11 Flipkart dataset files available",
        all(
            file_available(FLIPKART / filename)
            for filename in EXPECTED_FILES
        )
    )

    reports_ok = check(
        "All 12 CSV analysis reports available",
        all(
            file_available(REPORTS / filename)
            for filename in EXPECTED_REPORTS
        )
    )

    charts_ok = check(
        "All six PNG charts available",
        all(
            file_available(
                REPORTS / "charts" / filename
            )
            for filename in EXPECTED_CHARTS
        )
    )

    summary_ok = check(
        "Quality summary JSON available",
        file_available(
            REPORTS / "flipkart_quality_summary.json"
        )
    )

    amazon_ok = check(
        "Amazon standardized dataset available",
        file_available(
            AMAZON / "amazon_reviews.csv"
        )
    )

    if not all([
        raw_files_ok,
        reports_ok,
        charts_ok,
        summary_ok,
        amazon_ok
    ]):

        raise FileNotFoundError(
            "Required dataset or report files are missing."
        )


# ==================================================
# 4. LOAD DATASETS
# ==================================================

def load_datasets():

    original = pd.read_csv(
        FLIPKART / "flipkart_reviews_original.csv",
        low_memory=False
    )

    eligible = pd.read_csv(
        FLIPKART / "flipkart_electronics_reviews.csv",
        low_memory=False
    )

    sampled = pd.read_csv(
        FLIPKART / "flipkart_sampled_reviews.csv",
        low_memory=False
    )

    flipkart = pd.read_csv(
        FLIPKART / "flipkart_reviews.csv",
        low_memory=False
    )

    amazon = pd.read_csv(
        AMAZON / "amazon_reviews.csv",
        low_memory=False
    )

    sentiment = pd.read_csv(
        FLIPKART / "flipkart_source_sentiment.csv"
    )

    return (
        original,
        eligible,
        sampled,
        flipkart,
        amazon,
        sentiment
    )


# ==================================================
# 5. VERIFY SOURCE INTEGRITY
# ==================================================

def verify_source(original, eligible, sampled):

    print("\nSECTION 2: SOURCE INTEGRITY")
    print("-" * 65)

    collection = read_json(
        FLIPKART / "flipkart_collection_report.json"
    )

    sampling = read_json(
        FLIPKART / "flipkart_sampling_report.json"
    )

    check(
        "Original dataset row count matches report",
        len(original) == collection["total_rows"]
    )

    check(
        "Original dataset checksum unchanged",
        checksum(
            FLIPKART / "flipkart_reviews_original.csv"
        ) == collection["sha256"]
    )

    check(
        "Eligible review count matches sampling report",
        len(eligible) == sampling["eligible_reviews"]
    )

    check(
        "Sample count matches sampling report",
        len(sampled) == sampling["sampled_reviews"]
    )

    check(
        "Sample size follows collection target",
        len(sampled) > 0
        and len(sampled) == min(
            TARGET_REVIEWS, len(eligible)
        )
    )

    check(
        "Sampled source rows are unique",
        sampled["source_row_number"].is_unique
    )

    check(
        "Sampled rows belong to eligible dataset",
        sampled["source_row_number"]
        .isin(eligible["source_row_number"]).all()
    )

    check(
        "Source row numbers within original dataset",
        sampled["source_row_number"]
        .between(1, len(original)).all()
    )


# ==================================================
# 6. VERIFY STANDARDIZED DATASET
# ==================================================

def verify_standardization(sampled, flipkart, amazon):

    print("\nSECTION 3: STANDARDIZATION")
    print("-" * 65)

    check(
        "Standardized dataset contains 22 columns",
        len(flipkart.columns) == 22
    )

    check(
        "Amazon and Flipkart schemas match",
        amazon.columns.tolist()
        == flipkart.columns.tolist()
    )

    check(
        "Standardization preserved all sampled rows",
        len(sampled) == len(flipkart)
    )

    check(
        "Review IDs are unique",
        flipkart["review_id"].is_unique
    )

    expected_ids = set(
        sampled["source_row_number"].apply(
            lambda value: f"FLK{int(value):08d}"
        )
    )

    check(
        "Review IDs match sampled source rows",
        set(flipkart["review_id"]) == expected_ids
    )

    check(
        "Product IDs use expected generated format",
        flipkart["product_id"]
        .astype("string")
        .str.fullmatch(r"FKP_[0-9A-F]{24}")
        .fillna(False).all()
    )

    check(
        "All platform values are Flipkart",
        flipkart["platform"]
        .eq("Flipkart").fillna(False).all()
    )

    check(
        "All required fields contain values",
        all(
            not missing_mask(flipkart[column]).any()
            for column in REQUIRED_COLUMNS
        )
    )

    check(
        "All categories are supported",
        flipkart["category"]
        .isin(SUPPORTED_CATEGORIES).all()
    )

    check(
        "All ratings are valid integers from 1 to 5",
        flipkart["rating"].isin([1, 2, 3, 4, 5]).all()
    )

    check(
        "Unavailable source fields remain empty",
        all(
            missing_mask(flipkart[column]).all()
            for column in UNAVAILABLE_COLUMNS
        )
    )

    available_prices = flipkart.loc[
        ~missing_mask(flipkart["product_price"]),
        "product_price"
    ]

    prices = pd.to_numeric(
        available_prices,
        errors="coerce"
    )

    check(
        "Available prices are finite and non-negative",
        prices.notna().all()
        and np.isfinite(prices).all()
        and prices.ge(0).all()
    )


# ==================================================
# 7. VERIFY SOURCE SENTIMENT
# ==================================================

def verify_sentiment(flipkart, sentiment, sampled):

    print("\nSECTION 4: SOURCE SENTIMENT")
    print("-" * 65)

    check(
        "Source sentiment row count preserved",
        len(sentiment) == len(flipkart)
    )

    check(
        "Source sentiment review IDs are unique",
        sentiment["review_id"].is_unique
    )

    check(
        "Source sentiment IDs match review IDs",
        set(sentiment["review_id"])
        == set(flipkart["review_id"])
    )

    expected = sampled.set_index(
        "source_row_number"
    )["sentiment"].sort_index()

    actual = sentiment.set_index(
        "source_row_number"
    )["source_sentiment"].sort_index()

    check(
        "Original sentiment labels preserved",
        expected.astype("string")
        .equals(actual.astype("string"))
    )


# ==================================================
# 8. VERIFY BUSINESS ANALYSIS
# ==================================================

def verify_analysis(flipkart):

    print("\nSECTION 5: BUSINESS ANALYSIS")
    print("-" * 65)

    quality = pd.read_csv(
        REPORTS / "data_quality_checks.csv"
    )

    summary = read_json(
        REPORTS / "flipkart_quality_summary.json"
    )

    critical = quality[
        quality["severity"] == "Critical"
    ]

    check(
        "All critical quality checks passed",
        not critical.empty
        and critical["issue_count"].eq(0).all()
    )

    check(
        "Quality summary confirms successful validation",
        summary["quality_checks_passed"] is True
        and summary["critical_checks_failed"] == 0
    )

    check(
        "Quality summary row count matches dataset",
        summary["total_reviews"] == len(flipkart)
    )

    ratings = pd.read_csv(
        REPORTS / "rating_distribution.csv"
    )

    actual_ratings = (
        flipkart["rating"].value_counts()
        .reindex([1, 2, 3, 4, 5], fill_value=0)
        .sort_index()
    )

    reported_ratings = (
        ratings.set_index("rating")["review_count"]
        .sort_index()
    )

    check(
        "Rating distribution matches actual dataset",
        actual_ratings.to_dict()
        == reported_ratings.to_dict()
    )

    sentiment = pd.read_csv(
        REPORTS / "sentiment_distribution.csv"
    )

    check(
        "Rating-based sentiment totals reconcile",
        sentiment["review_count"].sum()
        == len(flipkart)
    )

    check(
        "Average rating matches quality summary",
        np.isclose(
            flipkart["rating"].mean(),
            summary["average_rating"],
            atol=0.005001,
            rtol=0
        )
    )

    for filename in [
        "category_performance.csv",
        "brand_performance.csv",
        "product_performance.csv"
    ]:

        report = pd.read_csv(
            REPORTS / filename
        )

        check(
            f"{filename} totals reconcile",
            report["total_reviews"].sum()
            == len(flipkart)
        )


# ==================================================
# 9. VERIFY COMBINED DATASET COMPATIBILITY
# ==================================================

def verify_combined(amazon, flipkart):

    print("\nSECTION 6: COMBINED COMPATIBILITY")
    print("-" * 65)

    combined = pd.concat(
        [amazon, flipkart],
        ignore_index=True
    )

    check(
        "Combined dataset contains 22 columns",
        len(combined.columns) == 22
    )

    check(
        "Combined dataset row counts reconcile",
        len(combined) == len(amazon) + len(flipkart)
    )

    check(
        "Combined review IDs are unique",
        combined["review_id"].is_unique
    )

    check(
        "Only Amazon and Flipkart platforms present",
        set(combined["platform"])
        == {"Amazon", "Flipkart"}
    )

    print("\nPLATFORM DISTRIBUTION")

    print(
        combined["platform"]
        .value_counts()
        .to_string()
    )

    return combined


# ==================================================
# 10. MAIN WORKFLOW
# ==================================================

def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("FINAL FLIPKART DATASET VERIFICATION")
    print("=" * 65)

    verify_files()

    (
        original,
        eligible,
        sampled,
        flipkart,
        amazon,
        sentiment
    ) = load_datasets()

    verify_source(
        original, eligible, sampled
    )

    verify_standardization(
        sampled, flipkart, amazon
    )

    verify_sentiment(
        flipkart, sentiment, sampled
    )

    verify_analysis(flipkart)

    combined = verify_combined(
        amazon, flipkart
    )

    passed = sum(
        item["passed"] for item in RESULTS
    )

    failed = len(RESULTS) - passed

    report = {
        "platform": "Flipkart",
        "total_checks": len(RESULTS),
        "passed_checks": passed,
        "failed_checks": failed,
        "verification_passed": failed == 0,
        "original_flipkart_reviews": len(original),
        "eligible_flipkart_reviews": len(eligible),
        "sampled_flipkart_reviews": len(sampled),
        "final_flipkart_reviews": len(flipkart),
        "amazon_reviews": len(amazon),
        "combined_reviews": len(combined),
        "combined_columns": len(combined.columns),
        "flipkart_target_achieved": (
            len(flipkart) == TARGET_REVIEWS
        ),
        "checks": RESULTS
    }

    output = (
        REPORTS / "flipkart_final_verification.json"
    )

    with output.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4
        )

    print("\n" + "=" * 65)
    print("FINAL VERIFICATION SUMMARY")
    print("=" * 65)

    print("Total Checks:", len(RESULTS))
    print("Passed Checks:", passed)
    print("Failed Checks:", failed)

    print("\nAmazon Reviews:", len(amazon))
    print("Flipkart Reviews:", len(flipkart))
    print("Combined Reviews:", len(combined))
    print("Combined Columns:", len(combined.columns))

    print(
        "Flipkart Target Achieved:",
        report["flipkart_target_achieved"]
    )

    print("\nVerification Report:", output)

    if failed:

        print("\nVERIFICATION FAILED")

        raise SystemExit(1)

    print("\nALL FINAL VERIFICATION CHECKS PASSED")
    print("FLIPKART DATASET VERIFICATION COMPLETED")


if __name__ == "__main__":
    main()

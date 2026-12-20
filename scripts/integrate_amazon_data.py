
"""
ReviewNexus AI
Day 4 - Amazon Reviews and Product Metadata Integration

Source:
Amazon Reviews 2023
McAuley Lab, UC San Diego

Features:
- JSONL dataset loading
- Product metadata integration
- Many-to-one merge validation
- Customer ID pseudonymization
- Timestamp conversion
- Missing value reporting
- CSV export
"""

import json
import hashlib
import pandas as pd

from pathlib import Path


# ==========================================================
# 1. PROJECT CONFIGURATION
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIRECTORY = (
    PROJECT_ROOT / "data" / "raw" / "amazon"
)

OUTPUT_FILE = DATA_DIRECTORY / "amazon_reviews.csv"

REPORT_FILE = (
    DATA_DIRECTORY / "amazon_integration_report.json"
)

DATASETS = [
    {
        "category": "Electronics",
        "review_file": "amazon_electronics_reviews.jsonl",
        "metadata_file": "amazon_electronics_metadata.jsonl",
        "expected_reviews": 20000
    },
    {
        "category": "Cell_Phones_and_Accessories",
        "review_file": "amazon_mobile_reviews.jsonl",
        "metadata_file": "amazon_mobile_metadata.jsonl",
        "expected_reviews": 10000
    }
]

FINAL_COLUMNS = [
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


# ==========================================================
# 2. LOAD JSONL DATA
# ==========================================================

def load_jsonl(filename):

    file_path = DATA_DIRECTORY / filename

    if not file_path.is_file():

        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    data = pd.read_json(
        file_path,
        lines=True,
        convert_dates=False
    )

    if data.empty:
        raise ValueError(f"Empty dataset: {filename}")

    print("Loaded:", filename)
    print("Rows:", f"{len(data):,}")
    print("Columns:", len(data.columns))

    return data


# ==========================================================
# 3. VALIDATE REQUIRED COLUMNS
# ==========================================================

def validate_columns(data, required_columns, name):

    missing_columns = [
        column
        for column in required_columns
        if column not in data.columns
    ]

    if missing_columns:

        raise ValueError(
            f"{name} missing columns: "
            f"{missing_columns}"
        )


# ==========================================================
# 4. EXTRACT BRAND INFORMATION
# ==========================================================

def extract_brand(details):

    if not isinstance(details, dict):
        return pd.NA

    for key, value in details.items():

        normalized_key = str(key).strip().lower()

        if normalized_key in {"brand", "brand name"}:

            if isinstance(value, str):

                value = value.strip()

                if value:
                    return value

    return pd.NA


# ==========================================================
# 5. PSEUDONYMIZE CUSTOMER ID
# ==========================================================

def pseudonymize_customer_id(customer_id):

    if pd.isna(customer_id):
        return pd.NA

    value = str(customer_id).strip()

    if not value:
        return pd.NA

    hashed_id = hashlib.sha256(
        f"ReviewNexus-Amazon:{value}".encode("utf-8")
    ).hexdigest()

    return "AMZC_" + hashed_id


# ==========================================================
# 6. FORMAT PRODUCT CATEGORIES
# ==========================================================

def format_categories(categories):

    if isinstance(categories, list):

        values = [
            str(value).strip()
            for value in categories
            if value is not None and str(value).strip()
        ]

        return " > ".join(values) if values else pd.NA

    if isinstance(categories, str):

        return categories.strip() or pd.NA

    return pd.NA


# ==========================================================
# 7. PREPARE PRODUCT METADATA
# ==========================================================

def prepare_metadata(metadata):

    metadata = metadata.copy()

    validate_columns(
        metadata,
        ["parent_asin", "title"],
        "Product metadata"
    )

    optional_columns = [
        "main_category",
        "details",
        "price",
        "store",
        "average_rating",
        "rating_number",
        "categories"
    ]

    for column in optional_columns:

        if column not in metadata.columns:
            metadata[column] = pd.NA

    metadata["parent_asin"] = (
        metadata["parent_asin"]
        .astype("string")
        .str.strip()
    )

    metadata = metadata[
        metadata["parent_asin"].notna()
        & metadata["parent_asin"].ne("")
    ].copy()

    metadata["brand"] = metadata["details"].apply(
        extract_brand
    )

    metadata["categories"] = metadata["categories"].apply(
        format_categories
    )

    metadata = metadata[
        [
            "parent_asin",
            "title",
            "brand",
            "main_category",
            "price",
            "store",
            "average_rating",
            "rating_number",
            "categories"
        ]
    ].copy()

    metadata = metadata.rename(
        columns={
            "title": "product_name",
            "main_category": "category",
            "price": "product_price",
            "average_rating": "product_average_rating",
            "rating_number": "product_rating_count",
            "categories": "product_categories"
        }
    )

    duplicate_products = metadata.duplicated(
        subset=["parent_asin"]
    ).sum()

    print(
        "Duplicate Metadata Products:",
        int(duplicate_products)
    )

    metadata = metadata.drop_duplicates(
        subset=["parent_asin"],
        keep="first"
    )

    print(
        "Unique Metadata Products:",
        f"{len(metadata):,}"
    )

    return metadata


# ==========================================================
# 8. PREPARE REVIEW DATA
# ==========================================================

def prepare_reviews(reviews, category):

    reviews = reviews.copy()

    required_columns = [
        "rating",
        "title",
        "text",
        "asin",
        "parent_asin",
        "user_id",
        "timestamp",
        "helpful_vote",
        "verified_purchase"
    ]

    validate_columns(
        reviews,
        required_columns,
        "Amazon reviews"
    )

    reviews = reviews[required_columns].copy()

    reviews["parent_asin"] = (
        reviews["parent_asin"]
        .astype("string")
        .str.strip()
    )

    reviews["parent_asin"] = (
        reviews["parent_asin"].replace("", pd.NA)
    )

    reviews = reviews.rename(
        columns={
            "title": "review_title",
            "text": "review_text",
            "asin": "product_asin",
            "user_id": "customer_id",
            "timestamp": "review_timestamp",
            "helpful_vote": "helpful_votes"
        }
    )

    reviews["platform"] = "Amazon"

    reviews["source_category"] = category

    reviews["customer_id"] = reviews["customer_id"].apply(
        pseudonymize_customer_id
    )

    timestamp = pd.to_numeric(
        reviews["review_timestamp"],
        errors="coerce"
    )

    reviews["review_date"] = pd.to_datetime(
        timestamp,
        unit="ms",
        errors="coerce",
        utc=True
    ).dt.strftime("%Y-%m-%d")

    return reviews


# ==========================================================
# 9. INTEGRATE EACH CATEGORY
# ==========================================================

def integrate_category(dataset):

    category = dataset["category"]

    print("\n" + "=" * 65)
    print("CATEGORY:", category)
    print("=" * 65)

    reviews = load_jsonl(
        dataset["review_file"]
    )

    metadata = load_jsonl(
        dataset["metadata_file"]
    )

    expected_reviews = dataset["expected_reviews"]

    if len(reviews) != expected_reviews:

        raise ValueError(
            f"Expected {expected_reviews:,} reviews, "
            f"found {len(reviews):,}"
        )

    original_review_count = len(reviews)

    reviews = prepare_reviews(
        reviews,
        category
    )

    metadata = prepare_metadata(metadata)

    print("\nIntegrating reviews and metadata...")

    merged = reviews.merge(
        metadata,
        on="parent_asin",
        how="left",
        validate="many_to_one",
        indicator=True
    )

    if len(merged) != original_review_count:

        raise RuntimeError(
            "Review count changed during integration."
        )

    merged["metadata_matched"] = (
        merged["_merge"] == "both"
    )

    matched_reviews = int(
        merged["metadata_matched"].sum()
    )

    unmatched_reviews = (
        len(merged) - matched_reviews
    )

    coverage = (
        matched_reviews / len(merged)
    ) * 100

    merged = merged.drop(
        columns=["_merge"]
    )

    merged = merged.rename(
        columns={
            "parent_asin": "product_id"
        }
    )

    print("\nINTEGRATION SUMMARY")
    print("-" * 65)

    print(
        "Original Reviews:",
        f"{original_review_count:,}"
    )

    print(
        "Integrated Reviews:",
        f"{len(merged):,}"
    )

    print(
        "Matched Reviews:",
        f"{matched_reviews:,}"
    )

    print(
        "Unmatched Reviews:",
        f"{unmatched_reviews:,}"
    )

    print(
        "Review-Level Metadata Coverage:",
        f"{coverage:.2f}%"
    )

    return merged


# ==========================================================
# 10. GENERATE INTEGRATION REPORT
# ==========================================================

def generate_report(data):

    total_reviews = len(data)

    matched_reviews = int(
        data["metadata_matched"].sum()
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

    potential_duplicates = int(
        data.duplicated(
            subset=duplicate_columns
        ).sum()
    )

    report = {
        "dataset": "Amazon Reviews 2023",
        "platform": "Amazon",
        "total_reviews": total_reviews,
        "total_columns": len(data.columns),
        "unique_review_ids": int(
            data["review_id"].nunique()
        ),
        "unique_products": int(
            data["product_id"].nunique()
        ),
        "unique_customers": int(
            data["customer_id"].nunique()
        ),
        "unique_brands": int(
            data["brand"].nunique()
        ),
        "matched_reviews": matched_reviews,
        "unmatched_reviews": (
            total_reviews - matched_reviews
        ),
        "metadata_coverage_percentage": round(
            matched_reviews / total_reviews * 100,
            2
        ),
        "potential_duplicate_reviews": (
            potential_duplicates
        ),
        "missing_values": {
            column: int(count)
            for column, count
            in data.isna().sum().items()
        },
        "source_category_distribution": {
            str(category): int(count)
            for category, count
            in data["source_category"]
            .value_counts().items()
        }
    }

    return report


# ==========================================================
# 11. MAIN INTEGRATION WORKFLOW
# ==========================================================

def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("AMAZON DATA INTEGRATION")
    print("=" * 65)

    integrated_datasets = []

    for dataset in DATASETS:

        integrated_data = integrate_category(
            dataset
        )

        integrated_datasets.append(
            integrated_data
        )

    print("\nCombining Amazon datasets...")

    final_data = pd.concat(
        integrated_datasets,
        ignore_index=True
    )

    expected_total = sum(
        dataset["expected_reviews"]
        for dataset in DATASETS
    )

    if len(final_data) != expected_total:

        raise RuntimeError(
            "Final review count does not match target."
        )

    final_data["review_id"] = [
        f"AMZ{i:08d}"
        for i in range(1, len(final_data) + 1)
    ]

    final_data = final_data[FINAL_COLUMNS]

    if not final_data["review_id"].is_unique:

        raise RuntimeError(
            "Duplicate generated review IDs found."
        )

    report = generate_report(final_data)

    temporary_file = OUTPUT_FILE.with_suffix(".part")

    final_data.to_csv(
        temporary_file,
        index=False,
        encoding="utf-8-sig"
    )

    temporary_file.replace(OUTPUT_FILE)

    with REPORT_FILE.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    file_size = (
        OUTPUT_FILE.stat().st_size / 1024 ** 2
    )

    print("\n" + "=" * 65)
    print("FINAL AMAZON DATASET SUMMARY")
    print("=" * 65)

    print(
        "Total Reviews:",
        f"{report['total_reviews']:,}"
    )

    print(
        "Total Columns:",
        report["total_columns"]
    )

    print(
        "Unique Review IDs:",
        f"{report['unique_review_ids']:,}"
    )

    print(
        "Unique Products:",
        f"{report['unique_products']:,}"
    )

    print(
        "Unique Customers:",
        f"{report['unique_customers']:,}"
    )

    print(
        "Unique Known Brands:",
        f"{report['unique_brands']:,}"
    )

    print(
        "Matched Reviews:",
        f"{report['matched_reviews']:,}"
    )

    print(
        "Unmatched Reviews:",
        f"{report['unmatched_reviews']:,}"
    )

    print(
        "Metadata Coverage:",
        f"{report['metadata_coverage_percentage']:.2f}%"
    )

    print(
        "Potential Duplicate Reviews:",
        report["potential_duplicate_reviews"]
    )

    print(
        "CSV File Size:",
        f"{file_size:.2f} MB"
    )

    print("\nSOURCE CATEGORY DISTRIBUTION")

    print(
        final_data["source_category"].value_counts()
    )

    print("\nMISSING VALUES REPORT")

    print(
        final_data.isna().sum().to_string()
    )

    print("\nFIRST FIVE RECORDS")

    print(
        final_data[
            [
                "review_id",
                "platform",
                "product_name",
                "brand",
                "rating",
                "review_date"
            ]
        ].head().to_string(index=False)
    )

    print("\n" + "=" * 65)
    print("AMAZON DATA INTEGRATION COMPLETED")
    print("=" * 65)

    print("CSV Dataset:", OUTPUT_FILE)
    print("Integration Report:", REPORT_FILE)


if __name__ == "__main__":
    main()

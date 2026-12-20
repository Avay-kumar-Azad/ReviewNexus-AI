
"""
ReviewNexus AI
Day 4 - Combined Dataset Integration

Combine standardized Amazon and Flipkart
datasets into a common 22-column master dataset.
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

RAW_DIRECTORY = ROOT / "data" / "raw"

AMAZON_FILE = (
    RAW_DIRECTORY
    / "amazon"
    / "amazon_reviews.csv"
)

FLIPKART_FILE = (
    RAW_DIRECTORY
    / "flipkart"
    / "flipkart_reviews.csv"
)

COMBINED_DIRECTORY = (
    RAW_DIRECTORY / "combined"
)

REPORT_DIRECTORY = (
    ROOT / "reports" / "combined"
)

MANIFEST_FILE = (
    ROOT
    / "documentation"
    / "dataset_manifest.json"
)

OUTPUT_FILE = (
    COMBINED_DIRECTORY
    / "reviewnexus_combined_reviews.csv"
)

REPORT_FILE = (
    REPORT_DIRECTORY
    / "combined_integration_report.json"
)

DICTIONARY_FILE = (
    REPORT_DIRECTORY
    / "combined_data_dictionary.csv"
)

DISTRIBUTION_FILE = (
    REPORT_DIRECTORY
    / "platform_distribution.csv"
)

AVAILABILITY_FILE = (
    REPORT_DIRECTORY
    / "platform_field_availability.csv"
)


# ==================================================
# 2. COMMON DATASET SCHEMA
# ==================================================

STANDARD_COLUMNS = [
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

IDENTIFIER_COLUMNS = [
    "review_id",
    "product_id",
    "product_asin",
    "customer_id"
]

TEXT_COLUMNS = [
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
    "review_date",
    "store",
    "product_categories"
]

TARGET_REVIEWS = {
    "Amazon": 30000,
    "Flipkart": 20000
}


# ==================================================
# 3. DATA DICTIONARY
# ==================================================

COLUMN_DEFINITIONS = {

    "review_id": (
        "VARCHAR(30)",
        "Internally generated unique review identifier"
    ),

    "platform": (
        "VARCHAR(20)",
        "Source e-commerce platform"
    ),

    "product_id": (
        "VARCHAR(50)",
        "Platform-specific product identifier"
    ),

    "product_asin": (
        "VARCHAR(30)",
        "Amazon product variant identifier"
    ),

    "product_name": (
        "TEXT",
        "Product name or title"
    ),

    "brand": (
        "VARCHAR(255)",
        "Source or inferred product brand"
    ),

    "category": (
        "VARCHAR(255)",
        "Source or inferred product category"
    ),

    "source_category": (
        "VARCHAR(255)",
        "Original dataset collection category"
    ),

    "customer_id": (
        "VARCHAR(128)",
        "Pseudonymized source customer identifier"
    ),

    "review_title": (
        "TEXT",
        "Short customer review headline"
    ),

    "review_text": (
        "TEXT",
        "Customer review feedback"
    ),

    "rating": (
        "SMALLINT",
        "Customer rating from 1 to 5"
    ),

    "review_date": (
        "DATE",
        "Available customer review date"
    ),

    "review_timestamp": (
        "BIGINT",
        "Original Unix timestamp in milliseconds"
    ),

    "helpful_votes": (
        "INTEGER",
        "Number of helpful votes"
    ),

    "verified_purchase": (
        "BOOLEAN",
        "Source verified purchase status"
    ),

    "product_price": (
        "NUMERIC(14,2)",
        "Observed source product price"
    ),

    "store": (
        "TEXT",
        "Source product store information"
    ),

    "product_average_rating": (
        "NUMERIC(4,2)",
        "Source metadata average product rating"
    ),

    "product_rating_count": (
        "BIGINT",
        "Source metadata product rating count"
    ),

    "product_categories": (
        "TEXT",
        "Original product category hierarchy"
    ),

    "metadata_matched": (
        "BOOLEAN",
        "Whether source metadata was joined"
    )
}


# ==================================================
# 4. HELPER FUNCTIONS
# ==================================================

def calculate_checksum(path):

    sha256 = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            sha256.update(block)

    return sha256.hexdigest()


def missing_mask(series):

    return (
        series.isna()
        | series.astype("string")
        .str.strip()
        .eq("")
        .fillna(False)
    )


def percentage(part, total):

    if total == 0:

        return 0.0

    return round(part / total * 100, 2)


# ==================================================
# 5. LOAD DATASET MANIFEST
# ==================================================

def load_manifest():

    if not MANIFEST_FILE.is_file():

        raise FileNotFoundError(
            f"Manifest not found: {MANIFEST_FILE}"
        )

    with MANIFEST_FILE.open(
        "r", encoding="utf-8"
    ) as file:

        manifest = json.load(file)

    if manifest["schema_match"] is not True:

        raise ValueError(
            "Manifest reports incompatible schemas."
        )

    return manifest


# ==================================================
# 6. LOAD AND VERIFY SOURCE DATASETS
# ==================================================

def load_source_dataset(
    file_path,
    platform,
    manifest
):

    if not file_path.is_file():

        raise FileNotFoundError(
            f"Dataset not found: {file_path}"
        )

    source_information = next(
        (
            item
            for item in manifest["datasets"]
            if item["platform"] == platform
        ),
        None
    )

    if source_information is None:

        raise ValueError(
            f"{platform} missing from manifest."
        )

    checksum = calculate_checksum(file_path)

    if checksum != source_information["sha256"]:

        raise ValueError(
            f"{platform} checksum mismatch. "
            "Source dataset has changed."
        )

    data = pd.read_csv(
        file_path,
        low_memory=False,
        dtype={
            column: "string"
            for column in TEXT_COLUMNS
        },
        keep_default_na=False,
        na_values=[""]
    )

    if data.empty:

        raise ValueError(
            f"{platform} dataset is empty."
        )

    if data.columns.tolist() != STANDARD_COLUMNS:

        raise ValueError(
            f"{platform} schema mismatch."
        )

    if len(data) != source_information[
        "actual_reviews"
    ]:

        raise ValueError(
            f"{platform} row count mismatch."
        )

    if not data["platform"].eq(
        platform
    ).fillna(False).all():

        raise ValueError(
            f"Invalid {platform} platform values."
        )

    if missing_mask(data["review_id"]).any():

        raise ValueError(
            f"{platform} contains missing review IDs."
        )

    if not data["review_id"].is_unique:

        raise ValueError(
            f"{platform} contains duplicate review IDs."
        )

    print(f"\n{platform} dataset loaded.")
    print("Rows:", f"{len(data):,}")
    print("Columns:", len(data.columns))
    print("Checksum verification: PASS")
    print("Schema verification: PASS")

    return data


# ==================================================
# 7. COMBINE DATASETS
# ==================================================

def combine_datasets(amazon, flipkart):

    if amazon.columns.tolist() != (
        flipkart.columns.tolist()
    ):

        raise ValueError(
            "Source dataset schemas differ."
        )

    combined = pd.concat(
        [amazon, flipkart],
        ignore_index=True,
        sort=False
    )

    expected_rows = len(amazon) + len(flipkart)

    if len(combined) != expected_rows:

        raise RuntimeError(
            "Combined row count mismatch."
        )

    if combined.columns.tolist() != STANDARD_COLUMNS:

        raise RuntimeError(
            "Combined schema mismatch."
        )

    if not combined["review_id"].is_unique:

        raise RuntimeError(
            "Duplicate combined review IDs."
        )

    if set(combined["platform"]) != {
        "Amazon", "Flipkart"
    }:

        raise RuntimeError(
            "Unexpected platform values."
        )

    # Do not perform final ETL cleaning here.
    # Preserve all source records.

    return combined


# ==================================================
# 8. PLATFORM DISTRIBUTION
# ==================================================

def generate_platform_distribution(combined):

    report = (
        combined["platform"]
        .value_counts()
        .rename_axis("platform")
        .reset_index(name="total_reviews")
    )

    report["percentage"] = (
        report["total_reviews"]
        / len(combined) * 100
    ).round(2)

    report["target_reviews"] = (
        report["platform"].map(TARGET_REVIEWS)
    )

    report["target_achieved"] = (
        report["total_reviews"]
        == report["target_reviews"]
    )

    report.to_csv(
        DISTRIBUTION_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    return report


# ==================================================
# 9. PLATFORM FIELD AVAILABILITY
# ==================================================

def generate_field_availability(
    amazon,
    flipkart
):

    records = []

    for platform, data in [
        ("Amazon", amazon),
        ("Flipkart", flipkart)
    ]:

        for column in STANDARD_COLUMNS:

            missing = int(
                missing_mask(data[column]).sum()
            )

            available = len(data) - missing

            if available == 0:

                status = "Unavailable"

            elif missing == 0:

                status = "Complete"

            else:

                status = "Partially available"

            records.append({
                "platform": platform,
                "column_name": column,
                "total_reviews": len(data),
                "available_values": available,
                "missing_values": missing,
                "availability_percentage": percentage(
                    available, len(data)
                ),
                "status": status
            })

    report = pd.DataFrame(records)

    report.to_csv(
        AVAILABILITY_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    return report


# ==================================================
# 10. GENERATE DATA DICTIONARY
# ==================================================

def generate_data_dictionary(combined):

    records = []

    for position, column in enumerate(
        STANDARD_COLUMNS,
        start=1
    ):

        sql_type, description = (
            COLUMN_DEFINITIONS[column]
        )

        missing = int(
            missing_mask(combined[column]).sum()
        )

        records.append({
            "column_position": position,
            "column_name": column,
            "description": description,
            "pandas_dtype": str(
                combined[column].dtype
            ),
            "proposed_postgresql_type": sql_type,
            "total_records": len(combined),
            "missing_values": missing,
            "missing_percentage": percentage(
                missing, len(combined)
            ),
            "unique_values": int(
                combined[column].nunique()
            ),
            "primary_key_candidate": (
                column == "review_id"
            )
        })

    dictionary = pd.DataFrame(records)

    dictionary.to_csv(
        DICTIONARY_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    return dictionary


# ==================================================
# 11. EXPORT AND VERIFY COMBINED DATASET
# ==================================================

def export_combined_dataset(combined):

    temporary_file = OUTPUT_FILE.with_suffix(
        ".part"
    )

    combined.to_csv(
        temporary_file,
        index=False,
        encoding="utf-8-sig"
    )

    exported = pd.read_csv(
        temporary_file,
        low_memory=False,
        dtype={
            column: "string"
            for column in TEXT_COLUMNS
        },
        keep_default_na=False,
        na_values=[""]
    )

    if exported.shape != combined.shape:

        raise RuntimeError(
            "Exported dataset shape mismatch."
        )

    if exported.columns.tolist() != STANDARD_COLUMNS:

        raise RuntimeError(
            "Exported dataset schema mismatch."
        )

    if not exported["review_id"].equals(
        combined["review_id"]
    ):

        raise RuntimeError(
            "Exported review identifiers changed."
        )

    if not exported["platform"].equals(
        combined["platform"]
    ):

        raise RuntimeError(
            "Exported platform values changed."
        )

    temporary_file.replace(OUTPUT_FILE)

    print("\nCombined dataset exported successfully.")


# ==================================================
# 12. GENERATE INTEGRATION REPORT
# ==================================================

def generate_integration_report(
    amazon,
    flipkart,
    combined,
    manifest
):

    report = {
        "project": "ReviewNexus AI",

        "generated_at_utc": (
            datetime.now(timezone.utc).isoformat()
        ),

        "amazon_reviews": len(amazon),

        "flipkart_reviews": len(flipkart),

        "combined_reviews": len(combined),

        "target_reviews": sum(
            TARGET_REVIEWS.values()
        ),

        "target_achieved": (
            len(amazon) == TARGET_REVIEWS["Amazon"]
            and len(flipkart) == TARGET_REVIEWS["Flipkart"]
        ),

        "total_columns": len(combined.columns),

        "schema_match": True,

        "source_checksums_verified": True,

        "all_source_rows_preserved": (
            len(combined)
            == len(amazon) + len(flipkart)
        ),

        "unique_review_ids": int(
            combined["review_id"].nunique()
        ),

        "duplicate_review_ids": int(
            combined["review_id"].duplicated().sum()
        ),

        "platform_product_pairs": int(
            combined[
                ["platform", "product_id"]
            ]
            .dropna()
            .drop_duplicates()
            .shape[0]
        ),

        "platform_distribution": {
            str(platform): int(count)
            for platform, count
            in combined["platform"]
            .value_counts().items()
        },

        "missing_values": {
            column: int(
                missing_mask(combined[column]).sum()
            )
            for column in STANDARD_COLUMNS
        },

        "output_file": (
            OUTPUT_FILE.relative_to(ROOT).as_posix()
        ),

        "file_size_mb": round(
            OUTPUT_FILE.stat().st_size
            / (1024 * 1024),
            2
        ),

        "sha256": calculate_checksum(
            OUTPUT_FILE
        ),

        "license_clearance_complete": (
            manifest["license_clearance_complete"]
        ),

        "final_etl_completed": False,

        "limitations": [
            "Combined dataset is a staging dataset.",
            "Final cleaning and normalization are pending.",
            "Source categories are not fully harmonized.",
            "Product IDs are platform-specific.",
            "Cross-platform product matching is pending.",
            "Flipkart review dates remain unavailable.",
            "Product price currencies require verification.",
            "Source sentiment labels remain separate.",
            "Licensing clearance remains pending."
        ]
    }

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

    return report


# ==================================================
# 13. MAIN WORKFLOW
# ==================================================

def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("COMBINED DATASET INTEGRATION")
    print("=" * 65)

    COMBINED_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\nSTEP 1: Loading Dataset Manifest")

    manifest = load_manifest()

    print("\nSTEP 2: Loading Source Datasets")

    amazon = load_source_dataset(
        AMAZON_FILE,
        "Amazon",
        manifest
    )

    flipkart = load_source_dataset(
        FLIPKART_FILE,
        "Flipkart",
        manifest
    )

    print("\nSTEP 3: Combining Datasets")

    combined = combine_datasets(
        amazon,
        flipkart
    )

    print("\nSTEP 4: Exporting Master Dataset")

    export_combined_dataset(combined)

    print("\nSTEP 5: Generating Reports")

    distribution = (
        generate_platform_distribution(combined)
    )

    generate_field_availability(
        amazon,
        flipkart
    )

    generate_data_dictionary(combined)

    report = generate_integration_report(
        amazon,
        flipkart,
        combined,
        manifest
    )

    print("\n" + "=" * 65)
    print("FINAL COMBINED DATASET SUMMARY")
    print("=" * 65)

    print(
        "Amazon Reviews:",
        f"{len(amazon):,}"
    )

    print(
        "Flipkart Reviews:",
        f"{len(flipkart):,}"
    )

    print(
        "Combined Reviews:",
        f"{len(combined):,}"
    )

    print(
        "Total Columns:",
        len(combined.columns)
    )

    print(
        "Unique Review IDs:",
        report["unique_review_ids"]
    )

    print(
        "Duplicate Review IDs:",
        report["duplicate_review_ids"]
    )

    print(
        "Platform Product Pairs:",
        report["platform_product_pairs"]
    )

    print(
        "Schema Match:",
        report["schema_match"]
    )

    print(
        "Target Achieved:",
        report["target_achieved"]
    )

    print(
        "All Source Rows Preserved:",
        report["all_source_rows_preserved"]
    )

    print(
        "Source Checksums Verified:",
        report["source_checksums_verified"]
    )

    print("\nPLATFORM DISTRIBUTION")

    print(
        distribution.to_string(index=False)
    )

    print("\nCOMBINED COLUMN NAMES")

    for index, column in enumerate(
        combined.columns,
        start=1
    ):

        print(f"{index:02d}. {column}")

    print("\nGENERATED FILES")

    print(OUTPUT_FILE)
    print(REPORT_FILE)
    print(DICTIONARY_FILE)
    print(DISTRIBUTION_FILE)
    print(AVAILABILITY_FILE)

    print("\n" + "=" * 65)
    print("COMBINED DATASET INTEGRATION COMPLETED")
    print("=" * 65)

    print("Original source datasets unchanged.")
    print("Final ETL cleaning is pending.")


if __name__ == "__main__":
    main()

"""
ReviewNexus AI
Day 4 - Combined Dataset Integration

Combine standardized Amazon and Flipkart
datasets into a common 22-column master dataset.
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

RAW_DIRECTORY = ROOT / "data" / "raw"

AMAZON_FILE = (
    RAW_DIRECTORY
    / "amazon"
    / "amazon_reviews.csv"
)

FLIPKART_FILE = (
    RAW_DIRECTORY
    / "flipkart"
    / "flipkart_reviews.csv"
)

COMBINED_DIRECTORY = (
    RAW_DIRECTORY / "combined"
)

REPORT_DIRECTORY = (
    ROOT / "reports" / "combined"
)

MANIFEST_FILE = (
    ROOT
    / "documentation"
    / "dataset_manifest.json"
)

OUTPUT_FILE = (
    COMBINED_DIRECTORY
    / "reviewnexus_combined_reviews.csv"
)

REPORT_FILE = (
    REPORT_DIRECTORY
    / "combined_integration_report.json"
)

DICTIONARY_FILE = (
    REPORT_DIRECTORY
    / "combined_data_dictionary.csv"
)

DISTRIBUTION_FILE = (
    REPORT_DIRECTORY
    / "platform_distribution.csv"
)

AVAILABILITY_FILE = (
    REPORT_DIRECTORY
    / "platform_field_availability.csv"
)


# ==================================================
# 2. COMMON DATASET SCHEMA
# ==================================================

STANDARD_COLUMNS = [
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

IDENTIFIER_COLUMNS = [
    "review_id",
    "product_id",
    "product_asin",
    "customer_id"
]

TEXT_COLUMNS = [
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
    "review_date",
    "store",
    "product_categories"
]

TARGET_REVIEWS = {
    "Amazon": 30000,
    "Flipkart": 20000
}


# ==================================================
# 3. DATA DICTIONARY
# ==================================================

COLUMN_DEFINITIONS = {

    "review_id": (
        "VARCHAR(30)",
        "Internally generated unique review identifier"
    ),

    "platform": (
        "VARCHAR(20)",
        "Source e-commerce platform"
    ),

    "product_id": (
        "VARCHAR(50)",
        "Platform-specific product identifier"
    ),

    "product_asin": (
        "VARCHAR(30)",
        "Amazon product variant identifier"
    ),

    "product_name": (
        "TEXT",
        "Product name or title"
    ),

    "brand": (
        "VARCHAR(255)",
        "Source or inferred product brand"
    ),

    "category": (
        "VARCHAR(255)",
        "Source or inferred product category"
    ),

    "source_category": (
        "VARCHAR(255)",
        "Original dataset collection category"
    ),

    "customer_id": (
        "VARCHAR(128)",
        "Pseudonymized source customer identifier"
    ),

    "review_title": (
        "TEXT",
        "Short customer review headline"
    ),

    "review_text": (
        "TEXT",
        "Customer review feedback"
    ),

    "rating": (
        "SMALLINT",
        "Customer rating from 1 to 5"
    ),

    "review_date": (
        "DATE",
        "Available customer review date"
    ),

    "review_timestamp": (
        "BIGINT",
        "Original Unix timestamp in milliseconds"
    ),

    "helpful_votes": (
        "INTEGER",
        "Number of helpful votes"
    ),

    "verified_purchase": (
        "BOOLEAN",
        "Source verified purchase status"
    ),

    "product_price": (
        "NUMERIC(14,2)",
        "Observed source product price"
    ),

    "store": (
        "TEXT",
        "Source product store information"
    ),

    "product_average_rating": (
        "NUMERIC(4,2)",
        "Source metadata average product rating"
    ),

    "product_rating_count": (
        "BIGINT",
        "Source metadata product rating count"
    ),

    "product_categories": (
        "TEXT",
        "Original product category hierarchy"
    ),

    "metadata_matched": (
        "BOOLEAN",
        "Whether source metadata was joined"
    )
}


# ==================================================
# 4. HELPER FUNCTIONS
# ==================================================

def calculate_checksum(path):

    sha256 = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            sha256.update(block)

    return sha256.hexdigest()


def missing_mask(series):

    return (
        series.isna()
        | series.astype("string")
        .str.strip()
        .eq("")
        .fillna(False)
    )


def percentage(part, total):

    if total == 0:

        return 0.0

    return round(part / total * 100, 2)


# ==================================================
# 5. LOAD DATASET MANIFEST
# ==================================================

def load_manifest():

    if not MANIFEST_FILE.is_file():

        raise FileNotFoundError(
            f"Manifest not found: {MANIFEST_FILE}"
        )

    with MANIFEST_FILE.open(
        "r", encoding="utf-8"
    ) as file:

        manifest = json.load(file)

    if manifest["schema_match"] is not True:

        raise ValueError(
            "Manifest reports incompatible schemas."
        )

    return manifest


# ==================================================
# 6. LOAD AND VERIFY SOURCE DATASETS
# ==================================================

def load_source_dataset(
    file_path,
    platform,
    manifest
):

    if not file_path.is_file():

        raise FileNotFoundError(
            f"Dataset not found: {file_path}"
        )

    source_information = next(
        (
            item
            for item in manifest["datasets"]
            if item["platform"] == platform
        ),
        None
    )

    if source_information is None:

        raise ValueError(
            f"{platform} missing from manifest."
        )

    checksum = calculate_checksum(file_path)

    if checksum != source_information["sha256"]:

        raise ValueError(
            f"{platform} checksum mismatch. "
            "Source dataset has changed."
        )

    data = pd.read_csv(
        file_path,
        low_memory=False,
        dtype={
            column: "string"
            for column in TEXT_COLUMNS
        },
        keep_default_na=False,
        na_values=[""]
    )

    if data.empty:

        raise ValueError(
            f"{platform} dataset is empty."
        )

    if data.columns.tolist() != STANDARD_COLUMNS:

        raise ValueError(
            f"{platform} schema mismatch."
        )

    if len(data) != source_information[
        "actual_reviews"
    ]:

        raise ValueError(
            f"{platform} row count mismatch."
        )

    if not data["platform"].eq(
        platform
    ).fillna(False).all():

        raise ValueError(
            f"Invalid {platform} platform values."
        )

    if missing_mask(data["review_id"]).any():

        raise ValueError(
            f"{platform} contains missing review IDs."
        )

    if not data["review_id"].is_unique:

        raise ValueError(
            f"{platform} contains duplicate review IDs."
        )

    print(f"\n{platform} dataset loaded.")
    print("Rows:", f"{len(data):,}")
    print("Columns:", len(data.columns))
    print("Checksum verification: PASS")
    print("Schema verification: PASS")

    return data


# ==================================================
# 7. COMBINE DATASETS
# ==================================================

def combine_datasets(amazon, flipkart):

    if amazon.columns.tolist() != (
        flipkart.columns.tolist()
    ):

        raise ValueError(
            "Source dataset schemas differ."
        )

    combined = pd.concat(
        [amazon, flipkart],
        ignore_index=True,
        sort=False
    )

    expected_rows = len(amazon) + len(flipkart)

    if len(combined) != expected_rows:

        raise RuntimeError(
            "Combined row count mismatch."
        )

    if combined.columns.tolist() != STANDARD_COLUMNS:

        raise RuntimeError(
            "Combined schema mismatch."
        )

    if not combined["review_id"].is_unique:

        raise RuntimeError(
            "Duplicate combined review IDs."
        )

    if set(combined["platform"]) != {
        "Amazon", "Flipkart"
    }:

        raise RuntimeError(
            "Unexpected platform values."
        )

    # Do not perform final ETL cleaning here.
    # Preserve all source records.

    return combined


# ==================================================
# 8. PLATFORM DISTRIBUTION
# ==================================================

def generate_platform_distribution(combined):

    report = (
        combined["platform"]
        .value_counts()
        .rename_axis("platform")
        .reset_index(name="total_reviews")
    )

    report["percentage"] = (
        report["total_reviews"]
        / len(combined) * 100
    ).round(2)

    report["target_reviews"] = (
        report["platform"].map(TARGET_REVIEWS)
    )

    report["target_achieved"] = (
        report["total_reviews"]
        == report["target_reviews"]
    )

    report.to_csv(
        DISTRIBUTION_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    return report


# ==================================================
# 9. PLATFORM FIELD AVAILABILITY
# ==================================================

def generate_field_availability(
    amazon,
    flipkart
):

    records = []

    for platform, data in [
        ("Amazon", amazon),
        ("Flipkart", flipkart)
    ]:

        for column in STANDARD_COLUMNS:

            missing = int(
                missing_mask(data[column]).sum()
            )

            available = len(data) - missing

            if available == 0:

                status = "Unavailable"

            elif missing == 0:

                status = "Complete"

            else:

                status = "Partially available"

            records.append({
                "platform": platform,
                "column_name": column,
                "total_reviews": len(data),
                "available_values": available,
                "missing_values": missing,
                "availability_percentage": percentage(
                    available, len(data)
                ),
                "status": status
            })

    report = pd.DataFrame(records)

    report.to_csv(
        AVAILABILITY_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    return report


# ==================================================
# 10. GENERATE DATA DICTIONARY
# ==================================================

def generate_data_dictionary(combined):

    records = []

    for position, column in enumerate(
        STANDARD_COLUMNS,
        start=1
    ):

        sql_type, description = (
            COLUMN_DEFINITIONS[column]
        )

        missing = int(
            missing_mask(combined[column]).sum()
        )

        records.append({
            "column_position": position,
            "column_name": column,
            "description": description,
            "pandas_dtype": str(
                combined[column].dtype
            ),
            "proposed_postgresql_type": sql_type,
            "total_records": len(combined),
            "missing_values": missing,
            "missing_percentage": percentage(
                missing, len(combined)
            ),
            "unique_values": int(
                combined[column].nunique()
            ),
            "primary_key_candidate": (
                column == "review_id"
            )
        })

    dictionary = pd.DataFrame(records)

    dictionary.to_csv(
        DICTIONARY_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    return dictionary


# ==================================================
# 11. EXPORT AND VERIFY COMBINED DATASET
# ==================================================

def export_combined_dataset(combined):

    temporary_file = OUTPUT_FILE.with_suffix(
        ".part"
    )

    combined.to_csv(
        temporary_file,
        index=False,
        encoding="utf-8-sig"
    )

    exported = pd.read_csv(
        temporary_file,
        low_memory=False,
        dtype={
            column: "string"
            for column in TEXT_COLUMNS
        },
        keep_default_na=False,
        na_values=[""]
    )

    if exported.shape != combined.shape:

        raise RuntimeError(
            "Exported dataset shape mismatch."
        )

    if exported.columns.tolist() != STANDARD_COLUMNS:

        raise RuntimeError(
            "Exported dataset schema mismatch."
        )

    if not exported["review_id"].equals(
        combined["review_id"]
    ):

        raise RuntimeError(
            "Exported review identifiers changed."
        )

    if not exported["platform"].equals(
        combined["platform"]
    ):

        raise RuntimeError(
            "Exported platform values changed."
        )

    temporary_file.replace(OUTPUT_FILE)

    print("\nCombined dataset exported successfully.")


# ==================================================
# 12. GENERATE INTEGRATION REPORT
# ==================================================

def generate_integration_report(
    amazon,
    flipkart,
    combined,
    manifest
):

    report = {
        "project": "ReviewNexus AI",

        "generated_at_utc": (
            datetime.now(timezone.utc).isoformat()
        ),

        "amazon_reviews": len(amazon),

        "flipkart_reviews": len(flipkart),

        "combined_reviews": len(combined),

        "target_reviews": sum(
            TARGET_REVIEWS.values()
        ),

        "target_achieved": (
            len(amazon) == TARGET_REVIEWS["Amazon"]
            and len(flipkart) == TARGET_REVIEWS["Flipkart"]
        ),

        "total_columns": len(combined.columns),

        "schema_match": True,

        "source_checksums_verified": True,

        "all_source_rows_preserved": (
            len(combined)
            == len(amazon) + len(flipkart)
        ),

        "unique_review_ids": int(
            combined["review_id"].nunique()
        ),

        "duplicate_review_ids": int(
            combined["review_id"].duplicated().sum()
        ),

        "platform_product_pairs": int(
            combined[
                ["platform", "product_id"]
            ]
            .dropna()
            .drop_duplicates()
            .shape[0]
        ),

        "platform_distribution": {
            str(platform): int(count)
            for platform, count
            in combined["platform"]
            .value_counts().items()
        },

        "missing_values": {
            column: int(
                missing_mask(combined[column]).sum()
            )
            for column in STANDARD_COLUMNS
        },

        "output_file": (
            OUTPUT_FILE.relative_to(ROOT).as_posix()
        ),

        "file_size_mb": round(
            OUTPUT_FILE.stat().st_size
            / (1024 * 1024),
            2
        ),

        "sha256": calculate_checksum(
            OUTPUT_FILE
        ),

        "license_clearance_complete": (
            manifest["license_clearance_complete"]
        ),

        "final_etl_completed": False,

        "limitations": [
            "Combined dataset is a staging dataset.",
            "Final cleaning and normalization are pending.",
            "Source categories are not fully harmonized.",
            "Product IDs are platform-specific.",
            "Cross-platform product matching is pending.",
            "Flipkart review dates remain unavailable.",
            "Product price currencies require verification.",
            "Source sentiment labels remain separate.",
            "Licensing clearance remains pending."
        ]
    }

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

    return report


# ==================================================
# 13. MAIN WORKFLOW
# ==================================================

def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("COMBINED DATASET INTEGRATION")
    print("=" * 65)

    COMBINED_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\nSTEP 1: Loading Dataset Manifest")

    manifest = load_manifest()

    print("\nSTEP 2: Loading Source Datasets")

    amazon = load_source_dataset(
        AMAZON_FILE,
        "Amazon",
        manifest
    )

    flipkart = load_source_dataset(
        FLIPKART_FILE,
        "Flipkart",
        manifest
    )

    print("\nSTEP 3: Combining Datasets")

    combined = combine_datasets(
        amazon,
        flipkart
    )

    print("\nSTEP 4: Exporting Master Dataset")

    export_combined_dataset(combined)

    print("\nSTEP 5: Generating Reports")

    distribution = (
        generate_platform_distribution(combined)
    )

    generate_field_availability(
        amazon,
        flipkart
    )

    generate_data_dictionary(combined)

    report = generate_integration_report(
        amazon,
        flipkart,
        combined,
        manifest
    )

    print("\n" + "=" * 65)
    print("FINAL COMBINED DATASET SUMMARY")
    print("=" * 65)

    print(
        "Amazon Reviews:",
        f"{len(amazon):,}"
    )

    print(
        "Flipkart Reviews:",
        f"{len(flipkart):,}"
    )

    print(
        "Combined Reviews:",
        f"{len(combined):,}"
    )

    print(
        "Total Columns:",
        len(combined.columns)
    )

    print(
        "Unique Review IDs:",
        report["unique_review_ids"]
    )

    print(
        "Duplicate Review IDs:",
        report["duplicate_review_ids"]
    )

    print(
        "Platform Product Pairs:",
        report["platform_product_pairs"]
    )

    print(
        "Schema Match:",
        report["schema_match"]
    )

    print(
        "Target Achieved:",
        report["target_achieved"]
    )

    print(
        "All Source Rows Preserved:",
        report["all_source_rows_preserved"]
    )

    print(
        "Source Checksums Verified:",
        report["source_checksums_verified"]
    )

    print("\nPLATFORM DISTRIBUTION")

    print(
        distribution.to_string(index=False)
    )

    print("\nCOMBINED COLUMN NAMES")

    for index, column in enumerate(
        combined.columns,
        start=1
    ):

        print(f"{index:02d}. {column}")

    print("\nGENERATED FILES")

    print(OUTPUT_FILE)
    print(REPORT_FILE)
    print(DICTIONARY_FILE)
    print(DISTRIBUTION_FILE)
    print(AVAILABILITY_FILE)

    print("\n" + "=" * 65)
    print("COMBINED DATASET INTEGRATION COMPLETED")
    print("=" * 65)

    print("Original source datasets unchanged.")
    print("Final ETL cleaning is pending.")


if __name__ == "__main__":
    main()

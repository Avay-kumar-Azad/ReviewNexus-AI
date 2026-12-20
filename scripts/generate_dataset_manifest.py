
"""
ReviewNexus AI
Day 4 - Dataset Provenance Manifest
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

DATA_DIRECTORY = ROOT / "data" / "raw"

DOCUMENTATION = ROOT / "documentation"

OUTPUT_FILE = (
    DOCUMENTATION / "dataset_manifest.json"
)

SOURCES = [
    {
        "platform": "Amazon",
        "dataset_name": "Amazon Reviews 2023",
        "publisher": "McAuley Lab, UC San Diego",
        "source_url": (
            "https://amazon-reviews-2023.github.io/"
        ),
        "repository_url": (
            "https://huggingface.co/datasets/"
            "McAuley-Lab/Amazon-Reviews-2023"
        ),
        "license_status": (
            "No explicit dataset license granted"
        ),
        "license_reference": (
            "https://huggingface.co/datasets/"
            "McAuley-Lab/Amazon-Reviews-2023/"
            "discussions/1"
        ),
        "collection_method": (
            "Python streaming download; "
            "first selected source records"
        ),
        "target_reviews": 30000,
        "file": (
            DATA_DIRECTORY
            / "amazon"
            / "amazon_reviews.csv"
        )
    },
    {
        "platform": "Flipkart",
        "dataset_name": (
            "Flipkart Product Reviews "
            "with Sentiment Dataset"
        ),
        "publisher": "Nirali Vaghani",
        "source_url": (
            "https://www.kaggle.com/datasets/"
            "niraliivaghani/"
            "flipkart-product-customer-reviews-dataset"
        ),
        "version_reference": (
            "https://www.kaggle.com/dsv/4940809"
        ),
        "license_status": (
            "DbCL v1.0 reported; "
            "primary-source confirmation pending"
        ),
        "collection_method": (
            "KaggleHub download and proportional "
            "stratified sampling"
        ),
        "random_seed": 42,
        "target_reviews": 20000,
        "file": (
            DATA_DIRECTORY
            / "flipkart"
            / "flipkart_reviews.csv"
        )
    }
]


# ==================================================
# 2. FILE CHECKSUM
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


# ==================================================
# 3. GENERATE DATASET INFORMATION
# ==================================================

def inspect_dataset(source):

    path = source["file"]

    if not path.is_file():

        raise FileNotFoundError(
            f"Dataset not found: {path}"
        )

    data = pd.read_csv(
        path,
        low_memory=False
    )

    if data.empty:

        raise ValueError(
            f"Dataset is empty: {path.name}"
        )

    if len(data.columns) != 22:

        raise ValueError(
            f"Unexpected schema: {path.name}"
        )

    if not data["platform"].eq(
        source["platform"]
    ).all():

        raise ValueError(
            "Unexpected platform values."
        )

    if (
        data["review_id"].isna().any()
        or not data["review_id"].is_unique
    ):

        raise ValueError(
            "Invalid review identifiers."
        )

    information = {
        key: value
        for key, value in source.items()
        if key != "file"
    }

    information.update({
        "local_file": (
            path.relative_to(ROOT).as_posix()
        ),
        "actual_reviews": len(data),
        "total_columns": len(data.columns),
        "target_achieved": (
            len(data) == source["target_reviews"]
        ),
        "file_size_bytes": path.stat().st_size,
        "file_size_mb": round(
            path.stat().st_size / (1024 * 1024),
            2
        ),
        "sha256": calculate_checksum(path),
        "columns": data.columns.tolist(),
        "unique_review_ids": int(
            data["review_id"].nunique()
        ),
        "unique_product_ids": int(
            data["product_id"].nunique()
        ),
        "missing_values": {
            column: int(count)
            for column, count
            in data.isna().sum().items()
        },
        "fully_missing_columns": [
            column
            for column in data.columns
            if data[column].isna().all()
        ],
        "commercial_use_approved": False,
        "redistribution_approved": False
    })

    return information, set(data["review_id"])


# ==================================================
# 4. MAIN WORKFLOW
# ==================================================

def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("DATASET PROVENANCE MANIFEST")
    print("=" * 65)

    DOCUMENTATION.mkdir(
        parents=True,
        exist_ok=True
    )

    datasets = []
    all_review_ids = set()

    for source in SOURCES:

        print(
            "\nInspecting:",
            source["platform"]
        )

        information, review_ids = (
            inspect_dataset(source)
        )

        if all_review_ids.intersection(review_ids):

            raise ValueError(
                "Cross-platform duplicate review IDs."
            )

        all_review_ids.update(review_ids)

        datasets.append(information)

        print(
            "Reviews:",
            information["actual_reviews"]
        )

        print(
            "Columns:",
            information["total_columns"]
        )

        print(
            "License Status:",
            information["license_status"]
        )

        print("SHA-256 checksum generated.")

    schema_match = (
        datasets[0]["columns"]
        == datasets[1]["columns"]
    )

    if not schema_match:

        raise ValueError(
            "Amazon and Flipkart schemas differ."
        )

    manifest = {
        "project": "ReviewNexus AI",

        "generated_at_utc": (
            datetime.now(timezone.utc).isoformat()
        ),

        "project_type": (
            "Individual B.Tech CSE Major Project"
        ),

        "total_platforms": len(datasets),

        "target_reviews": sum(
            item["target_reviews"]
            for item in datasets
        ),

        "actual_reviews": sum(
            item["actual_reviews"]
            for item in datasets
        ),

        "common_columns": 22,

        "schema_match": schema_match,

        "unique_combined_review_ids": len(
            all_review_ids
        ),

        "datasets": datasets,

        "data_usage_policy": (
            "documentation/data_usage_policy.md"
        ),

        "source_documentation": (
            "documentation/dataset_sources.md"
        ),

        "license_clearance_complete": False,

        "raw_data_redistribution_approved": False,

        "commercial_deployment_approved": False
    }

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            manifest,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 65)
    print("DATASET MANIFEST SUMMARY")
    print("=" * 65)

    print(
        "Platforms:",
        manifest["total_platforms"]
    )

    print(
        "Target Reviews:",
        manifest["target_reviews"]
    )

    print(
        "Actual Reviews:",
        manifest["actual_reviews"]
    )

    print(
        "Common Columns:",
        manifest["common_columns"]
    )

    print(
        "Schema Match:",
        manifest["schema_match"]
    )

    print(
        "Unique Combined Review IDs:",
        manifest["unique_combined_review_ids"]
    )

    print(
        "License Clearance Complete:",
        manifest["license_clearance_complete"]
    )

    print("\nManifest:", OUTPUT_FILE)

    print("\nDATASET MANIFEST GENERATED SUCCESSFULLY")


if __name__ == "__main__":
    main()

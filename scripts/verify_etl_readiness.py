
"""
ReviewNexus AI
Day 4 - ETL Readiness Verification
"""

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from services.etl.etl_config import (
    load_etl_config,
    get_etl_path,
    get_expected_columns,
    get_required_fields
)


RESULTS = []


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

    with path.open(
        "r", encoding="utf-8"
    ) as file:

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


def missing_mask(series):

    return (
        series.isna()
        | series.astype("string")
        .str.strip()
        .eq("")
        .fillna(False)
    )


def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("ETL PIPELINE READINESS VERIFICATION")
    print("=" * 65)

    config = load_etl_config()

    check(
        "ETL configuration loaded",
        config["project"] == "ReviewNexus AI"
    )

    check(
        "22-column schema configured",
        len(get_expected_columns()) == 22
    )

    check(
        "Seven required fields configured",
        len(get_required_fields()) == 7
    )

    check(
        "Two supported platforms configured",
        set(config["supported_platforms"])
        == {"Amazon", "Flipkart"}
    )

    mapping = read_json(
        ROOT / "configuration"
        / "category_mapping.json"
    )

    check(
        "Category mapping matches ETL configuration",
        set(mapping["categories"])
        == set(config["supported_categories"])
    )

    # Verify required source files.

    source_names = [
        "amazon_source",
        "flipkart_source",
        "combined_source",
        "dataset_manifest",
        "integration_report",
        "quality_summary",
        "issue_register",
        "flipkart_source_sentiment"
    ]

    files_ok = check(
        "All required source files available",
        all(
            get_etl_path(name).is_file()
            and get_etl_path(name).stat().st_size > 0
            for name in source_names
        )
    )

    if not files_ok:

        raise FileNotFoundError(
            "One or more required files are missing."
        )

    directory_names = [
        "processed_amazon",
        "processed_flipkart",
        "processed_combined",
        "rejected_records",
        "reports"
    ]

    check(
        "All ETL output directories available",
        all(
            get_etl_path(name).is_dir()
            for name in directory_names
        )
    )

    manifest = read_json(
        get_etl_path("dataset_manifest")
    )

    integration = read_json(
        get_etl_path("integration_report")
    )

    quality = read_json(
        get_etl_path("quality_summary")
    )

    sources = {
        item["platform"]: item
        for item in manifest["datasets"]
    }

    check(
        "Amazon source checksum verified",
        checksum(get_etl_path("amazon_source"))
        == sources["Amazon"]["sha256"]
    )

    check(
        "Flipkart source checksum verified",
        checksum(get_etl_path("flipkart_source"))
        == sources["Flipkart"]["sha256"]
    )

    check(
        "Combined source checksum verified",
        checksum(get_etl_path("combined_source"))
        == integration["sha256"]
    )

    data = pd.read_csv(
        get_etl_path("combined_source"),
        low_memory=False,
        keep_default_na=False,
        na_values=[""],
        dtype={
            "review_id": "string",
            "product_id": "string",
            "customer_id": "string"
        }
    )

    check(
        "Combined dataset is not empty",
        not data.empty
    )

    schema_ok = check(
        "Combined dataset schema matches configuration",
        data.columns.tolist()
        == get_expected_columns()
    )

    if not schema_ok:

        raise ValueError(
            "Combined dataset schema mismatch."
        )

    check(
        "Combined row count matches manifest",
        len(data) == manifest["actual_reviews"]
    )

    check(
        "Combined row count matches integration report",
        len(data) == integration["combined_reviews"]
    )

    check(
        "Combined row count matches EDA summary",
        len(data) == quality["total_reviews"]
    )

    check(
        "Review IDs are unique",
        data["review_id"].is_unique
    )

    check(
        "Review IDs contain no missing values",
        not missing_mask(data["review_id"]).any()
    )

    check(
        "Platform values are valid",
        set(data["platform"])
        == {"Amazon", "Flipkart"}
    )

    actual_counts = (
        data["platform"].value_counts().to_dict()
    )

    check(
        "Platform row counts match manifest",
        all(
            actual_counts.get(platform, 0)
            == information["actual_reviews"]
            for platform, information
            in sources.items()
        )
    )

    flipkart = data[
        data["platform"] == "Flipkart"
    ]

    check(
        "Unavailable Flipkart fields remain missing",
        all(
            missing_mask(flipkart[column]).all()
            for column
            in config["flipkart_unavailable_fields"]
        )
    )

    source_sentiment = pd.read_csv(
        get_etl_path("flipkart_source_sentiment"),
        dtype={"review_id": "string"}
    )

    check(
        "Flipkart source sentiment IDs are preserved",
        source_sentiment["review_id"].is_unique
        and set(source_sentiment["review_id"])
        == set(flipkart["review_id"])
    )

    check(
        "No critical EDA structural failures",
        quality["critical_checks_failed"] == 0
    )

    issues = pd.read_csv(
        get_etl_path("issue_register")
    )

    check(
        "ETL issue register is available",
        not issues.empty
        and {
            "platform",
            "issue",
            "priority",
            "status"
        }.issubset(issues.columns)
    )

    rules = config["transformation"]

    check(
        "Original source preservation enabled",
        rules["preserve_original_source_files"]
        is True
    )

    check(
        "Missing value fabrication disabled",
        rules["fabricate_missing_values"]
        is False
    )

    check(
        "Automatic duplicate deletion disabled",
        rules["automatically_remove_potential_duplicates"]
        is False
    )

    governance = config["data_governance"]

    check(
        "Pending licensing clearance documented",
        governance["license_clearance_complete"]
        is False
    )

    check(
        "Raw data redistribution disabled",
        governance["allow_raw_data_redistribution"]
        is False
    )

    check(
        "External AI raw review sharing disabled",
        governance["allow_raw_review_text_external_ai"]
        is False
    )

    check(
        "PostgreSQL configuration available",
        config["database"]["engine"] == "postgresql"
        and config["database"]["database_name"]
        == "reviewnexus_db"
    )

    passed = sum(
        item["passed"] for item in RESULTS
    )

    failed = len(RESULTS) - passed

    report = {
        "project": "ReviewNexus AI",
        "generated_at_utc": (
            datetime.now(timezone.utc).isoformat()
        ),
        "total_checks": len(RESULTS),
        "passed_checks": passed,
        "failed_checks": failed,
        "etl_preparation_ready": failed == 0,
        "total_reviews": len(data),
        "total_columns": len(data.columns),
        "platform_distribution": {
            str(key): int(value)
            for key, value in actual_counts.items()
        },
        "pending_etl_issues": len(issues),
        "license_clearance_complete": False,
        "transformation_completed": False,
        "database_loading_completed": False,
        "checks": RESULTS
    }

    output = (
        get_etl_path("reports")
        / "etl_readiness_report.json"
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
    print("ETL READINESS SUMMARY")
    print("=" * 65)

    print("Total Checks:", len(RESULTS))
    print("Passed Checks:", passed)
    print("Failed Checks:", failed)
    print("Total Reviews:", len(data))
    print("Total Columns:", len(data.columns))
    print("Pending ETL Issues:", len(issues))

    print(
        "ETL Preparation Ready:",
        report["etl_preparation_ready"]
    )

    print("Report:", output)

    if failed:

        raise SystemExit(1)

    print("\nALL ETL READINESS CHECKS PASSED")
    print("ETL PREPARATION COMPLETED")


if __name__ == "__main__":
    main()

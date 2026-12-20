
"""
ReviewNexus AI
Execute complete ETL quality control workflow.
"""

import json
import sys

from pathlib import Path
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from services.etl.extract_service import (
    extract_combined_data,
    calculate_checksum
)

from services.etl.missing_value_service import (
    handle_missing_values
)

from services.etl.duplicate_service import (
    handle_duplicates
)

from services.etl.text_cleaning_service import (
    handle_text_cleaning
)

from services.etl.type_validation_service import (
    handle_type_validation
)

from services.etl.category_service import (
    handle_category_normalization
)

from services.etl.brand_service import (
    handle_brand_normalization
)

from services.etl.quality_control_service import (
    handle_quality_control
)

from services.etl.etl_config import get_etl_path


def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("FINAL DATA QUALITY CONTROL")
    print("=" * 65)

    # Step 5.1 - Extraction

    raw_data, extraction_report = (
        extract_combined_data()
    )

    # Step 5.2 - Missing values

    data = handle_missing_values(
        raw_data
    )["data"]

    # Step 5.3 - Duplicate investigation

    data = handle_duplicates(data)["data"]

    # Step 5.4 - Text cleaning

    data = handle_text_cleaning(data)["data"]

    # Step 5.5 - Type validation

    data = handle_type_validation(data)["data"]

    # Step 5.6 - Category normalization

    data = handle_category_normalization(
        data
    )["data"]

    # Step 5.7 - Brand normalization

    data = handle_brand_normalization(
        data
    )["data"]

    # Step 5.8 - Quality control

    result = handle_quality_control(data)

    summary = result["summary"]

    # Verify reconciliation against raw extraction.

    original_ids = set(raw_data["review_id"])

    accepted_ids = set(
        result["accepted_data"]["review_id"]
    )

    rejected_ids = set(
        result["rejected_data"]["review_id"]
    )

    if (
        original_ids != accepted_ids.union(rejected_ids)
        or accepted_ids.intersection(rejected_ids)
        or len(raw_data)
        != len(accepted_ids) + len(rejected_ids)
    ):

        raise RuntimeError(
            "Source-to-output reconciliation failed."
        )

    summary["source_to_output_reconciliation"] = True

    summary["source_dataset_unchanged"] = (
        calculate_checksum(
            get_etl_path("combined_source")
        )
        == extraction_report["sha256"]
    )

    if not summary["source_dataset_unchanged"]:

        raise RuntimeError(
            "Original dataset integrity check failed."
        )

    output = (
        get_etl_path("reports")
        / "quality_control"
    )

    quarantine = get_etl_path(
        "rejected_records"
    )

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    quarantine.mkdir(
        parents=True,
        exist_ok=True
    )

    reports = {
        "rejection_issues.csv":
            result["rejection_issues"],

        "accepted_warning_issues.csv":
            result["warning_issues"],

        "rejection_reason_summary.csv":
            result["rejection_summary"],

        "warning_reason_summary.csv":
            result["warning_summary"],

        "platform_quality_summary.csv":
            result["platform_summary"],

        "platform_completeness.csv":
            result["completeness"],

        "data_quality_metrics.csv":
            result["quality_metrics"]
    }

    for filename, report in reports.items():

        report.to_csv(
            output / filename,
            index=False,
            encoding="utf-8-sig"
        )

    # Save transformed rejected records.

    result["rejected_data"].to_csv(
        quarantine / "rejected_reviews.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # Preserve original source values
    # for quarantined review IDs.

    raw_rejected = raw_data.loc[
        raw_data["review_id"].isin(rejected_ids)
    ].copy()

    raw_rejected.to_csv(
        quarantine / "rejected_reviews_original.csv",
        index=False,
        encoding="utf-8-sig"
    )

    summary["project"] = "ReviewNexus AI"

    summary["generated_at_utc"] = (
        datetime.now(timezone.utc).isoformat()
    )

    summary["original_rejected_records_preserved"] = (
        len(raw_rejected) == len(rejected_ids)
    )

    with (
        output / "quality_control_summary.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nPLATFORM QUALITY SUMMARY")
    print("-" * 65)

    print(
        result["platform_summary"].to_string(
            index=False
        )
    )

    print("\nDATA QUALITY METRICS")
    print("-" * 65)

    print(
        result["quality_metrics"].to_string(
            index=False
        )
    )

    print("\nFINAL QUALITY CONTROL SUMMARY")
    print("-" * 65)

    for key, value in summary.items():

        print(
            key.replace("_", " ").title(),
            ":",
            value
        )

    print("\nCSV Audit Reports:", len(reports))
    print("JSON Reports: 1")
    print("Quarantine Datasets: 2")
    print("Report Directory:", output)
    print("Quarantine Directory:", quarantine)

    print(
        "\nDATA QUALITY CONTROL "
        "COMPLETED SUCCESSFULLY"
    )


if __name__ == "__main__":
    main()

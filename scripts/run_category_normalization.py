
"""
ReviewNexus AI
Execute category normalization workflow.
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

from services.etl.etl_config import get_etl_path

def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("CATEGORY NORMALIZATION")
    print("=" * 65)

    # Step 5.1 - Extract

    data, extraction_report = extract_combined_data()

    # Step 5.2 - Missing values

    data = handle_missing_values(data)["data"]

    # Step 5.3 - Duplicate investigation

    data = handle_duplicates(data)["data"]

    # Step 5.4 - Text cleaning

    data = handle_text_cleaning(data)["data"]

    # Step 5.5 - Type validation

    data = handle_type_validation(data)["data"]

    # Step 5.6 - Category normalization

    result = handle_category_normalization(data)

    output = (
        get_etl_path("reports")
        / "categories"
    )

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    reports = {
        "category_mapping_audit.csv":
            result["audit"],

        "category_changed_records.csv":
            result["changed_records"],

        "category_review_required.csv":
            result["review_required"],

        "unclassified_records.csv":
            result["unclassified_records"],

        "platform_category_distribution.csv":
            result["distribution"],

        "category_mapping_method_summary.csv":
            result["method_summary"],

        "product_category_conflicts.csv":
            result["product_conflicts"]
    }

    for filename, report in reports.items():

        report.to_csv(
            output / filename,
            index=False,
            encoding="utf-8-sig"
        )

    summary = result["summary"]

    summary["project"] = "ReviewNexus AI"

    summary["generated_at_utc"] = (
        datetime.now(timezone.utc).isoformat()
    )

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

    with (
        output / "category_normalization_summary.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nPLATFORM CATEGORY DISTRIBUTION")
    print("-" * 65)

    print(
        result["distribution"].to_string(
            index=False
        )
    )

    print("\nCATEGORY MAPPING METHODS")
    print("-" * 65)

    print(
        result["method_summary"].to_string(
            index=False
        )
    )

    print("\nFINAL CATEGORY SUMMARY")
    print("-" * 65)

    for key, value in summary.items():

        print(
            key.replace("_", " ").title(),
            ":",
            value
        )

    print("\nCSV Reports:", len(reports))
    print("JSON Reports: 1")
    print("Output Directory:", output)

    print(
        "\nCATEGORY NORMALIZATION "
        "COMPLETED SUCCESSFULLY"
    )

if __name__ == "__main__":
    main()
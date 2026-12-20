
"""
ReviewNexus AI
Execute rating, date and numeric validation.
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

from services.etl.etl_config import get_etl_path


def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("RATING, DATE AND NUMERIC VALIDATION")
    print("=" * 65)

    # Step 5.1 - Extraction

    data, extraction_report = extract_combined_data()

    # Step 5.2 - Missing values

    missing = handle_missing_values(data)

    # Step 5.3 - Duplicate investigation

    duplicates = handle_duplicates(
        missing["data"]
    )

    # Step 5.4 - Text cleaning

    cleaned = handle_text_cleaning(
        duplicates["data"]
    )

    # Step 5.5 - Data type validation

    result = handle_type_validation(
        cleaned["data"]
    )

    output = (
        get_etl_path("reports")
        / "type_validation"
    )

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    reports = {
        "column_type_validation.csv":
            result["column_report"],

        "invalid_value_records.csv":
            result["issues"],

        "required_rating_issues.csv":
            result["required_issues"],

        "date_timestamp_conflicts.csv":
            result["date_conflicts"],

        "platform_validation_summary.csv":
            result["platform_report"]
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
        output / "type_validation_summary.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nCOLUMN VALIDATION REPORT")
    print("-" * 65)

    print(
        result["column_report"].to_string(
            index=False
        )
    )

    print("\nPLATFORM VALIDATION SUMMARY")
    print("-" * 65)

    print(
        result["platform_report"].to_string(
            index=False
        )
    )

    print("\nFINAL DATA TYPES")
    print("-" * 65)

    print(
        result["data"].dtypes.to_string()
    )

    print("\nFINAL VALIDATION SUMMARY")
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
        "\nDATA TYPE VALIDATION "
        "COMPLETED SUCCESSFULLY"
    )


if __name__ == "__main__":
    main()

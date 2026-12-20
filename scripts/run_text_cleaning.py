
"""
ReviewNexus AI
Execute text cleaning and normalization.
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

from services.etl.etl_config import get_etl_path


def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("TEXT CLEANING AND NORMALIZATION")
    print("=" * 65)

    # Step 5.1 - Extract

    data, extraction_report = extract_combined_data()

    # Step 5.2 - Missing values

    missing_result = handle_missing_values(data)

    # Step 5.3 - Duplicate investigation

    duplicate_result = handle_duplicates(
        missing_result["data"]
    )

    # Step 5.4 - Text cleaning

    result = handle_text_cleaning(
        duplicate_result["data"]
    )

    output = (
        get_etl_path("reports")
        / "text_cleaning"
    )

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    reports = {
        "text_cleaning_column_report.csv":
            result["column_report"],

        "text_cleaning_changed_records.csv":
            result["changed_records"],

        "text_cleaning_missing_required.csv":
            result["missing_required"],

        "platform_text_statistics.csv":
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
            "Source dataset integrity check failed."
        )

    with (
        output / "text_cleaning_summary.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nCOLUMN CLEANING REPORT")
    print("-" * 65)

    print(
        result["column_report"][
            [
                "column",
                "changed_values",
                "missing_before",
                "missing_after",
                "newly_missing_values"
            ]
        ].to_string(index=False)
    )

    print("\nPLATFORM TEXT STATISTICS")
    print("-" * 65)

    print(
        result["platform_report"].to_string(
            index=False
        )
    )

    print("\nFINAL TEXT CLEANING SUMMARY")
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
        "\nTEXT CLEANING COMPLETED SUCCESSFULLY"
    )


if __name__ == "__main__":
    main()

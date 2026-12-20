
"""
ReviewNexus AI
Execute duplicate feedback investigation.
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

from services.etl.etl_config import get_etl_path


def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("DUPLICATE FEEDBACK INVESTIGATION")
    print("=" * 65)

    # Step 1: Extract

    data, extraction_report = extract_combined_data()

    # Step 2: Missing value treatment

    missing_result = handle_missing_values(data)

    # Step 3: Duplicate investigation

    result = handle_duplicates(
        missing_result["data"]
    )

    output = (
        get_etl_path("reports")
        / "duplicates"
    )

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    reports = {
        "duplicate_review_ids.csv":
            result["duplicate_review_ids"],

        "amazon_duplicate_candidates.csv":
            result["amazon_candidates"],

        "flipkart_duplicate_candidates.csv":
            result["flipkart_candidates"],

        "combined_duplicate_candidates.csv":
            result["candidates"],

        "repeated_feedback_analysis.csv":
            result["repeated_feedback"],

        "platform_duplicate_summary.csv":
            result["platform_summary"]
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

    if not summary["all_records_preserved"]:

        raise RuntimeError(
            "Unexpected dataset modification detected."
        )

    with (
        output / "duplicate_investigation_summary.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nPLATFORM DUPLICATE SUMMARY")
    print("-" * 65)

    print(
        result["platform_summary"].to_string(
            index=False
        )
    )

    print("\nREPEATED FEEDBACK ANALYSIS")
    print("-" * 65)

    print(
        result["repeated_feedback"].to_string(
            index=False
        )
    )

    print("\nFINAL INVESTIGATION SUMMARY")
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
        "\nDUPLICATE INVESTIGATION "
        "COMPLETED SUCCESSFULLY"
    )


if __name__ == "__main__":
    main()

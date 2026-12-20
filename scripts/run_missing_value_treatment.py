
"""
ReviewNexus AI
Execute missing value analysis and treatment.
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

from services.etl.etl_config import get_etl_path


def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("MISSING VALUE ANALYSIS AND TREATMENT")
    print("=" * 65)

    data, extraction_report = extract_combined_data()

    result = handle_missing_values(data)

    output_directory = (
        get_etl_path("reports")
        / "missing_values"
    )

    output_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    result["analysis"].to_csv(
        output_directory
        / "missing_value_analysis.csv",
        index=False,
        encoding="utf-8-sig"
    )

    result["rejection_candidates"].to_csv(
        output_directory
        / "missing_required_records.csv",
        index=False,
        encoding="utf-8-sig"
    )

    result["recoverable_records"].to_csv(
        output_directory
        / "recoverable_missing_records.csv",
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
        output_directory
        / "missing_value_summary.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nPLATFORM COMPLETENESS")
    print("-" * 65)

    for platform, information in (
        summary["platform_completeness"].items()
    ):

        print(
            platform,
            ":",
            information["completeness_percentage"],
            "%"
        )

    print("\nMISSING VALUE TREATMENT SUMMARY")
    print("-" * 65)

    for key, value in summary.items():

        if key != "platform_completeness":

            print(
                key.replace("_", " ").title(),
                ":",
                value
            )

    print("\nReports:", output_directory)

    print(
        "\nMISSING VALUE HANDLING COMPLETED SUCCESSFULLY"
    )


if __name__ == "__main__":
    main()


"""
ReviewNexus AI
Execute ETL extraction and generate reports.
"""

import json
import sys

from pathlib import Path
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from services.etl.extract_service import (
    extract_all_datasets
)

from services.etl.etl_config import get_etl_path


def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("ETL DATA EXTRACTION")
    print("=" * 65)

    reports = extract_all_datasets()

    output_directory = get_etl_path("reports")

    output_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    for source, report in reports.items():

        print("\n" + "-" * 50)
        print(source.upper(), "EXTRACTION")
        print("-" * 50)

        print(
            "Total Records:",
            report["total_records"]
        )

        print(
            "Total Columns:",
            report["total_columns"]
        )

        print(
            "Schema Valid:",
            report["schema_valid"]
        )

        print(
            "Checksum Verified:",
            report["checksum_verified"]
        )

        print(
            "Duplicate Review IDs:",
            report["duplicate_review_ids"]
        )

        print(
            "Execution Seconds:",
            report["execution_seconds"]
        )

        output = (
            output_directory
            / f"{source}_extraction_report.json"
        )

        with output.open(
            "w", encoding="utf-8"
        ) as file:

            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False
            )

        print("Report:", output)

    summary = {
        "project": "ReviewNexus AI",

        "generated_at_utc": (
            datetime.now(timezone.utc).isoformat()
        ),

        "extraction_completed": True,

        "amazon_reviews": (
            reports["amazon"]["total_records"]
        ),

        "flipkart_reviews": (
            reports["flipkart"]["total_records"]
        ),

        "combined_reviews": (
            reports["combined"]["total_records"]
        ),

        "total_columns": (
            reports["combined"]["total_columns"]
        ),

        "all_checksums_verified": all(
            report["checksum_verified"]
            for report in reports.values()
        ),

        "all_schemas_valid": all(
            report["schema_valid"]
            for report in reports.values()
        ),

        "all_sources_preserved": all(
            report["source_dataset_unchanged"]
            for report in reports.values()
        ),

        "transformation_completed": False,

        "database_loading_completed": False
    }

    summary_file = (
        output_directory
        / "extraction_summary.json"
    )

    with summary_file.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4
        )

    print("\n" + "=" * 65)
    print("FINAL EXTRACTION SUMMARY")
    print("=" * 65)

    for key, value in summary.items():

        print(
            key.replace("_", " ").title(),
            ":",
            value
        )

    print("\nSummary:", summary_file)

    print("\nETL EXTRACTION COMPLETED SUCCESSFULLY")


if __name__ == "__main__":
    main()


"""
ReviewNexus AI
Day 4 - Automatic Flipkart Dataset Collection

Source: Kaggle
"""

import json
import shutil
import hashlib
from pathlib import Path

import pandas as pd
import kagglehub


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIRECTORY = (
    PROJECT_ROOT / "data" / "raw" / "flipkart"
)

DATASET_HANDLE = (
    "niraliivaghani/"
    "flipkart-product-customer-reviews-dataset"
)

OUTPUT_FILE = (
    DATA_DIRECTORY / "flipkart_reviews_original.csv"
)

REPORT_FILE = (
    DATA_DIRECTORY / "flipkart_collection_report.json"
)

EXPECTED_COLUMNS = {
    "product_name",
    "product_price",
    "rate",
    "review",
    "summary",
    "sentiment"
}


# ==================================================
# 2. VALIDATE DATASET
# ==================================================

def normalize_column(column):

    column = str(column).strip().lower()
    column = column.replace(" ", "_")

    if column == "reviews":
        column = "review"

    return column


def validate_dataset(file_path):

    data = pd.read_csv(
        file_path,
        low_memory=False
    )

    normalized_columns = {
        normalize_column(column)
        for column in data.columns
    }

    missing = (
        EXPECTED_COLUMNS - normalized_columns
    )

    if missing:

        raise ValueError(
            f"Missing expected columns: {missing}"
        )

    if data.empty:

        raise ValueError("Dataset is empty.")

    return data


# ==================================================
# 3. CALCULATE FILE CHECKSUM
# ==================================================

def calculate_checksum(file_path):

    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            sha256.update(block)

    return sha256.hexdigest()


# ==================================================
# 4. AUTOMATIC DATASET DOWNLOAD
# ==================================================

def download_dataset():

    print("\nConnecting to Kaggle...")
    print("Dataset:", DATASET_HANDLE)

    downloaded_path = kagglehub.dataset_download(
        DATASET_HANDLE
    )

    downloaded_path = Path(downloaded_path)

    print("\nDownload completed.")
    print("Downloaded location:", downloaded_path)

    csv_files = list(
        downloaded_path.rglob("*.csv")
    )

    if not csv_files:

        raise FileNotFoundError(
            "No CSV file found in downloaded dataset."
        )

    print("\nAvailable CSV files:")

    valid_files = []

    for file in csv_files:

        print("-", file.name)

        try:

            validate_dataset(file)
            valid_files.append(file)

        except (ValueError, UnicodeError) as error:

            print("Skipped:", error)

    if len(valid_files) != 1:

        raise RuntimeError(
            "Expected exactly one matching review CSV. "
            f"Found {len(valid_files)}."
        )

    source_file = valid_files[0]

    print("\nSelected CSV:", source_file.name)

    temporary_file = OUTPUT_FILE.with_suffix(".part")

    shutil.copy2(
        source_file,
        temporary_file
    )

    validate_dataset(temporary_file)

    temporary_file.replace(OUTPUT_FILE)

    print("CSV saved successfully.")

    return source_file.name


# ==================================================
# 5. GENERATE COLLECTION REPORT
# ==================================================

def generate_report(data, source_filename):

    report = {
        "platform": "Flipkart",
        "source": "Kaggle",
        "dataset_handle": DATASET_HANDLE,
        "source_filename": source_filename,
        "output_filename": OUTPUT_FILE.name,
        "total_rows": len(data),
        "total_columns": len(data.columns),
        "columns": data.columns.tolist(),
        "duplicate_records": int(
            data.duplicated().sum()
        ),
        "missing_values": {
            column: int(count)
            for column, count
            in data.isna().sum().items()
        },
        "file_size_mb": round(
            OUTPUT_FILE.stat().st_size
            / (1024 * 1024),
            2
        ),
        "sha256": calculate_checksum(OUTPUT_FILE)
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
# 6. MAIN WORKFLOW
# ==================================================

def main():

    print("=" * 65)
    print("REVIEWNEXUS AI")
    print("FLIPKART REAL DATASET COLLECTION")
    print("=" * 65)

    DATA_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    if OUTPUT_FILE.is_file():

        print("\nExisting dataset found.")
        print("Skipping repeated download.")

        source_filename = "Existing local CSV"

        if REPORT_FILE.is_file():

            previous_report = json.loads(
                REPORT_FILE.read_text(encoding="utf-8")
            )

            source_filename = previous_report.get(
                "source_filename",
                source_filename
            )

    else:

        source_filename = download_dataset()

    print("\nValidating downloaded dataset...")

    data = validate_dataset(OUTPUT_FILE)

    report = generate_report(
        data,
        source_filename
    )

    print("\n" + "=" * 65)
    print("FINAL FLIPKART DATASET SUMMARY")
    print("=" * 65)

    print(
        "Total Rows:",
        f"{report['total_rows']:,}"
    )

    print(
        "Total Columns:",
        report["total_columns"]
    )

    print(
        "Duplicate Records:",
        report["duplicate_records"]
    )

    print(
        "File Size:",
        report["file_size_mb"],
        "MB"
    )

    print("\nCOLUMN NAMES")
    print(data.columns.tolist())

    print("\nDATA TYPES")
    print(data.dtypes)

    print("\nMISSING VALUES")
    print(data.isna().sum())

    print("\nFIRST FIVE RECORDS")
    print(data.head().to_string(index=False))

    print("\n" + "=" * 65)
    print("FLIPKART DATASET COLLECTION COMPLETED")
    print("=" * 65)

    print("\nDataset:", OUTPUT_FILE)
    print("Report:", REPORT_FILE)


if __name__ == "__main__":
    main()
